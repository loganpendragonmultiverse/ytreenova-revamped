import re

from helpers_ui import line_marks_file_as_tagged, tree_panel_selected_label, tree_row_visible
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _make_tree(tmp_path, sort_order="ascending"):
    root = tmp_path / "tree-root"
    root.mkdir()
    profile = tmp_path / "profile"
    profile.write_text(
        f"[GLOBAL]\nTREEDEPTH=6\nTREE_SORT={sort_order}\nHIDEDOTFILES=1\n",
        encoding="utf-8",
    )
    return root, profile


def _select(tui, key, label):
    assert tui.send_and_wait_for_condition(
        key, lambda lines: tree_panel_selected_label(lines) == label
    )


def _wait_for_tag(tui, filename, tagged):
    assert tui.wait_for_condition(
        lambda lines: any(
            filename in line and line_marks_file_as_tagged(line, filename) == tagged
            for line in lines
        )
    )


def test_descending_tree_order_applies_to_siblings_and_descent(tmp_path, ytnova_binary):
    root, profile = _make_tree(tmp_path, "descending")
    for relative in ("alpha", "beta/first", "beta/second", "zebra"):
        (root / relative).mkdir(parents=True)

    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(root), args=["-p", str(profile)],
        env_extra={"HOME": str(tmp_path)},
    )
    try:
        _select(tui, Keys.RIGHT, "zebra")
        _select(tui, Keys.TAB, "beta")
        _select(tui, Keys.RIGHT, "second")
        _select(tui, "\\", "beta")
        assert tree_row_visible(tui.get_screen_dump(), "second")
    finally:
        tui.quit()


def test_tree_batch_tags_logged_files_and_respects_filter(tmp_path, ytnova_binary):
    root, profile = _make_tree(tmp_path)
    leaf = root / "branch" / "leaf"
    leaf.mkdir(parents=True)
    (leaf / "allowed.txt").write_text("tag this", encoding="utf-8")
    (leaf / "excluded.bin").write_text("skip this", encoding="utf-8")
    hidden = root / ".private"
    hidden.mkdir()
    (hidden / "private.txt").write_text("leave hidden tags alone", encoding="utf-8")

    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(root), args=["-p", str(profile)],
        env_extra={"HOME": str(tmp_path)},
    )
    try:
        assert tui.wait_for_condition(lambda lines: tree_row_visible(lines, "leaf"))
        assert tui.send_and_wait_for_condition(
            Keys.FILTER, lambda lines: any("FILTER:" in line for line in lines)
        )
        tui.send_keystroke(Keys.CTRL_U + "*.txt" + Keys.ENTER)
        tui.send_keystroke(Keys.CTRL_T)
        _select(tui, Keys.END, "leaf")
        _wait_for_tag(tui, "allowed.txt", True)
        assert tui.wait_for_condition(
            lambda lines: sum(bool(re.search(r"\bTag:\s+1\b", line)) for line in lines) >= 2
        ), "\n".join(tui.get_screen_dump())

        assert tui.send_and_wait_for_condition(
            Keys.FILTER, lambda lines: any("FILTER:" in line for line in lines)
        )
        tui.send_keystroke(Keys.CTRL_U + "*" + Keys.ENTER)
        _wait_for_tag(tui, "excluded.bin", False)
        assert tui.send_and_wait_for_condition(
            "`", lambda lines: tree_row_visible(lines, ".private")
        )
        _select(tui, Keys.HOME, "tree-root")
        _select(tui, Keys.DOWN, ".private")
        _wait_for_tag(tui, "private.txt", False)

        tui.send_keystroke(Keys.CTRL_U)
        _select(tui, Keys.END, "leaf")
        _wait_for_tag(tui, "allowed.txt", False)
    finally:
        tui.quit()
