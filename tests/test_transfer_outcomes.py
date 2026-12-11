"""A skipped archive move must leave both transfer endpoints unchanged."""
import hashlib
import io
import tarfile

import os
import shlex
import subprocess
import pytest

import pexpect

from test_archive_ui import _enter_archive_from_selected_file
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("decision", ["N", "Q", Keys.ESC], ids=["no", "quit", "escape"])
def test_archive_file_move_no_preserves_source_and_destination(ytnova_binary, tmp_path, decision):
    source = tmp_path / "source.tar"
    destination_dir = tmp_path / "destination"
    destination_dir.mkdir()
    destination = destination_dir / "inside.txt"
    source_payload = b"ORIGINAL_ARCHIVE_SOURCE\n"
    with tarfile.open(source, "w") as archive:
        info = tarfile.TarInfo("inside.txt")
        info.size = len(source_payload)
        info.mode = 0o644
        archive.addfile(info, io.BytesIO(source_payload))
    destination.write_bytes(b"ORIGINAL_DISK_DESTINATION\n")
    before = (_digest(source), _digest(destination))
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.MOVE)
        assert tui.wait_for_text("MOVE: inside.txt")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination_dir) + Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
        assert tui.wait_for_text("inside.txt")
        assert tui.send_and_wait_for_condition(
            decision, lambda lines: lines if "Overwrite" not in "\n".join(lines) else False,
        )
        # Orderly exit is an event-loop barrier: endpoint assertions run only
        # after the transfer has returned and archive handles are closed.
        tui.send_keystroke("q")
        if tui.wait_for_text("quit ytnova", timeout=0.3):
            tui.send_keystroke("Y")
        tui.child.expect(pexpect.EOF, timeout=3)
    finally:
        tui.quit()
    after = (_digest(source), _digest(destination))
    assert after == before, f"Skipped move changed endpoint hashes: {before=} {after=}"
    with tarfile.open(source) as archive:
        assert archive.extractfile("inside.txt").read() == source_payload


@pytest.fixture
def rename_failure_shim(tmp_path):
    source = tmp_path / "rename_failure.c"
    source.write_text(r"""
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
int rename(const char *old, const char *target) {
  static int (*real_rename)(const char *, const char *);
  const char *blocked = getenv("YTNOVA_TEST_RENAME_FAIL_TARGET");
  if (blocked && strcmp(target, blocked) == 0) {
    errno = EACCES;
    return -1;
  }
  if (!real_rename)
    real_rename = dlsym(RTLD_NEXT, "rename");
  if (!real_rename) { errno = EIO; return -1; }
  return real_rename(old, target);
}
""")
    library = tmp_path / "rename_failure.so"
    subprocess.run(shlex.split(os.environ.get("CC", "cc")) + ["-std=c99", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC", str(source), "-ldl", "-o", str(library)], check=True)
    return library


def _batch_start(tui, destination):
    tui.send_keystroke(Keys.CTRL_T)
    tui.send_keystroke("\x0e")
    assert tui.wait_for_text("MOVE: TAGGED FILES"), "\n".join(tui.get_screen_dump())
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("To Directory:")
    tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)


def _probe_original_selection(tui):
    assert tui.wait_for_condition(lambda lines: "Overwrite" not in "\n".join(lines))
    tui.send_keystroke(Keys.COPY)
    assert tui.wait_for_text("COPY: a_keep.txt"), "\n".join(tui.get_screen_dump())
    assert tui.send_and_wait_for_condition(Keys.ESC, lambda lines: lines
        if "CURRENT FILE" in "\n".join(lines) and "COPY:" not in "\n".join(lines) else False)


def _quit_orderly(tui):
    tui.send_keystroke("q")
    if tui.wait_for_text("quit ytnova", timeout=0.3):
        tui.send_keystroke("Y")
    tui.child.expect(pexpect.EOF, timeout=3)


@pytest.mark.parametrize("decision", ["N", "Q", Keys.ESC], ids=["mixed-skip-apply", "abort-first", "escape-first"])
def test_tagged_move_retains_skipped_or_aborted_source_identity(
    ytnova_binary, tmp_path, decision
):
    destination = tmp_path / "destination"
    destination.mkdir()
    (destination / "a_keep.txt").write_bytes(b"DEST_A_KEEP")
    old_destination = _digest(destination / "a_keep.txt")
    payloads = {"a_keep.txt": b"SOURCE_A_KEEP", "b_move.txt": b"SOURCE_B_MOVE"}
    source = tmp_path / "source"
    source.mkdir()
    for name, data in payloads.items():
        (source / name).write_bytes(data)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _batch_start(tui, destination)
        assert tui.wait_for_text("Overwrite")
        assert tui.send_and_wait_for_condition(decision, lambda lines: lines if "Overwrite" not in "\n".join(lines) else False)
        _probe_original_selection(tui)
        # Repeat the canceled single-file prompt to expose stale walker pointers.
        _probe_original_selection(tui)
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert _digest(destination / "a_keep.txt") == old_destination
    remaining = {name: (source / name).read_bytes() for name in payloads if (source / name).exists()}
    if decision == "N":
        assert remaining == {"a_keep.txt": payloads["a_keep.txt"]}
        assert (destination / "b_move.txt").read_bytes() == payloads["b_move.txt"]
    else:
        assert remaining == payloads
        assert not (destination / "b_move.txt").exists()


def test_tagged_move_error_first_preserves_source_and_repeat_selection(
    ytnova_binary, tmp_path, rename_failure_shim
):
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    for name in ("a_keep.txt", "b_move.txt"):
        (source / name).write_text(name)
    before = {path.name: _digest(path) for path in source.iterdir()}
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source), env_extra={
        "LD_PRELOAD": str(rename_failure_shim),
        "YTNOVA_TEST_RENAME_FAIL_TARGET": str(destination / "a_keep.txt"),
    })
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _batch_start(tui, destination)
        _probe_original_selection(tui)
        _probe_original_selection(tui)
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert {name: _digest(source / name) for name in before} == before
    assert not list(destination.iterdir())


def test_tagged_skip_retains_entry_while_next_conflict_is_pending(ytnova_binary, tmp_path):
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    for name in ("a_keep.txt", "b_move.txt"):
        (source / name).write_text("SOURCE_" + name)
        (destination / name).write_text("DEST_" + name)
    before = {str(path): _digest(path) for parent in (source, destination) for path in parent.iterdir()}
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _batch_start(tui, destination)
        assert tui.wait_for_text("Overwrite")
        assert tui.wait_for_text("a_keep.txt?")
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "b_move.txt?" in "\n".join(lines) else False)
        assert tui.wait_for_text("a_keep.txt"), "Skipped source vanished during the next conflict.\n" + "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition("Q", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
        _probe_original_selection(tui)
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert {str(path): _digest(path) for parent in (source, destination) for path in parent.iterdir() if path.name in ("a_keep.txt", "b_move.txt")} == before


def test_applied_tagged_move_leaves_local_source_view_before_next_conflict(ytnova_binary, tmp_path):
    source = tmp_path / "source"
    destination = source / "destination"
    destination.mkdir(parents=True)
    payloads = {"a_keep.txt": b"SOURCE_A", "b_move.txt": b"SOURCE_B"}
    for name, payload in payloads.items():
        (source / name).write_bytes(payload)
        (destination / name).write_bytes(b"DEST_" + payload)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _batch_start(tui, destination)
        assert tui.wait_for_text("a_keep.txt?")
        held = tui.send_and_wait_for_condition("Y", lambda lines: lines
            if "b_move.txt?" in "\n".join(lines) else False)
        assert held, "\n".join(tui.get_screen_dump())
        assert not (source / "a_keep.txt").exists()
        assert (destination / "a_keep.txt").read_bytes() == payloads["a_keep.txt"]
        source_view = "\n".join(held)
        assert "a_keep.txt" not in source_view, "Moved destination entry remains in local source view.\n" + source_view
        assert tui.send_and_wait_for_condition("Q", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert (source / "b_move.txt").read_bytes() == payloads["b_move.txt"]
    assert (destination / "b_move.txt").read_bytes() == b"DEST_" + payloads["b_move.txt"]
