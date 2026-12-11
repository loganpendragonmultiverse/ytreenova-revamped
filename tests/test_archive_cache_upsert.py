"""Accepted archive replacements publish one live cached member."""
import ctypes
import hashlib
import os
from pathlib import Path
import re
import shlex
import subprocess
import tarfile

import pytest

from test_archive_tagged_move import _log_path
from tui_harness import YtreeNovaTUI

from test_archive_write_parity import (
    _archive_read_text, _copy_selected_file, _create_archive,
    _exit_archive_keep_volume, _log_archive, _move_selected_file,
)
from ytnova_control import YtreeNovaController
from ytnova_keys import Keys


def _member_rows(lines, name="entry.txt"):
    pattern = r"^[│x]\s*\*?\s*" + re.escape(name) + r"\s*[│x]"
    return [line for line in lines if re.match(pattern, line)]


def test_accepted_archive_replacement_has_one_cached_member(ytnova_binary, tmp_path):
    source = tmp_path / "fs_source.txt"
    source.write_text("NEW_ARCHIVE_CONTENT_DIFFERENT_SIZE", encoding="utf-8")
    source_before = hashlib.sha256(source.read_bytes()).digest()
    archive = tmp_path / "target.tar"
    _create_archive(archive, {"entry.txt": "old"})
    yt = YtreeNovaController(ytnova_binary, str(tmp_path))
    try:
        yt.wait_for_startup()
        _log_archive(yt, archive)
        _exit_archive_keep_volume(yt)
        assert yt.send_and_wait_for_screen_change(Keys.ESC)
        yt.select_file(source.name)
        _copy_selected_file(yt, "entry.txt", archive)
        assert yt.wait_for_text("Overwrite")
        yt.child.send("Y")
        assert yt.wait_for_condition(lambda lines:
            _archive_read_text(archive, "entry.txt") == source.read_text())
        _log_archive(yt, archive)
        yt.child.send(Keys.ENTER)
        assert yt.wait_for_condition(lambda lines: _member_rows(lines))
        cached_members = _member_rows(yt.get_screen_dump())
        assert len(cached_members) == 1, cached_members
        yt.child.send(Keys.F7)
        assert yt.wait_for_text("NEW_ARCHIVE_CONTENT_DIFFERENT_SIZE")
    finally:
        yt.quit()
    with tarfile.open(archive) as stored:
        assert stored.getnames() == ["entry.txt"]
    assert hashlib.sha256(source.read_bytes()).digest() == source_before


@pytest.fixture
def archive_cache_driver(tmp_path):
    root = Path(__file__).resolve().parents[1]
    binary = tmp_path / "cache-driver"
    subprocess.run([
        *shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
        "-DHAVE_LIBARCHIVE", "-Iinclude", "-ffunction-sections", "-fdata-sections",
        "tests/archive_cache_driver.c", "src/fs/archive_read.c", "src/fs/tree_utils.c",
        "src/fs/filter_core.c", "src/fs/git_ignore.c", "src/cmd/runtime_capture.c",
        "src/util/path_utils.c", "src/util/memory_utils.c",
        "src/ui/appstate_volume.c", "src/core/appstate_actions.c",
        "-Wl,--gc-sections", "-larchive", "-o", str(binary),
    ], cwd=root, check=True, capture_output=True, text=True)
    return binary


@pytest.mark.parametrize("mode", ["regular", "shrink", "empty", "old-link", "filtered", "reject-link", "reject-disk",
                                  "new-dir-full", "new-dir-short", "new-dir-last", "existing-dir-full"])
def test_archive_cache_upsert_preserves_identity_and_payload_counts(archive_cache_driver, mode):
    result = subprocess.run([str(archive_cache_driver), mode],
                            check=True, capture_output=True, text=True)
    records = [list(map(int, line.split())) for line in result.stdout.splitlines()]
    if mode in ("reject-link", "reject-disk"):
        assert records == [[-1, 1, 1, 7, 1, 7, 1, 7, 7, 7, 7, 1, 1, 1, 1, 7, 0o600]]
    else:
        matching = 0 if mode == "filtered" else 1
        size = 0 if mode == "empty" else 2 if mode == "shrink" else 41
        assert records[0] == [0, 1, 1, size, matching, size * matching,
                             1, size, size, size * matching, size,
                             1, 1, 0, 1, size, 0o644]
        directory_limit = ctypes.c_uint(-1).value
        if mode in ("new-dir-full", "new-dir-short"):
            available_count = directory_limit - (mode == "new-dir-short")
            assert records[1] == [-1, 1, size, matching, size * matching,
                                  1, available_count, 0, 0]
        else:
            directory_count = directory_limit if mode in ("new-dir-last", "existing-dir-full") else 1
            assert records[1] == [0, 2, size + 4, 1 + matching,
                                 4 + size * matching, 2, directory_count, 1, 4]


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_archive_file_symlink_transfer_keeps_endpoints_unchanged(
    ytnova_binary, tmp_path, operation
):
    payload = tmp_path / "payload.txt"
    payload.write_bytes(b"DO_NOT_FOLLOW_OR_REPLACE")
    source = tmp_path / "source-link"
    source.symlink_to(payload.name)
    archive = tmp_path / "target.tar"
    _create_archive(archive, {"entry.txt": "ORIGINAL_MEMBER"})
    before = (archive.read_bytes(), payload.read_bytes(), os.readlink(source))
    yt = YtreeNovaController(ytnova_binary, str(tmp_path))
    try:
        yt.wait_for_startup()
        _log_archive(yt, archive)
        _exit_archive_keep_volume(yt)
        assert yt.send_and_wait_for_screen_change(Keys.ESC)
        yt.select_file(source.name)
        transfer = _copy_selected_file if operation == "copy" else _move_selected_file
        transfer(yt, "entry.txt", archive)
        assert yt.wait_for_text("Overwrite")
        yt.child.send("Y")
        assert yt.wait_for_text("Error writing new archive entry")
        yt.child.send(Keys.ENTER)
        assert yt.wait_for_condition(lambda lines: "Overwrite" not in "\n".join(lines))
    finally:
        yt.quit()
    assert source.is_symlink()
    assert (archive.read_bytes(), payload.read_bytes(), os.readlink(source)) == before


def test_archive_replacement_updates_inactive_split_member_without_tag_loss(
    ytnova_binary, tmp_path
):
    source = tmp_path / "_source.txt"
    source.write_text("SPLIT_NEW_ARCHIVE_PAYLOAD", encoding="utf-8")
    archive = tmp_path / "target.tar"
    _create_archive(archive, {"entry.txt": "old"})
    source_before = source.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        _log_path(tui, archive)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke("t")
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: _source.txt")
        tui.send_keystroke(Keys.CTRL_U + "entry.txt" + Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(archive) + Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
        assert tui.send_and_wait_for_condition("Y", lambda lines: lines
            if "Overwrite" not in "\n".join(lines)
            and _archive_read_text(archive, "entry.txt") == source.read_text() else False)
        inactive_view = "\n".join(tui.get_screen_dump())
        assert len(re.findall(r"\bentry\.txt\b", inactive_view)) == 1, inactive_view
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.wait_for_condition(lambda lines:
            re.search(r"\*\s+entry\.txt", "\n".join(lines)))
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("SPLIT_NEW_ARCHIVE_PAYLOAD")
        tui.send_keystroke(Keys.F7)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: _source.txt")
    finally:
        tui.quit()
    with tarfile.open(archive) as stored:
        assert stored.getnames() == ["entry.txt"]
    assert source.read_bytes() == source_before


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_same_archive_replacement_preserves_logical_member_identity(
    ytnova_binary, tmp_path, operation
):
    archive = tmp_path / "same.tar"
    payload = "SOURCE_MEMBER_DIFFERENT_SIZE"
    _create_archive(archive, {"a.txt": payload, "b.txt": "old"})
    yt = YtreeNovaController(ytnova_binary, str(tmp_path))
    try:
        yt.wait_for_startup()
        _log_archive(yt, archive)
        yt.child.send(Keys.ENTER)
        assert yt.wait_for_text("J compare")
        transfer = _copy_selected_file if operation == "copy" else _move_selected_file
        transfer(yt, "b.txt", archive)
        assert yt.wait_for_text("Overwrite")
        yt.child.send("Y")
        assert yt.wait_for_condition(lambda lines:
            "Overwrite" not in "\n".join(lines)
            and _archive_read_text(archive, "b.txt") == payload)
        assert yt.wait_for_condition(lambda lines: _member_rows(lines, "b.txt"))
        cached_members = _member_rows(yt.get_screen_dump(), "b.txt")
        assert len(cached_members) == 1, cached_members
    finally:
        yt.quit()
    with tarfile.open(archive) as stored:
        expected = ["a.txt", "b.txt"] if operation == "copy" else ["b.txt"]
        assert stored.getnames() == expected
        assert stored.extractfile("b.txt").read() == payload.encode("utf-8")
        if operation == "copy":
            assert stored.extractfile("a.txt").read() == payload.encode("utf-8")


def test_unlogged_archive_replacement_does_not_overwrite_disk_cache(
    ytnova_binary, tmp_path
):
    source = tmp_path / "_source.txt"
    source.write_text("NEW_MEMBER_WITH_A_DIFFERENT_LENGTH", encoding="utf-8")
    disk_member = tmp_path / "entry.txt"
    disk_payload = b"DISK_FILE_KEEP"
    disk_member.write_bytes(disk_payload)
    archive = tmp_path / "unlogged.tar"
    _create_archive(archive, {"entry.txt": "old"})
    yt = YtreeNovaController(ytnova_binary, str(tmp_path))
    try:
        yt.wait_for_startup()
        yt.select_file(source.name)
        _copy_selected_file(yt, "entry.txt", archive)
        assert yt.wait_for_text("Overwrite")
        yt.child.send("Y")
        assert yt.wait_for_condition(lambda lines:
            "Overwrite" not in "\n".join(lines)
            and _archive_read_text(archive, "entry.txt") == source.read_text())
        yt.child.send(Keys.FILTER)
        assert yt.wait_for_text("FILTER")
        yt.input_text("entry.txt")
        assert yt.wait_for_text("entry.txt")
        expected_size = re.compile(r"\bSize:\s+" + str(len(disk_payload)) + r"B\b")
        assert yt.wait_for_condition(lambda lines:
            any(expected_size.search(line) for line in lines)), "\n".join(yt.get_screen_dump())
    finally:
        yt.quit()
    assert disk_member.read_bytes() == disk_payload
    assert _archive_read_text(archive, "entry.txt") == source.read_text()


def test_tagged_archive_replacement_all_updates_each_member_once(ytnova_binary, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    payloads = {"a.txt": "NEW_A_PAYLOAD", "b.txt": "NEW_B_LONGER_PAYLOAD"}
    for name, payload in payloads.items():
        (source / name).write_text(payload, encoding="utf-8")
    archive = tmp_path / "target.tar"
    _create_archive(archive, {"a.txt": "old a", "b.txt": "old b"})
    yt = YtreeNovaController(ytnova_binary, str(source))
    try:
        yt.wait_for_startup()
        _log_archive(yt, archive)
        _exit_archive_keep_volume(yt)
        assert yt.send_and_wait_for_screen_change(Keys.ESC)
        yt.select_file("a.txt")
        yt.child.send(Keys.FILTER)
        assert yt.wait_for_text("FILTER")
        yt.input_text("*.txt")
        assert yt.wait_for_text("b.txt")
        yt.child.send(Keys.CTRL_T)
        yt.child.send("\x03")
        assert yt.wait_for_text("COPY: TAGGED FILES")
        yt.child.send(Keys.ENTER)
        assert yt.wait_for_text("To Directory:")
        yt.input_text(str(archive))
        assert yt.wait_for_text("Overwrite")
        yt.child.send("A")
        assert yt.wait_for_condition(lambda lines:
            "Overwrite" not in "\n".join(lines)
            and all(_archive_read_text(archive, name) == payload
                    for name, payload in payloads.items()))
        _log_archive(yt, archive)
        yt.child.send(Keys.ENTER)
        assert yt.wait_for_condition(lambda lines: _member_rows(lines, "b.txt"))
        for name in payloads:
            assert len(_member_rows(yt.get_screen_dump(), name)) == 1
    finally:
        yt.quit()
    with tarfile.open(archive) as stored:
        assert stored.getnames() == list(payloads)
    assert {name: (source / name).read_text() for name in payloads} == payloads
