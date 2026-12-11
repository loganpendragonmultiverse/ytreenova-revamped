
"""F7 hints describe effective preview chords without changing dispatch."""
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys
from helpers_ui import footer_lines

def preview(binary, tmp_path, protocol, tagged=False):
    (tmp_path / "alpha.txt").write_text("".join(f"PREVIEW_ROW_{i:03d} payload\n" for i in range(120)))
    tui = YtreeNovaTUI(executable=binary, cwd=str(tmp_path),
                       dimensions=(40, 240), keyboard_protocol=protocol)
    assert tui.send_and_wait_for_screen_change(Keys.ENTER)
    assert tui.wait_for_text("J compare")
    if tagged:
        tui.send_keystroke(Keys.CTRL_T)
    tui.send_keystroke(Keys.F7)
    assert tui.wait_for_text("PREVIEW_ROW_000")
    return tui

def test_legacy_preview_footer_does_not_offer_scroll_chord_as_move(ytnova_binary, tmp_path):
    tui = preview(ytnova_binary, tmp_path, "legacy")
    try:
        footer = "\n".join(footer_lines(tui))
        assert "ctrl+n" not in footer.lower(), footer
    finally:
        tui.quit()

def test_legacy_preview_ctrl_n_scrolls_without_move(ytnova_binary, tmp_path):
    tui = preview(ytnova_binary, tmp_path, "legacy")
    try:
        tui.send_keystroke("\x0e")
        assert tui.wait_for_condition(lambda screen_lines:
            "PREVIEW_ROW_000" not in "\n".join(screen_lines)
            and "PREVIEW_ROW_001" in "\n".join(screen_lines))
        screen_text = "\n".join(tui.get_screen_dump())
        assert "MOVE:" not in screen_text
    finally:
        tui.quit()

def test_enhanced_preview_ctrl_m_moves_tagged(ytnova_binary, tmp_path):
    tui = preview(ytnova_binary, tmp_path, "enhanced", tagged=True)
    try:
        footer = "\n".join(footer_lines(tui))
        assert "ctrl+m" in footer.lower(), footer
        tui.send_keystroke("\x1b[109;5u")
        assert tui.wait_for_text("MOVE: TAGGED FILES"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()

