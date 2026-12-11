import re

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


HEADER = "h"
SOURCE = "c"


def member(directory, extension):
    return f"{directory}.{extension}"


def pattern(extension):
    return f"<*.{extension}>"


@pytest.fixture
def tree(tmp_path, ytnova_binary):
    for name in ("aaa", "zzz"):
        child = tmp_path / name
        child.mkdir()
        for suffix in (HEADER, SOURCE):
            (child / f"{name}.{suffix}").touch()
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nSPLIT_HEADER_PATHS=both\n")
    ui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(36, 200))
    try:
        assert ui.wait_for_text("zzz")
        yield ui
    finally:
        ui.quit()


def test_escape_in_tree(tree):
    tree.send_keystroke(Keys.DOWN)
    assert tree.wait_for_text("/aaa")
    tree.send_keystroke(Keys.ESC)
    tree.send_keystroke("f")
    assert tree.wait_for_text("FILTER:")
    tree.send_keystroke(Keys.ESC)
    assert tree.wait_for_text("dir view")
    assert tree.wait_for_text("/aaa")
    assert tree.wait_for_text(member("aaa", HEADER))


def test_peer_filter(tree):
    tree.send_keystroke(Keys.F8)
    assert tree.wait_for_text("L*")
    tree.send_keystroke("f")
    assert tree.wait_for_text("FILTER:")
    tree.send_keystroke("\x15*.h\r")
    assert tree.wait_for_text(pattern(HEADER))
    tree.send_keystroke("\t")
    assert tree.wait_for_text("R*")
    tree.send_keystroke("f")
    assert tree.wait_for_condition(
        lambda lines: any(re.search(r"FILTER:\s+\*(?!\.)", line) for line in lines)
    )


def tree_style(tree, name):
    # Match the branch label, ignoring header paths and file extensions.
    for row, line in enumerate(tree.get_screen_dump()):
        match = re.search(r"(?<!/)" + name + r"(?!\.)", line)
        if match:
            cell = tree.screen.buffer[row][match.start()]
            return cell.fg, cell.bg, cell.reverse, cell.bold, cell.underscore
    pytest.fail(f"Missing tree branch {name}")


@pytest.mark.parametrize("move_up", [False, True])
def test_showall_keeps_other_tree_local(tree, move_up):
    tree.send_keystroke(Keys.F8)
    assert tree.wait_for_text("L*")
    for suffix in (HEADER, SOURCE):
        tree.send_keystroke(Keys.END)
        assert tree.wait_for_text(f"zzz.{suffix}")
        tree.send_keystroke("f")
        assert tree.wait_for_text("FILTER:")
        tree.send_keystroke(f"\x15*.{suffix}\r")
        assert tree.wait_for_text(f"<*.{suffix}>")
        if suffix == "h":
            selected = tree_style(tree, "zzz")
            assert selected != tree_style(tree, "aaa")
            tree.send_keystroke("\t")
            assert tree.wait_for_text("R*")
    tree.send_keystroke("s")
    assert tree.wait_for_text("file view")
    assert tree.wait_for_text(member("aaa", SOURCE))
    tree.send_keystroke("\t")
    assert tree.wait_for_text("L*")
    if move_up:
        tree.send_keystroke(Keys.UP)
    target, other = ("aaa", "zzz") if move_up else ("zzz", "aaa")
    assert tree.wait_for_condition(
        lambda lines: any(re.search(r"L\* \S+/" + target + r"\s", line) for line in lines)
        and all(token in "\n".join(lines) for token in
                (pattern(HEADER), pattern(SOURCE), member("aaa", SOURCE), member("zzz", SOURCE), member(target, HEADER), "dir view"))
        and member(other, HEADER) not in "\n".join(lines)
    )
    assert tree_style(tree, target) == selected
    assert tree_style(tree, other) != selected
    tree.send_keystroke(Keys.ENTER)
    assert tree.wait_for_text("file view")
    assert tree.wait_for_text(member(target, HEADER))
    assert all(member(other, HEADER) not in line for line in tree.get_screen_dump())
