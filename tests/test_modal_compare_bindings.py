import pytest

from test_integrated_compare import _open
from ytnova_keys import Keys


@pytest.mark.parametrize(
    ("help_binding", "help_key"),
    [("F1", Keys.F1), ("F11", "\x1b[23~")],
)
def test_compare_modal_uses_configured_actions_and_repaints_help(
    ytnova_binary, tmp_path, help_binding, help_key
):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(
        "[COMPARE]\n"
        "B | B | Next change | ACTION_COMPARE_NEXT_CHANGE |\n"
        "Y | Y | Previous change | ACTION_COMPARE_PREVIOUS_CHANGE |\n"
        "W | W | Layout | ACTION_COMPARE_LAYOUT |\n"
        f"{help_binding} | {help_binding} | Help | ACTION_HELP |\n"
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
        tui.send_keystroke(help_key)
        assert tui.wait_for_text("COMPARISON HELP")
        assert tui.wait_for_text("B/Y: next/previous difference")
        assert tui.wait_for_text(f"{help_binding} or Esc")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("OLD_LAST")
        tui.send_keystroke("Y")
        assert tui.wait_for_text("OLD_FIRST")
        tui.send_keystroke("\x1b[24~")
        assert tui.wait_for_text("J compare")
    finally:
        tui.quit()
