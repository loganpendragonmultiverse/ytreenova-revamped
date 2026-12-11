import re

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def test_compact_columns_can_be_narrowed_widened_and_reset(tmp_path, ytnova_binary):
    for index in range(70):
        (tmp_path / f"f{index:02d}").touch()

    def column_gap(lines):
        for line in lines:
            if "f00" in line:
                entries = list(re.finditer(r"f\d{2}", line))
                if len(entries) >= 2:
                    return entries[1].start() - entries[0].start()
        return 0

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("f00")
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any("J compare" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            "5", lambda lines: any("Compact" in line for line in lines)
        )
        initial_gap = column_gap(tui.get_screen_dump())
        assert initial_gap > 0
        assert tui.send_and_wait_for_condition(
            "[", lambda lines: 0 < column_gap(lines) < initial_gap
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "]", lambda lines: column_gap(lines) == initial_gap
        )
        assert tui.send_and_wait_for_condition(
            "{", lambda lines: any("View:" in line and "Name" in line for line in lines)
        )
    finally:
        tui.quit()


def test_single_preview_list_width_can_change_and_reset(tmp_path, ytnova_binary):
    marker = "preview width marker"
    (tmp_path / "entry.txt").write_text(marker + "\n", encoding="utf-8")

    def preview_column(lines):
        return next((line.index(marker) for line in lines if marker in line), -1)

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("entry.txt")
        assert tui.send_and_wait_for_condition(Keys.F7, lambda lines: preview_column(lines) > 0)
        original = preview_column(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition("]", lambda lines: preview_column(lines) > original)
        assert tui.send_and_wait_for_condition("[", lambda lines: preview_column(lines) == original)
        assert tui.send_and_wait_for_condition("[", lambda lines: 0 < preview_column(lines) < original)
        assert tui.send_and_wait_for_condition("0", lambda lines: preview_column(lines) == original)
    finally:
        tui.quit()
