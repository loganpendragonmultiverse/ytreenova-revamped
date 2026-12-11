from helpers_ui import footer_text_from_lines, screen_text
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def test_tagged_execute_redraws_updated_file_list_when_command_returns(
    tmp_path, ytnova_binary
):
    source = tmp_path / "source.txt"
    report = tmp_path / "tagged-report.txt"
    source.write_text("selected data", encoding="utf-8")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text(source.name), screen_text(tui)
        tui.send_keystroke(Keys.CTRL_T)
        tui.send_keystroke("\x18")
        assert tui.wait_for_text("COMMAND"), screen_text(tui)
        tui.send_keystroke(Keys.CTRL_U + f": > {report.name}" + Keys.ENTER)
        assert tui.wait_for_text("Hit return to continue"), screen_text(tui)
        assert tui.send_and_wait_for_condition(
            Keys.ENTER,
            lambda lines: any(report.name in line for line in lines)
            and "f1 help" in footer_text_from_lines(lines),
            timeout=4.0,
        ), screen_text(tui)
        assert report.is_file()
    finally:
        tui.quit()
