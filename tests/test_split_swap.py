import re

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize("file_focus", [False, True])
def test_split_swap_preserves_active_directory_and_focus(
    ytnova_binary, tmp_path, file_focus
):
    child = tmp_path / "swap-child"
    child.mkdir()
    (child / "selected.txt").touch()
    (tmp_path / "root.txt").touch()
    (tmp_path / ".ytnova").write_text(
        "[GLOBAL]\nSPLIT_HEADER_PATHS=both\n", encoding="utf-8"
    )
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(36, 240))

    def has_panel_paths(lines, left, right, active):
        header = next((line for line in lines if line.startswith("Path:")), "")
        left_label = "L*" if active == "left" else "L:"
        right_label = "R*" if active == "right" else "R:"
        return re.search(
            rf"{re.escape(left_label)} [^ ]*{re.escape(left)} +"
            rf"{re.escape(right_label)} [^ ]*{re.escape(right)}(?: +|$)",
            header,
        )

    try:
        assert tui.wait_for_text(tmp_path.name)
        assert tui.send_and_wait_for_condition(
            Keys.F8,
            lambda lines: has_panel_paths(lines, tmp_path.name, tmp_path.name, "left"),
        )
        assert tui.send_and_wait_for_condition(
            Keys.DOWN,
            lambda lines: has_panel_paths(lines, child.name, tmp_path.name, "left"),
        )
        if file_focus:
            assert tui.send_and_wait_for_condition(
                Keys.ENTER, lambda lines: any("file view" in line for line in lines)
            )
        assert tui.send_and_wait_for_condition(
            Keys.SHIFT_F8,
            lambda lines: has_panel_paths(lines, tmp_path.name, child.name, "right"),
        )
        view = "file view" if file_focus else "dir view"
        assert tui.wait_for_text(view)
        assert tui.send_and_wait_for_condition(
            Keys.SHIFT_F8,
            lambda lines: has_panel_paths(lines, child.name, tmp_path.name, "left"),
        )
        assert tui.wait_for_text(view)
    finally:
        tui.quit()

def test_split_swap_retains_each_logged_volume_and_filter(ytnova_binary, tmp_path):
    left = tmp_path / "first-volume"
    right = tmp_path / "second-volume"
    left.mkdir()
    right.mkdir()
    (left / "left.txt").touch()
    (right / "right.log").touch()
    (left / ".ytnova").write_text(
        "[GLOBAL]\nSPLIT_HEADER_PATHS=both\n", encoding="utf-8"
    )
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(left), dimensions=(36, 240))
    left_filter = "*.txt"
    right_filter = "*.log"

    def footer_filter(lines, filespec):
        return any("FILTER:" in line and filespec in line for line in lines)

    def side_with_active_volume(lines, active, inactive):
        header = next((line for line in lines if line.startswith("Path:")), "")
        return re.search(
            rf"L\* [^ ]*{re.escape(active)} +R: [^ ]*{re.escape(inactive)}(?: +|$)",
            header,
        )

    try:
        assert tui.wait_for_text(left.name)
        tui.send_keystroke(Keys.F8)
        assert tui.send_and_wait_for_condition(
            Keys.FILTER + Keys.CTRL_U + left_filter + Keys.ENTER,
            lambda lines: any(left_filter in line for line in lines),
        )
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_screen_change(Keys.LOG)
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_U + str(right) + Keys.ENTER,
            lambda lines: any(right.name in line for line in lines),
        )
        assert tui.send_and_wait_for_condition(
            Keys.FILTER + Keys.CTRL_U + right_filter + Keys.ENTER,
            lambda lines: any(right_filter in line for line in lines),
        )
        assert tui.send_and_wait_for_condition(
            Keys.SHIFT_F8,
            lambda lines: side_with_active_volume(lines, right.name, left.name),
        )
        assert tui.send_and_wait_for_condition(
            Keys.FILTER, lambda lines: footer_filter(lines, right_filter)
        )
        tui.send_keystroke(Keys.ESC)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_condition(
            Keys.FILTER, lambda lines: footer_filter(lines, left_filter)
        )
    finally:
        tui.quit()
