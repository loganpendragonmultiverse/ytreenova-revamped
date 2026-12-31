import os

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _start_link(tui):
    tui.send_keystroke(Keys.MAKE_LINK)
    assert tui.wait_for_text("LINK TARGET [symbolic link]")


def _accept_target(tui):
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("LINK NAME:")


def _submit_link_name(tui, name):
    tui.send_keystroke(name + Keys.ENTER)


def test_directory_link_prompt_keeps_new_file_and_creates_symbolic_link(
    ytnova_binary, tmp_path
):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(
        "[DIR]\nN | N | Newfile | ACTION_CMD_MKFILE |\n", encoding="utf-8"
    )
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.MAKE_FILE)
        assert tui.wait_for_text("MAKE FILE:")
        tui.send_keystroke(Keys.ESC)
        _start_link(tui)
        tui.send_keystroke("h")
        assert tui.wait_for_text("LINK TARGET [hard link]")
        tui.send_keystroke("s")
        assert tui.wait_for_text("LINK TARGET [symbolic link]")
        _accept_target(tui)
        _submit_link_name(tui, "directory-link")
        link = tmp_path / "directory-link"
        assert tui.wait_for_text(link.name)
        assert link.is_symlink()
        assert link.resolve() == tmp_path
    finally:
        tui.quit()


def test_file_link_prefill_creates_hard_link_and_does_not_replace_destination(
    ytnova_binary, tmp_path
):
    original = tmp_path / "alpha.txt"
    payload = b"original\n"
    original.write_bytes(payload)
    collision = tmp_path / "collision"
    collision.symlink_to("missing")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        _start_link(tui)
        tui.send_keystroke("h")
        assert tui.wait_for_text("LINK TARGET [hard link]")
        _accept_target(tui)
        _submit_link_name(tui, "new-hard-link")
        hard_link = tmp_path / "new-hard-link"
        # The input prompt echoes the name before the filesystem operation.
        assert tui.wait_for_condition(
            lambda lines: hard_link.exists() and any(hard_link.name in line for line in lines),
            description="new hard link present on disk and listed",
        )
        assert not hard_link.is_symlink()
        assert os.path.samefile(hard_link, original)

        _start_link(tui)
        _accept_target(tui)
        _submit_link_name(tui, collision.name)
        assert tui.wait_for_text("Link destination already exists")
        assert os.readlink(collision) == "missing"
        assert original.read_bytes() == payload
    finally:
        tui.quit()


def test_cancel_link_at_either_prompt_leaves_directory_untouched(
    ytnova_binary, tmp_path
):
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        before = set(tmp_path.iterdir())
        for at_name in (False, True):
            _start_link(tui)
            if at_name:
                _accept_target(tui)
                tui.send_keystroke("cancelled-link")
            tui.send_keystroke(Keys.ESC)
            assert tui.wait_for_condition(
                lambda lines: not any("LINK TARGET" in line or "LINK NAME" in line for line in lines)
            )
        assert set(tmp_path.iterdir()) == before
    finally:
        tui.quit()


def test_link_can_change_type_after_typing_a_relative_target(ytnova_binary, tmp_path):
    source = tmp_path / "hard-target"
    source.touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _start_link(tui)
        tui.send_keystroke(Keys.CTRL_U + source.name)
        tui.send_keystroke(Keys.F3)
        assert tui.wait_for_text("LINK TARGET [hard link]")
        _accept_target(tui)
        name = "converted-link"
        _submit_link_name(tui, name)
        assert tui.wait_for_text(name)
        assert os.path.samefile(tmp_path / name, source)
        assert not (tmp_path / name).is_symlink()
    finally:
        tui.quit()


@pytest.mark.parametrize("mode", [Keys.SHOWALL, "g"])
def test_flat_views_create_link_beside_highlighted_file(ytnova_binary, tmp_path, mode):
    owner = tmp_path / "child"
    owner.mkdir()
    entry = owner / "alpha.txt"
    entry.touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(mode)
        assert tui.wait_for_text(entry.name)
        _start_link(tui)
        _accept_target(tui)
        _submit_link_name(tui, "beside-alpha")
        assert tui.wait_for_text("beside-alpha")
        assert os.readlink(owner / "beside-alpha") == entry.name
        assert not (tmp_path / "beside-alpha").is_symlink()
    finally:
        tui.quit()


def test_split_link_uses_active_panel_after_other_volume_is_logged(
    ytnova_binary, tmp_path
):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "left-entry").touch()
    (right / "right-entry").touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(left))
    try:
        assert tui.wait_for_text("left-entry")
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.LOG)
        assert tui.wait_for_text("Log Path:")
        tui.send_keystroke(Keys.CTRL_U + str(right) + Keys.ENTER)
        assert tui.wait_for_text("right-entry")
        _start_link(tui)
        _accept_target(tui)
        _submit_link_name(tui, "right-only")
        assert tui.wait_for_text("right-only")
        assert (right / "right-only").resolve() == right
        assert not (left / "right-only").is_symlink()
        assert tui.wait_for_text("left-entry")
    finally:
        tui.quit()


def test_global_can_create_link_in_a_different_logged_volume(ytnova_binary, tmp_path):
    first = tmp_path / "first-volume"
    second = tmp_path / "second-volume"
    first.mkdir()
    second.mkdir()
    source = first / "aaa-original"
    source.touch()
    (second / "zzz-original").touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(first))
    try:
        tui.send_keystroke(Keys.LOG)
        assert tui.wait_for_text("Log Path:")
        tui.send_keystroke(Keys.CTRL_U + str(second) + Keys.ENTER)
        assert tui.wait_for_text("zzz-original")
        tui.send_keystroke("g")
        assert tui.wait_for_text(source.name)
        tui.send_keystroke(Keys.HOME)
        _start_link(tui)
        assert tui.wait_for_text(source.name)
        _accept_target(tui)
        _submit_link_name(tui, "bbb-cross-volume")
        assert tui.wait_for_text("bbb-cross-volume")
        assert os.readlink(first / "bbb-cross-volume") == source.name
        assert not (second / "bbb-cross-volume").is_symlink()
    finally:
        tui.quit()
