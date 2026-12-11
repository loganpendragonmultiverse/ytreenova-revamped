"""GNU AR members remain regular files without granting archive write support."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile

import pytest

from test_archive_ui import _enter_archive_from_selected_file
from test_transfer_outcomes import _quit_orderly
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _gnu_ar(path, payload):
    member = path.parent / "member.txt"
    member.write_bytes(payload)
    subprocess.run(["ar", "rcs", str(path), str(member)], check=True)
    member.unlink()


def _bsd_ar(path, name, payload):
    size = len(name) + len(payload)
    header = (f"{'#1/' + str(len(name)):<16}{0:<12}{0:<6}{0:<6}"
              f"{'644':<8}{size:<10}`\n").encode("ascii")
    path.write_bytes(b"!<arch>\n" + header + name + payload + b"\n" * (size % 2))


def test_gnu_ar_member_visible_previewable_copyable_and_read_only(ytnova_binary, tmp_path):
    source = tmp_path / "readonly.a"
    payload = b"GNU_AR_PREVIEW_CONTENT\nexact copy payload\n"
    _gnu_ar(source, payload)
    before = hashlib.sha256(source.read_bytes()).digest()
    destination = tmp_path / "destination"
    destination.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        assert tui.wait_for_text("member.txt")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("GNU_AR_PREVIEW_CONTENT")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: member.txt")
        tui.send_keystroke(Keys.CTRL_U + "copied.txt" + Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        copied = destination / "copied.txt"
        assert tui.wait_for_condition(lambda lines: copied.exists() and copied.read_bytes() == payload)
        for key in (Keys.MOVE, Keys.RENAME, Keys.DELETE):
            tui.send_keystroke(key)
            assert tui.wait_for_text("does not support")
        tui.send_keystroke(Keys.CTRL_T)
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("does not support")
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert (destination / "copied.txt").read_bytes() == payload
    assert hashlib.sha256(source.read_bytes()).digest() == before


@pytest.fixture
def archive_read_member_driver(tmp_path):
    root = Path(__file__).resolve().parents[1]
    binary = tmp_path / "archive_read_member_driver"
    subprocess.run([
        "cc", "-std=c99", "-D_GNU_SOURCE", "-DHAVE_LIBARCHIVE", "-Iinclude",
        "-ffunction-sections", "-fdata-sections", "-Wl,--gc-sections",
        "tests/archive_read_member_driver.c", "src/fs/archive_read.c",
        "src/util/path_utils.c", "-larchive", "-o", str(binary),
    ], cwd=root, check=True, capture_output=True, text=True)
    return binary


@pytest.mark.parametrize("operation", ["entry", "node", "tree"])
def test_ar_extractors_preserve_binary_member(archive_read_member_driver, tmp_path, operation):
    source = tmp_path / "binary.a"
    payload = b"GNU_AR_BINARY\n\x00\xff" + bytes(range(256))
    destination = tmp_path / "output"
    if operation == "tree":
        _bsd_ar(source, b"bundle/member.txt", payload)
        requested = "bundle"
        output = destination / "member.txt"
    else:
        _gnu_ar(source, payload)
        requested = "member.txt"
        output = destination
    completed = subprocess.run([str(archive_read_member_driver), operation,
        str(source), requested, str(destination)], check=True, capture_output=True, text=True)
    assert int(completed.stdout.strip()) == 0
    assert output.read_bytes() == payload


def _cpio_record(name, payload, mode):
    fields = [1, mode, 0, 0, 1, 0, len(payload), 0, 0, 0, 0, len(name), 0]
    header = b"070701" + b"".join(f"{value:08x}".encode("ascii") for value in fields)
    entry = header + name
    entry += b"\x00" * (-len(entry) % 4)
    return entry + payload + b"\x00" * (-len(payload) % 4)


def _untyped_cpio(path):
    path.write_bytes(_cpio_record(b"bundle/member.txt\x00", b"UNTYPED_CPIO", 0o644)
                     + _cpio_record(b"TRAILER!!!\x00", b"", 0))


@pytest.mark.parametrize("operation", ["node", "tree"])
def test_untyped_non_ar_member_is_not_assumed_regular(archive_read_member_driver, tmp_path, operation):
    source = tmp_path / "untyped.cpio"
    _untyped_cpio(source)
    destination = tmp_path / "not_created.txt"
    requested = "bundle" if operation == "tree" else "bundle/member.txt"
    completed = subprocess.run([str(archive_read_member_driver), operation,
        str(source), requested, str(destination)], check=True, capture_output=True, text=True)
    assert int(completed.stdout.strip()) == -1
    output = destination / "member.txt" if operation == "tree" else destination
    assert not output.is_file()


@pytest.mark.parametrize("operation", ["node", "tree"])
def test_unsafe_ar_member_still_rejected(archive_read_member_driver, tmp_path, operation):
    source = tmp_path / "unsafe.a"
    _bsd_ar(source, b"bundle/../member.txt", b"UNSAFE_AR_PAYLOAD")
    destination = tmp_path / "not_created"
    requested = "bundle" if operation == "tree" else "member.txt"
    completed = subprocess.run([str(archive_read_member_driver), operation,
        str(source), requested, str(destination)], check=True, capture_output=True, text=True)
    assert int(completed.stdout.strip()) == -1
    assert not destination.exists()


@pytest.mark.parametrize("kind", ["directory", "symlink"])
def test_explicit_tar_types_unchanged(archive_read_member_driver, tmp_path, kind):
    source = tmp_path / "explicit.tar"
    payload = b"EXPLICIT_REGULAR_PAYLOAD"
    with tarfile.open(source, "w") as archive:
        entry = tarfile.TarInfo("bundle")
        if kind == "directory":
            entry.type = tarfile.DIRTYPE
            archive.addfile(entry)
            child = tarfile.TarInfo("bundle/member.txt")
            child.size = len(payload)
            archive.addfile(child, io.BytesIO(payload))
        else:
            entry.type = tarfile.SYMTYPE
            entry.linkname = "target.txt"
            archive.addfile(entry)
    destination = tmp_path / "output"
    operation = "tree" if kind == "directory" else "node"
    completed = subprocess.run([str(archive_read_member_driver), operation,
        str(source), "bundle", str(destination)], check=True, capture_output=True, text=True)
    assert int(completed.stdout.strip()) == 0
    if kind == "directory":
        assert destination.is_dir()
        assert (destination / "member.txt").read_bytes() == payload
    else:
        assert destination.is_symlink()
        assert os.readlink(destination) == "target.txt"
        assert not (tmp_path / "target.txt").exists()
