"""The pending typed pair is read-only and supplies original overwrite facts."""
from contextlib import contextmanager
import io
import json
from pathlib import Path
import shlex
import sys
import os
import tarfile
import time

import pytest

from helpers_ui import footer_text_from_lines
from test_archive_ui import _enter_archive_from_selected_file
from test_archive_tagged_move import _log_path
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


PAIRS = [("disk", "disk"), ("archive", "disk"),
         ("disk", "archive"), ("archive", "archive")]
SOURCE = b"SOURCE_CONFLICT_IDENTITY\n"
DESTINATION = b"DESTINATION_CONFLICT_IDENTITY\n"


def _member_archive(path, payload, modified):
    with tarfile.open(path, "w") as archive:
        entry = tarfile.TarInfo("entry.txt")
        entry.size = len(payload)
        entry.mode = 0o644
        entry.mtime = modified
        archive.addfile(entry, io.BytesIO(payload))


@contextmanager
def _pending_conflict(binary, tmp_path, source_kind, target_kind,
                      source_time, target_time, operation="copy",
                      log_move_archive=True, configure=None,
                      source_payload=SOURCE, target_payload=DESTINATION,
                      env_extra=None):
    source_dir = tmp_path / "source"
    target_dir = tmp_path / "target"
    source_dir.mkdir()
    target_dir.mkdir()
    source = source_dir / ("source.tar" if source_kind == "archive" else "entry.txt")
    target = target_dir / ("target.tar" if target_kind == "archive" else "entry.txt")
    if source_kind == "archive":
        _member_archive(source, source_payload, source_time)
    else:
        source.write_bytes(source_payload)
        os.utime(source, (source_time, source_time))
    if target_kind == "archive":
        _member_archive(target, target_payload, target_time)
    else:
        target.write_bytes(target_payload)
        os.utime(target, (target_time, target_time))
    before = (source.read_bytes(), target.read_bytes())
    if configure:
        configure(source_dir)
    tui = YtreeNovaTUI(executable=binary, cwd=str(source_dir), env_extra=env_extra)
    try:
        if log_move_archive and operation == "move" and source_kind == "disk" and target_kind == "archive":
            assert tui.send_and_wait_for_screen_change(Keys.F8)
            assert tui.send_and_wait_for_screen_change(Keys.TAB)
            _log_path(tui, target)
            assert tui.send_and_wait_for_screen_change(Keys.TAB)
        if source_kind == "archive":
            _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.MOVE if operation == "move" else Keys.COPY)
        verb = "MOVE" if operation == "move" else "COPY"
        assert tui.wait_for_text(verb + ": entry.txt")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        destination = target if target_kind == "archive" else target_dir
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
        assert (source.read_bytes(), target.read_bytes()) == before
        yield tui
    finally:
        tui.quit()
        assert (source.read_bytes(), target.read_bytes()) == before


@pytest.mark.parametrize("source_kind,target_kind", PAIRS)
@pytest.mark.parametrize("operation", ["copy", "move"])
def test_overwrite_compare_returns_to_exact_pending_pair_without_mutation(
    ytnova_binary, tmp_path, source_kind, target_kind, operation
):
    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, source_kind, target_kind,
                           now - 172800, now - 86400, operation) as tui:
        assert tui.send_and_wait_for_condition("j", lambda lines: lines
            if "COMPARISON" in "\n".join(lines) else False), "\n".join(tui.get_screen_dump())
        assert tui.wait_for_text(SOURCE.decode().strip())
        assert tui.wait_for_text(DESTINATION.decode().strip())
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: entry.txt")
        tui.send_keystroke(Keys.ESC)


@pytest.mark.parametrize("source_kind,target_kind", PAIRS)
@pytest.mark.parametrize("relation", ["newer", "older"])
@pytest.mark.parametrize("operation", ["copy", "move"])
def test_overwrite_facts_use_original_typed_endpoint_times(
    ytnova_binary, tmp_path, source_kind, target_kind, relation, operation
):
    now = int(time.time())
    source_time, target_time = ((now - 172800, now - 86400)
                                if relation == "newer" else
                                (now + 172800, now + 86400))
    with _pending_conflict(ytnova_binary, tmp_path, source_kind, target_kind,
                           source_time, target_time, operation) as tui:
        assert tui.wait_for_text("dst " + relation), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_tagged_overwrite_compare_does_not_advance_or_lose_tags(ytnova_binary, tmp_path, operation):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    for name in ("a.txt", "b.txt"):
        (source / name).write_text("SOURCE_" + name)
        (target / name).write_text("DESTINATION_" + name)
    before = {path: path.read_bytes() for root in (source, target) for path in root.iterdir()}
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.CTRL_T)
        shortcut = "\x0e" if operation == "move" else "\x03"
        prompt = "MOVE: TAGGED FILES" if operation == "move" else "COPY: TAGGED FILES"
        tui.send_keystroke(shortcut)
        assert tui.wait_for_text(prompt)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(target) + Keys.ENTER)
        assert tui.wait_for_text("a.txt?")
        assert tui.send_and_wait_for_condition("j", lambda lines: lines
            if "COMPARISON" in "\n".join(lines) else False)
        assert tui.wait_for_text("SOURCE_a.txt")
        assert tui.wait_for_text("DESTINATION_a.txt")
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) and "a.txt?" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "b.txt?" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition("Q", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
        tui.send_keystroke(shortcut)
        assert tui.wait_for_text(prompt)
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()
    assert {path: path.read_bytes() for path in before} == before


@pytest.mark.parametrize("source_kind,target_kind", [("disk", "disk"), ("archive", "archive")])
def test_external_pending_compare_uses_owned_snapshots_and_returns_same_decision(
    ytnova_binary, tmp_path, source_kind, target_kind
):
    capture = tmp_path / "capture.json"

    def configure(source_dir):
        script = source_dir / ".compare helper.py"
        script.write_text(
            "#!" + sys.executable + "\n"
            "import json, os, sys\nfrom pathlib import Path\n"
            "paths = [Path(value) for value in sys.argv[1:]]\n"
            "result = {'paths': [str(path) for path in paths], 'cwd': os.getcwd(), "
            "'payloads': [path.read_text() for path in paths]}\n"
            + "Path(" + repr(str(capture)) + ").write_text(json.dumps(result))\n"
            "for path in paths: path.write_text('EDIT_ONLY_COMPARE_SNAPSHOT')\n"
        )
        script.chmod(0o755)
        (source_dir / ".ytnova").write_text(
            "[GLOBAL]\nFILEDIFF=" + shlex.quote(str(script)) + " %1 %2\n"
        )

    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, source_kind, target_kind,
                           now - 172800, now - 86400, configure=configure) as tui:
        tui.send_keystroke("J")
        assert tui.wait_for_text("[Hit return to continue]")
        assert capture.exists()
        captured = json.loads(capture.read_text())
        assert captured["payloads"] == [SOURCE.decode(), DESTINATION.decode()]
        assert captured["cwd"] == str(tmp_path / "source")
        assert all(Path(path).is_absolute() for path in captured["paths"])
        assert tui.send_and_wait_for_condition(Keys.ENTER, lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert all(not Path(path).exists() for path in captured["paths"])
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)


def test_missing_external_compare_restores_pending_move_then_footer(ytnova_binary, tmp_path):
    temporary = tmp_path / "snapshots"
    temporary.mkdir()
    missing = shlex.quote(str(tmp_path / "unavailable-filediff"))

    def configure(source_dir):
        (source_dir / ".ytnova").write_text("[GLOBAL]\nFILEDIFF=" + missing + " %1 %2\n")

    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, "disk", "disk",
                           now - 172800, now - 86400, operation="move",
                           configure=configure,
                           env_extra={"TMPDIR": str(temporary)}) as tui:
        tui.send_keystroke("J")
        assert tui.wait_for_text("[Hit return to continue]")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("FILEDIFF helper not available")
        assert tui.send_and_wait_for_condition(
            Keys.ENTER,
            lambda lines: any("Overwrite" in line and "entry.txt?" in line for line in lines),
        )
        assert not list(temporary.iterdir())
        assert tui.send_and_wait_for_condition(
            Keys.ESC, lambda lines: "j compare" in footer_text_from_lines(lines),
        )
        tui.send_keystroke(Keys.MOVE)
        assert tui.wait_for_text("MOVE: entry.txt")
        tui.send_keystroke(Keys.ESC)


@pytest.mark.parametrize("source_kind,target_kind", [("disk", "disk"), ("archive", "archive")])
def test_empty_pending_comparison_returns_to_decision(ytnova_binary, tmp_path, source_kind, target_kind):
    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, source_kind, target_kind,
                           now - 172800, now - 86400,
                           source_payload=b"", target_payload=b"") as tui:
        assert tui.send_and_wait_for_condition("J", lambda lines: lines
            if "COMPARISON" in "\n".join(lines) else False)
        assert tui.wait_for_text("identical")
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        tui.send_keystroke("N")


@pytest.mark.parametrize("payload,outcome", [
    (b"binary\x00payload", "Non-text file"),
    (b"x" * (1024 * 1024 + 1), "input limit"),
])
def test_failed_pending_comparison_cleans_snapshots_and_keeps_decision(
    ytnova_binary, tmp_path, payload, outcome
):
    temporary = tmp_path / "snapshots"
    temporary.mkdir()
    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, "disk", "disk",
                           now - 172800, now - 86400, source_payload=payload,
                           env_extra={"TMPDIR": str(temporary)}) as tui:
        tui.send_keystroke("J")
        assert tui.wait_for_text(outcome)
        assert tui.send_and_wait_for_condition(Keys.ENTER, lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert not list(temporary.iterdir())
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)


def test_pending_compare_resize_returns_to_same_conflict(ytnova_binary, tmp_path):
    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, "disk", "disk",
                           now - 172800, now - 86400) as tui:
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARISON")
        tui.child.setwinsize(30, 70)
        tui.screen.resize(30, 70)
        tui.send_keystroke("o")
        assert tui.wait_for_text("COMPARISON")
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
