"""Tagged archive moves preserve selection, payloads, and safe cancellation."""
import io
import tarfile

import pytest

from test_archive_ui import _enter_archive_from_selected_file
from test_transfer_outcomes import _batch_start, _digest, _quit_orderly
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _write_archive(path, payloads):
    with tarfile.open(path, "w") as archive:
        for name, payload in payloads.items():
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            info.mode = 0o644
            archive.addfile(info, io.BytesIO(payload))


def _read_archive(path):
    with tarfile.open(path) as archive:
        return {member.name: archive.extractfile(member).read()
                for member in archive.getmembers() if member.isfile()}


def _log_path(tui, path):
    tui.send_keystroke(Keys.LOG)
    assert tui.wait_for_text("Log Path:")
    tui.send_keystroke(Keys.CTRL_U + str(path) + Keys.ENTER)
    assert tui.wait_for_text("ARCHIVE")


@pytest.mark.parametrize("protocol", ["enhanced", "legacy"])
@pytest.mark.parametrize("decision", ["N", "Q", Keys.ESC], ids=["skip", "quit", "escape"])
def test_tagged_archive_move_conflict_preserves_endpoints_and_tags(
    ytnova_binary, tmp_path, decision, protocol
):
    source = tmp_path / "source.tar"
    destination = tmp_path / "destination"
    destination.mkdir()
    payloads = {"a_keep.txt": b"SOURCE_A", "b_move.txt": b"SOURCE_B"}
    _write_archive(source, payloads)
    target = destination / "a_keep.txt"
    target.write_bytes(b"DEST_A")
    before = (_digest(source), _digest(target))
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       keyboard_protocol=protocol)
    try:
        _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _batch_start(tui, destination)
        assert tui.wait_for_text("Overwrite")
        assert tui.send_and_wait_for_condition(decision, lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
        # Retrying without retagging proves the retained source remains tagged.
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("MOVE: TAGGED FILES")
        assert tui.send_and_wait_for_condition(Keys.ESC, lambda lines: lines
            if "MOVE:" not in "\n".join(lines) else False)
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert _digest(target) == before[1]
    if decision == "N":
        assert _read_archive(source) == {"a_keep.txt": payloads["a_keep.txt"]}
        assert (destination / "b_move.txt").read_bytes() == payloads["b_move.txt"]
    else:
        assert (_digest(source), _digest(target)) == before
        assert _read_archive(source) == payloads
        assert not (destination / "b_move.txt").exists()


def test_tagged_archive_move_rejects_read_only_format_before_prompt(
    ytnova_binary, tmp_path
):
    source = tmp_path / "readonly.a"
    payload = b"KEEP_ARCHIVE_MEMBER"
    # Preserve the regular-file type: archive file views admit typed entries.
    header = (f"{'a_keep.txt/':<16}{0:<12}{0:<6}{0:<6}"
              f"{'100644':<8}{len(payload):<10}`\n").encode("ascii")
    source.write_bytes(b"!<arch>\n" + header + payload + b"\n" * (len(payload) % 2))
    before = _digest(source)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.CTRL_T)
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("does not support"), "\n".join(tui.get_screen_dump())
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert _digest(source) == before
    assert sorted(path.name for path in tmp_path.iterdir() if path.is_file()) == [source.name]


def test_tagged_archive_move_to_logged_archive_moves_only_tagged_member(
    ytnova_binary, tmp_path
):
    source = tmp_path / "source.tar"
    destination = tmp_path / "target.tar"
    payloads = {"a_keep.txt": b"SOURCE_A", "b_move.txt": b"SOURCE_B"}
    _write_archive(source, payloads)
    _write_archive(destination, {"untouched.txt": b"DEST_KEEP"})
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _log_path(tui, destination)
        assert tui.send_and_wait_for_screen_change("\\")
        _log_path(tui, source)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke("t")
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("MOVE: TAGGED FILES")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        assert tui.wait_for_condition(lambda lines:
            _read_archive(source) == {"b_move.txt": payloads["b_move.txt"]})
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert _read_archive(source) == {"b_move.txt": payloads["b_move.txt"]}
    assert _read_archive(destination) == {
        "a_keep.txt": payloads["a_keep.txt"], "untouched.txt": b"DEST_KEEP"}


def test_tagged_archive_same_member_target_preserves_sources(
    ytnova_binary, tmp_path
):
    source = tmp_path / "source.tar"
    payloads = {"a_keep.txt": b"SELF_A", "b_keep.txt": b"SELF_B"}
    _write_archive(source, payloads)
    before = _digest(source)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _batch_start(tui, source)
        assert tui.wait_for_text("Cannot copy a file onto itself")
        assert tui.send_and_wait_for_condition(Keys.ENTER, lambda lines: lines
            if "J compare" in "\n".join(lines)
            and "Cannot copy" not in "\n".join(lines) else False)
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("MOVE: TAGGED FILES")
        assert tui.send_and_wait_for_condition(Keys.ESC, lambda lines: lines
            if "MOVE:" not in "\n".join(lines) else False)
        _quit_orderly(tui)
    finally:
        tui.quit()
    assert _digest(source) == before
    assert _read_archive(source) == payloads
