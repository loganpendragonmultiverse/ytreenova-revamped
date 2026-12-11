import pytest

from helpers_ui import footer_lines_from_lines
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _sorted_files(lines, expected):
    text = "\n".join(lines)
    positions = [text.find(filename) for filename in expected]
    return positions[0] >= 0 and positions[0] < positions[1] < positions[2]


def _path_header(lines):
    return next((line for line in lines if line.startswith("Path:")), "")


def _sort_prompt(tui, sensitive):
    expected = "case [sensitive]" if sensitive else "case [insensitive]"
    assert tui.send_and_wait_for_condition(
        "s", lambda lines: any(expected in line.lower() for line in footer_lines_from_lines(lines))
    ), "\n".join(tui.get_screen_dump())


@pytest.mark.parametrize("case_sensitive", [False, True])
def test_sort_default_and_prompt_toggle(case_sensitive, tmp_path, ytnova_binary):
    ascending_ignored = ("apple.log", "beta.Log", "Zebra.LOG")
    ascending_sensitive = ("Zebra.LOG", "apple.log", "beta.Log")
    for name in ascending_ignored:
        (tmp_path / name).write_text("file contents")
    profile = tmp_path / "profile"
    profile.write_text(
        f"[GLOBAL]\nSORT_CASE_SENSITIVE={int(case_sensitive)}\nAUTO_REFRESH=0\n"
    )

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       args=["-p", str(profile)])
    try:
        expected = ascending_sensitive if case_sensitive else ascending_ignored
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: _sorted_files(lines, expected)
            and any(line.lstrip().startswith("FILE") for line in footer_lines_from_lines(lines))
        ), "\n".join(tui.get_screen_dump())

        _sort_prompt(tui, case_sensitive)
        switched = ascending_ignored if case_sensitive else ascending_sensitive
        assert tui.send_and_wait_for_condition(
            "in", lambda lines: _sorted_files(lines, switched)
            and any(line.lstrip().startswith("FILE") for line in footer_lines_from_lines(lines))
        ), "\n".join(tui.get_screen_dump())

        _sort_prompt(tui, not case_sensitive)
        assert tui.send_and_wait_for_condition(
            "q", lambda lines: _sorted_files(lines, switched)
            and not any("SORT by" in line for line in footer_lines_from_lines(lines))
        )
    finally:
        tui.quit()


def test_optional_breadcrumbs_follow_both_panes_and_keep_narrow_tail(tmp_path, ytnova_binary):
    root = tmp_path / "workspace"
    parent = root / "outer folder"
    leaf = parent / "日本語leaf"
    leaf.mkdir(parents=True)
    profile = tmp_path / "profile"
    profile.write_text(
        "[GLOBAL]\nPATH_BREADCRUMBS=1\nSPLIT_HEADER_PATHS=both\nTREEDEPTH=3\n"
    )

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root),
                       args=["-p", str(profile)], dimensions=(36, 160))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.RIGHT, lambda lines: f"{root.name} > {parent.name}" in _path_header(lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.RIGHT, lambda lines: f"{parent.name} > {leaf.name}" in _path_header(lines)
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            Keys.F8, lambda lines: "L*" in _path_header(lines) and "R:" in _path_header(lines)
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: "R*" in _path_header(lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.HOME, lambda lines: "R*" in _path_header(lines) and root.name in _path_header(lines)
            and leaf.name in _path_header(lines).split("R*", 1)[0]
        ), "\n".join(tui.get_screen_dump())
        tui.child.setwinsize(36, 76)
        tui.screen.resize(36, 76)
        assert tui.wait_for_condition(
            lambda lines: "R*" in _path_header(lines) and leaf.name in _path_header(lines).split("R*", 1)[0]
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()



@pytest.mark.parametrize(("argument", "suffix", "completed"), [
    ("./al", " --end", "./alpha-no"),
    ("./space", "", "'./space name.txt'"),
])
def test_tab_completes_command_argument_without_replacing_other_text(
    argument, suffix, completed, tmp_path, ytnova_binary
):
    for name in ("alpha-note.txt", "alpha-novel.txt", "space name.txt"):
        (tmp_path / name).write_text("not executed")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            "x", lambda lines: any("COMMAND (" in line for line in lines)
        )
        end = Keys.LEFT * len(suffix)
        tui.send_keystroke("\x0b" + f"cat {argument}{suffix}" + end)
        assert tui.send_and_wait_for_condition(
            Keys.TAB, lambda lines: any(
                f"cat {completed}{suffix}" in line for line in lines
            )
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize(("argument", "literal_name"), [
    ("'./space", "space name.txt"),
    ("./'space", "'space name.txt"),
    ('./"space', '"space name.txt'),
    ("./space\\ na", "space\\ name.txt"),
])
def test_tab_keeps_user_quoted_or_escaped_command_text(
    argument, literal_name, tmp_path, ytnova_binary
):
    (tmp_path / "space name.txt").write_text("unused")
    command = "cat " + argument
    whole_command_directory = tmp_path / command.rsplit("/", 1)[0]
    whole_command_directory.mkdir()
    (whole_command_directory / literal_name).write_text("unused")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            "x", lambda lines: any("COMMAND (" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            "\x0b" + command, lambda lines: any(command + "_" in line for line in lines)
        )
        tui.send_keystroke(Keys.TAB)
        assert any(command + "_" in line for line in tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            Keys.ESC, lambda lines: all("COMMAND (" not in line for line in lines)
            and any("J compare" in line for line in lines)
        )
    finally:
        tui.quit()
