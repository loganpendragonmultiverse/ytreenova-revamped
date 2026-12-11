from test_integrated_compare import _open
from ytnova_keys import Keys


def test_compare_modal_uses_configured_actions_and_repaints_help(ytnova_binary, tmp_path):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(
        "[COMPARE]\n"
        "B | B | Next change | ACTION_COMPARE_NEXT_CHANGE |\n"
        "Y | Y | Previous change | ACTION_COMPARE_PREVIOUS_CHANGE |\n"
        "W | W | Layout | ACTION_COMPARE_LAYOUT |\n"
        "F11 | F11 | Help | ACTION_HELP |\n"
        "F12 | F12 | Return | ACTION_QUIT |\n",
        encoding="utf-8",
    )
    same = "".join(f"equal_{i}\n" for i in range(80))
    (tmp_path / "a_source.txt").write_text("OLD_FIRST\n" + same + "OLD_LAST\n")
    (tmp_path / "z_target.txt").write_text("NEW_FIRST\n" + same + "NEW_LAST\n")
    tui = _open(ytnova_binary, tmp_path)
    try:
        assert tui.wait_for_text("B Next change")
        assert tui.wait_for_text("F12 Return")
        assert tui.wait_for_text("OLD_FIRST")
        tui.send_keystroke("B")
        assert tui.wait_for_text("OLD_LAST")
        tui.send_keystroke("W")
        assert tui.wait_for_text("stacked")
        tui.send_keystroke("\x1b[23~")
        assert tui.wait_for_text("COMPARISON HELP")
        assert tui.wait_for_text("B/Y: next/previous difference")
        assert tui.wait_for_text("F11 or Esc")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("OLD_LAST")
        tui.send_keystroke("Y")
        assert tui.wait_for_text("OLD_FIRST")
        tui.send_keystroke("\x1b[24~")
        assert tui.wait_for_text("J compare")
    finally:
        tui.quit()
