"""Verify that contextual aliases dispatch the selected built-in action."""

import pytest

from helpers_ui import footer_lines, screen_text
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _write_bindings(root, rows):
    config = root / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(rows, encoding="utf-8")
    (root / "alpha.txt").write_text("payload\n", encoding="utf-8")


@pytest.mark.parametrize(("token", "key"), [
    ("B", "B"),
    ("F11", "\x1b[23~"),
    ("F12", "\x1b[24~"),
])
def test_compare_alias_preserves_vi_input(ytnova_binary, tmp_path, token, key):
    _write_bindings(
        tmp_path,
        f"[FILE]\n{token} | {token} | Compare | ACTION_COMPARE_FILE |\n",
    )
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nVI_KEYS=1\n", encoding="utf-8")
    (tmp_path / "beta.txt").write_text("next\n", encoding="utf-8")
    tui = YtreeNovaTUI(ytnova_binary, cwd=str(tmp_path), dimensions=(50, 240))
    try:
        assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        footer = "\n".join(footer_lines(tui))
        assert f"{token} " in footer, footer
        tui.send_keystroke("j")
        tui.send_keystroke(key)
        assert tui.wait_for_condition(
            lambda lines: any("COMPARE TARGET:" in line and "beta.txt" in line
                              for line in lines)
        ), screen_text(tui)
    finally:
        tui.quit()


def test_copy_and_move_can_swap_lowercase_keys(ytnova_binary, tmp_path):
    _write_bindings(
        tmp_path,
        "[FILE]\nm | m | Copy | ACTION_CMD_C |\n"
        "c | c | Move | ACTION_CMD_M |\n",
    )
    tui = YtreeNovaTUI(ytnova_binary, cwd=str(tmp_path), dimensions=(50, 240))
    try:
        assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        tui.send_keystroke("m")
        assert tui.wait_for_text("COPY: alpha.txt"), screen_text(tui)
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_condition(
            lambda lines: not any("COPY: alpha.txt" in line for line in lines)
        ), screen_text(tui)
        tui.send_keystroke("c")
        assert tui.wait_for_text("MOVE: alpha.txt"), screen_text(tui)
    finally:
        tui.quit()
