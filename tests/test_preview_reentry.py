"""Cross-volume split reentry, with selective logging and the real PTY."""
import sys

import pytest

from test_dual_preview import _both, _absent
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize("watched", [False, pytest.param(
    True, marks=pytest.mark.skipif(sys.platform != "linux", reason="inotify")
)])
@pytest.mark.parametrize("depth", [1, 3])
def test_preview_split_reentry_after_peer_refresh(ytnova_binary, tmp_path, watched, depth):
    first, second = tmp_path / "first", tmp_path / "second"
    for folder, name in ((first, "alpha"), (second, "bravo")):
        folder.mkdir()
        (folder / (name + ".txt")).write_text(
            "".join(f"{name}_row_{i:03d}\n" for i in range(100))
        )
        (folder / "sub" / "deep").mkdir(parents=True)
    (first / ".ytnova").write_text(
        f"[GLOBAL]\nAUTO_REFRESH={int(watched)}\nTREEDEPTH={depth}\n"
    )
    ui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(first))
    try:
        assert ui.wait_for_text("alpha.txt")
        assert ui.send_and_wait_for_screen_change(Keys.F8)
        assert ui.send_and_wait_for_screen_change(Keys.TAB)
        assert ui.send_and_wait_for_screen_change(Keys.LOG)
        ui.send_keystroke(Keys.CTRL_U + str(second) + Keys.ENTER)
        assert ui.wait_for_text("bravo.txt")
        ui.send_keystroke("f")
        assert ui.wait_for_text("FILTER:")
        ui.send_keystroke(Keys.CTRL_U + "*.txt" + Keys.ENTER)
        assert ui.wait_for_text("<*.txt>")
        ui.send_keystroke(Keys.TAB)
        ui.send_keystroke(Keys.F7)
        _both(ui, "alpha_row_000", "bravo_row_000")
        ui.send_keystroke("\x0e")
        _absent(ui, "alpha_row_000")
        ui.send_keystroke(Keys.TAB)
        (second / "zulu.txt").write_text("another file")
        (second / "hidden.log").write_text("excluded by the right filter")
        if not watched:
            ui.send_keystroke(Keys.F5)
        assert ui.wait_for_text("zulu.txt")
        _both(ui, "alpha_row_001", "bravo_row_000")
        _absent(ui, "alpha_row_000")
        _absent(ui, "hidden.log")
        ui.send_keystroke(Keys.TAB)
        ui.send_keystroke(Keys.F8)
        _absent(ui, "bravo_row_000")
        ui.send_keystroke(Keys.F8)
        _both(ui, "alpha_row_001", "bravo_row_000")
        _absent(ui, "alpha_row_000")
        _absent(ui, "hidden.log")
        ui.send_keystroke(Keys.TAB)
        ui.send_keystroke("f")
        assert ui.wait_for_condition(
            lambda lines: any("FILTER:" in line and "*.txt" in line for line in lines)
        ), "\n".join(ui.get_screen_dump())
        ui.send_keystroke(Keys.ESC)
    finally:
        ui.quit()
