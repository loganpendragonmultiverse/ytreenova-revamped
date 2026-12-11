import sys

import pytest

from helpers_ui import tree_panel_selected_label
from test_dual_preview import _both, _prepare
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize("watcher", [
    False,
    pytest.param(True, marks=pytest.mark.skipif(
        sys.platform != "linux", reason="live filesystem watching uses inotify")),
])
def test_shared_tree_refresh_keeps_inactive_directory(tmp_path, ytnova_binary, watcher):
    root = tmp_path / "worktree"
    for name in ("bravo", "delta"):
        (root / name).mkdir(parents=True)
    (root / ".ytnova").write_text(f"[GLOBAL]\nAUTO_REFRESH={int(watcher)}\nTREEDEPTH=3\n")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        assert tui.wait_for_text("delta")
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_condition(
            Keys.DOWN + Keys.DOWN,
            lambda lines: tree_panel_selected_label(lines) == "delta",
        )
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: tree_panel_selected_label(lines) == root.name
        )
        (root / "alpha").mkdir()
        if not watcher:
            tui.send_keystroke(Keys.F5)
        assert tui.wait_for_text("alpha")
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: tree_panel_selected_label(lines) == "delta"
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()


@pytest.mark.parametrize("watcher", [
    False,
    pytest.param(True, marks=pytest.mark.skipif(
        sys.platform != "linux", reason="live filesystem watching uses inotify")),
])
@pytest.mark.parametrize("nested", [False, True])
def test_shared_refresh_keeps_inactive_directory_unlogged(
    tmp_path, ytnova_binary, watcher, nested
):
    (tmp_path / "leaf").mkdir()
    if nested:
        (tmp_path / "leaf" / "nested").mkdir()
        (tmp_path / "leaf" / "nested" / "unlogged_child.txt").write_text("child")
    marker = "unlogged_record.txt"
    (tmp_path / "leaf" / marker).write_text("logged only when requested")
    (tmp_path / ".ytnova").write_text(
        f"[GLOBAL]\nAUTO_REFRESH={int(watcher)}\nTREEDEPTH=3\n"
    )

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("leaf")
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: tree_panel_selected_label(lines) == "leaf"
        )
        assert tui.wait_for_text(marker)
        if nested:
            assert tui.send_and_wait_for_condition(
                "-", lambda lines: all(marker not in line for line in lines)
            )
        assert tui.send_and_wait_for_condition(
            "-", lambda lines: any("Unlogged" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: tree_panel_selected_label(lines) == tmp_path.name
        )
        (tmp_path / "earlier").mkdir()
        if not watcher:
            tui.send_keystroke(Keys.F5)
        assert tui.wait_for_text("earlier")
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: tree_panel_selected_label(lines) == "leaf"
        )
        screen = tui.get_screen_dump()
        assert all(marker not in line for line in screen), "\n".join(screen)
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any(marker in line for line in lines)
        )
    finally:
        tui.quit()


def test_saved_file_focus_cannot_reopen_an_explicitly_unlogged_directory(
    tmp_path, ytnova_binary
):
    (tmp_path / "leaf").mkdir()
    marker = "unlogged_record.txt"
    (tmp_path / "leaf" / marker).write_text("logged only when requested")
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nAUTO_REFRESH=0\nTREEDEPTH=3\n")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("leaf")
        for key in (Keys.F8, Keys.TAB, Keys.DOWN):
            assert tui.send_and_wait_for_screen_change(key)
        assert tui.wait_for_text(marker)
        assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: tree_panel_selected_label(lines) == "leaf"
        )
        assert tui.send_and_wait_for_condition(
            "-", lambda lines: any("Unlogged" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.UP, lambda lines: tree_panel_selected_label(lines) == tmp_path.name
        )
        (tmp_path / "earlier").mkdir()
        assert tui.send_and_wait_for_condition(
            Keys.F5, lambda lines: any("earlier" in line for line in lines)
        )
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        screen = tui.get_screen_dump()
        assert all(marker not in line for line in screen), "\n".join(screen)
    finally:
        tui.quit()


def test_preview_closes_on_the_same_file_after_refresh_inserts_an_earlier_file(
    tmp_path, ytnova_binary
):
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nAUTO_REFRESH=0\n")
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        tui.send_keystroke(Keys.F7)
        _both(tui)
        (tmp_path / "a_first.txt").write_text("EARLIER_FILE\n")
        assert tui.send_and_wait_for_condition(
            Keys.F5, lambda lines: any("a_first.txt" in line for line in lines)
        )
        _both(tui)
        tui.send_keystroke(Keys.F7)
        assert tui.send_and_wait_for_condition(
            "J", lambda lines: any("COMPARE TARGET:" in line and "a_left.txt" in line
                                    for line in lines)
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()
