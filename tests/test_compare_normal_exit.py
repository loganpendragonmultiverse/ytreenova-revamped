"""Comparison returns to the file manager and completes ordinary process cleanup."""
import hashlib

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def test_j_returns_to_normal_process_exit(ytnova_binary, tmp_path):
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nCONFIRMQUIT=0\n")
    source = tmp_path / "a_source.txt"
    target = tmp_path / "z_target.txt"
    source.write_text("old\n")
    target.write_text("new\n")
    before = [hashlib.sha256(path.read_bytes()).digest()
              for path in (source, target)]
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("file view")
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(target) + Keys.ENTER)
        assert tui.wait_for_text("COMPARISON")
        tui.send_keystroke("q")
        assert tui.wait_for_text("J compare")
        tui.send_keystroke("q")
        assert tui.wait_for_exit()
        tui.child.close()
        assert tui.child.exitstatus == 0
        assert tui.child.signalstatus is None
        assert before == [hashlib.sha256(path.read_bytes()).digest()
                          for path in (source, target)]
    finally:
        tui.quit()
