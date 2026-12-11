"""A generated archive member stays in the original destination directory."""
import os

import pytest

from test_archive_tagged_move import _log_path, _read_archive, _write_archive
from test_archive_ui import _enter_archive_from_selected_file
from test_unlogged_archive_move import _begin_unlogged
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


DIRECTORY = "nested/deeper/"
MEMBER = DIRECTORY + "entry.txt"
PAYLOAD = b"source contents"


def _generated_prompt(tui):
    tui.send_keystroke("G")
    assert tui.wait_for_text("Keep both as:")


@pytest.mark.parametrize("logged", [False, True], ids=["unlogged", "logged"])
@pytest.mark.parametrize("operation", ["copy", "move"])
def test_generated_archive_name_preserves_existing_members(
    ytnova_binary, tmp_path, logged, operation
):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "entry.txt"
    source.write_bytes(PAYLOAD)
    archive = tmp_path / "target.tar"
    contents = {
        MEMBER: b"existing contents",
        DIRECTORY + "entry.1.txt/child": b"implicit directory",
        ("./" if not logged else "") + DIRECTORY + "entry.2.txt": b"number already used",
        "untouched.txt": b"keep",
    }
    _write_archive(archive, contents)
    before = _read_archive(archive)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        if logged:
            assert tui.send_and_wait_for_screen_change(Keys.F8)
            assert tui.send_and_wait_for_screen_change(Keys.TAB)
            _log_path(tui, archive)
            assert tui.send_and_wait_for_screen_change(Keys.TAB)

        _begin_unlogged(tui, operation, f"{archive}/{DIRECTORY}")
        assert tui.wait_for_text("Overwrite")
        _generated_prompt(tui)
        assert tui.wait_for_text("entry.3.txt")
        member = DIRECTORY + "entry.3.txt"
        assert tui.send_and_wait_for_condition(
            Keys.ENTER,
            lambda _: _read_archive(archive).get(member) == PAYLOAD
            and source.exists() == (operation == "copy"),
        )
        assert _read_archive(archive) == {**before, member: PAYLOAD}
        if logged:
            assert tui.send_and_wait_for_screen_change(Keys.TAB)
            tui.send_keystroke(Keys.SHOWALL)
            assert tui.wait_for_text("entry.3.txt")
    finally:
        tui.quit()


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_generated_archive_to_archive_transfer(ytnova_binary, tmp_path, operation):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "source.tar"
    archive = tmp_path / "target.tar"
    _write_archive(source, {"entry.txt": PAYLOAD})
    _write_archive(archive, {MEMBER: b"original archive destination"})
    before_destination = _read_archive(archive)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        _enter_archive_from_selected_file(tui)
        _begin_unlogged(tui, operation, f"{archive}/{DIRECTORY}")
        assert tui.wait_for_text("Overwrite")
        _generated_prompt(tui)
        generated = DIRECTORY + "entry.1.txt"
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda _: _read_archive(archive).get(generated) == PAYLOAD
            and ("entry.txt" in _read_archive(source)) == (operation == "copy"),
        )
        assert _read_archive(archive) == {**before_destination, generated: PAYLOAD}
    finally:
        tui.quit()


def test_generated_archive_move_retries_without_replacing_late_member(
    ytnova_binary, tmp_path
):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "entry.txt"
    source.write_bytes(PAYLOAD)
    archive = tmp_path / "target.tar"
    contents = {MEMBER: b"original archive destination"}
    _write_archive(archive, contents)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        _begin_unlogged(tui, "move", f"{archive}/{DIRECTORY}")
        assert tui.wait_for_text("Overwrite")
        _generated_prompt(tui)
        assert tui.wait_for_text("entry.1.txt")
        contents[DIRECTORY + "entry.1.txt"] = b"another writer"
        competing = archive.with_suffix(".staging")
        _write_archive(competing, contents)
        os.replace(competing, archive)

        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("That filename already exists")
        assert source.read_bytes() == PAYLOAD
        assert _read_archive(archive) == contents
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
        _generated_prompt(tui)
        assert tui.wait_for_text("entry.2.txt")
        member = DIRECTORY + "entry.2.txt"
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda _: _read_archive(archive).get(member) == PAYLOAD
            and not source.exists(),
        )
        assert _read_archive(archive) == {**contents, member: PAYLOAD}
    finally:
        tui.quit()

@pytest.mark.parametrize("logged", [False, True], ids=["unlogged", "logged"])
def test_generated_archive_to_disk_copy_keeps_existing_file(
    ytnova_binary, tmp_path, logged
):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    target = (source_dir if logged else tmp_path) / "target"
    target.mkdir()
    archive = source_dir / "source.tar"
    _write_archive(archive, {"entry.txt": PAYLOAD})
    existing = target / "entry.txt"
    existing.write_bytes(b"original disk destination")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        _enter_archive_from_selected_file(tui)
        _begin_unlogged(tui, "copy", target)
        assert tui.wait_for_text("Overwrite")
        _generated_prompt(tui)
        assert tui.wait_for_text("entry.1.txt")
        competitor = target / "entry.1.txt"
        competitor.write_bytes(b"concurrent creation")

        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("That filename already exists")
        assert competitor.read_bytes() == b"concurrent creation"
        assert _read_archive(archive) == {"entry.txt": PAYLOAD}
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
        _generated_prompt(tui)
        assert tui.wait_for_text("entry.2.txt")

        generated = target / "entry.2.txt"
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda _: generated.exists()
        )
        assert generated.read_bytes() == PAYLOAD
        assert existing.read_bytes() == b"original disk destination"
        assert competitor.read_bytes() == b"concurrent creation"
        assert _read_archive(archive) == {"entry.txt": PAYLOAD}
        assert not list(target.glob(".ytnova-copy-*"))
    finally:
        tui.quit()
