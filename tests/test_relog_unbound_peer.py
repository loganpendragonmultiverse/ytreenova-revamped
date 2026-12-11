"""A relog targets only panes bound to the reloaded volume."""
import pytest
from helpers_ui import line_marks_file_as_tagged
from test_relog_state import _prepare_split, _relog, _copy, _text, _visible_files
from ytnova_keys import Keys


@pytest.mark.parametrize("peer_focus", ["tree", "file"])
def test_relog_leaves_other_volume_peer_identity_focus_and_tags_frozen(ytnova_binary, tmp_path, peer_focus):
    root = tmp_path / "bound-volume"
    other = tmp_path / "other-volume"
    other.mkdir()
    for index in range(3):
        (other / f"other_{index:03d}.csv").write_text("other payload\n")
    tui = _prepare_split(ytnova_binary, root)
    try:
        _relog(tui, other, "other_000.csv")
        assert tui.wait_for_text("dir view"), _text(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke("t")
        _copy(tui, "other_001.csv")
        if peer_focus == "tree":
            tui.send_keystroke(Keys.ESC)
            assert tui.wait_for_text("dir view")
        tui.send_keystroke(Keys.TAB)
        _copy(tui, "alpha_140.txt")
        before = _visible_files(tui, "other")
        (root / "alpha" / "alpha_130x.txt").write_text("new\n")
        _relog(tui, root, "alpha_130x.txt")
        _copy(tui, "alpha_140.txt")
        assert _visible_files(tui, "other") == before
        assert any(line_marks_file_as_tagged(line, "other_000.csv")
                   for line in tui.get_screen_dump() if "other_000.csv" in line)
        tui.send_keystroke(Keys.TAB)
        if peer_focus == "tree":
            tui.send_keystroke("M")
            assert tui.wait_for_text("MAKE DIRECTORY"), _text(tui)
            tui.send_keystroke(Keys.ESC)
            tui.send_keystroke(Keys.ENTER)
            assert tui.wait_for_text("J compare")
        _copy(tui, "other_001.csv")
    finally:
        tui.quit()
