from helpers_ui import footer_text_from_lines, tree_panel_selected_label
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _prompt_has(lines, text):
    return any("Log Path:" in line and text in line for line in lines)


def test_log_method_and_browse_have_distinct_keys(tmp_path, ytnova_binary):
    branch = tmp_path / "browse-here"
    branch.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(Keys.LOG, lambda lines: _prompt_has(lines, "Profile"))
        hints = footer_text_from_lines(tui.get_screen_dump())
        assert all(key in hints for key in ("f2", "f3", "tab"))
        assert tui.send_and_wait_for_condition(Keys.F2, lambda lines: _prompt_has(lines, "Root only"))
        assert tui.send_and_wait_for_condition(
            Keys.F3, lambda lines: any("Enter select" in line for line in lines)
        )
        tui.send_keystroke(Keys.DOWN)
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: _prompt_has(lines, branch.name)
        )
        assert _prompt_has(tui.get_screen_dump(), "Root only")
        assert tui.send_and_wait_for_condition(
            Keys.F2, lambda lines: _prompt_has(lines, "Profile") and _prompt_has(lines, branch.name)
        )
    finally:
        tui.quit()


def test_log_tab_completes_mixed_case_name(tmp_path, ytnova_binary):
    startup = tmp_path / "startup"
    startup.mkdir()
    target = tmp_path / "MiXeD-Drive"
    target.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(startup))
    try:
        assert tui.send_and_wait_for_condition(Keys.LOG, lambda lines: _prompt_has(lines, "Profile"))
        partial = str(tmp_path / "mIxEd")
        tui.send_keystroke(Keys.CTRL_U + partial)
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: _prompt_has(lines, target.name)
        )
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: tree_panel_selected_label(lines) == target.name
            and not _prompt_has(lines, target.name)
        )
    finally:
        tui.quit()


def test_log_tab_lists_distinct_paths_that_differ_only_in_case(tmp_path, ytnova_binary):
    startup = tmp_path / "startup"
    startup.mkdir()
    variants = ("MiXeD-Drive", "mixed-drive")
    for variant in variants:
        (tmp_path / variant).mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(startup))
    try:
        assert tui.send_and_wait_for_condition(Keys.LOG, lambda lines: _prompt_has(lines, "Profile"))
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "MIXED-DRIVE"))
        assert tui.send_and_wait_for_condition(
            Keys.TAB,
            lambda lines: all(any(variant in line for line in lines) for variant in variants),
        )
        assert tui.send_and_wait_for_condition(
            Keys.ESC, lambda lines: _prompt_has(lines, "MIXED-DRIVE")
        )
    finally:
        tui.quit()


def test_root_only_log_defers_reading_subdirectories(tmp_path, ytnova_binary):
    startup = tmp_path / "startup"
    startup.mkdir()
    (startup / ".ytnova").write_text("[GLOBAL]\nTREEDEPTH=4\n", encoding="utf-8")
    target = tmp_path / "slow-directory"
    child = target / "child"
    child.mkdir(parents=True)
    root_file = target / "root.txt"
    child_file = child / "child.txt"
    root_file.touch()
    child_file.touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(startup))
    try:
        assert tui.send_and_wait_for_condition(Keys.LOG, lambda lines: _prompt_has(lines, "Profile"))
        tui.send_keystroke(Keys.F2)
        assert tui.wait_for_condition(lambda lines: _prompt_has(lines, "Root only"))
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_U + str(target) + Keys.ENTER,
            lambda lines: tree_panel_selected_label(lines) == target.name
            and any(root_file.name in line for line in lines)
            and not _prompt_has(lines, target.name),
        )
        assert tui.send_and_wait_for_condition(
            Keys.SHOWALL, lambda lines: "file view" in footer_text_from_lines(lines)
        )
        assert not any(child_file.name in line for line in tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            Keys.ESC, lambda lines: "dir view" in footer_text_from_lines(lines)
        )
        tui.send_keystroke(Keys.RIGHT)
        if tree_panel_selected_label(tui.get_screen_dump()) != child.name:
            tui.send_keystroke(Keys.DOWN)
        assert tui.wait_for_condition(
            lambda lines: tree_panel_selected_label(lines) == child.name
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "+", lambda lines: any(child_file.name in line for line in lines)
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()
