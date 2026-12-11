"""Help key tokens follow the action that the invoking pane dispatches."""

import re

import pytest

from helpers_ui import drive_action_until, footer_lines, screen_text
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize("action,old_key,prompt", [
    ("ACTION_CMD_C", "C", "COPY:"),
    ("ACTION_CMD_M", "M", "MOVE:"),
])
def test_file_help_uses_the_dispatched_remapped_key(ytnova_binary, tmp_path, action, old_key, prompt):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(
        f"[FILE]\nB | B | Operation | {action} |\n"
        f"{old_key} | {old_key} | Custom command | user-command | true\n",
        encoding="utf-8",
    )
    (tmp_path / "alpha.txt").write_text("payload\n", encoding="utf-8")
    tui = YtreeNovaTUI(ytnova_binary, cwd=str(tmp_path), dimensions=(50, 240))
    try:
        assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        footer = "\n".join(footer_lines(tui))
        assert "B/" in footer
        tui.send_keystroke("B")
        assert tui.wait_for_text(prompt + " alpha.txt")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_condition(
            lambda screen_lines: not any(prompt in line for line in screen_lines)
        )
        assert tui.send_and_wait_for_screen_change(Keys.F1)
        assert drive_action_until(
            tui, Keys.DOWN,
            lambda screen_lines: any(re.search(r"\b[B" + old_key + r"]:", line) for line in screen_lines),
            max_actions=40, timeout=0.2,
        ), screen_text(tui)
        help_text = screen_text(tui)
        assert re.search(r"\bB:", help_text), help_text
        assert not re.search(r"\b" + old_key + ":", help_text), help_text
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("alpha.txt")
    finally:
        tui.quit()


@pytest.mark.parametrize("context", ["DIR", "ARCHIVE_DIR", "ARCHIVE_FILE"])
def test_help_captures_the_invoking_command_context(ytnova_binary, tmp_path, context):
    from test_footer_command_inventory import _create_tar, _open_selected_archive

    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(
        f"[{context}]\nB | B | Copy | ACTION_CMD_C |\n"
        "C | C | Custom command | user-command | true\n", encoding="utf-8",
    )
    if context == "DIR":
        (tmp_path / "alpha.txt").write_text("payload\n", encoding="utf-8")
    else:
        _create_tar(tmp_path / "inside.tar", {"alpha.txt": "payload"})
    tui = YtreeNovaTUI(ytnova_binary, cwd=str(tmp_path), dimensions=(50, 220))
    try:
        if context.startswith("ARCHIVE"):
            _open_selected_archive(tui)
            if context == "ARCHIVE_FILE":
                assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        assert re.search(r"\bB(?:/\S+)?\s+copy\b", "\n".join(footer_lines(tui)), re.I), screen_text(tui)
        assert tui.send_and_wait_for_screen_change(Keys.F1)
        assert drive_action_until(
            tui, Keys.DOWN,
            lambda lines: any(re.search(r"\bB:", line) for line in lines),
            max_actions=60, timeout=0.2,
        ), screen_text(tui)
        text = screen_text(tui)
        assert "{key:" not in text
        assert not re.search(r"\bC:", text), text
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("alpha.txt")
    finally:
        tui.quit()


def test_read_only_archive_help_withholds_writing_keys(ytnova_binary, tmp_path):
    from test_footer_command_inventory import _create_cpio_crc, _open_selected_archive

    _create_cpio_crc(tmp_path / "inside.cpio", {"alpha.txt": "payload"})
    tui = YtreeNovaTUI(ytnova_binary, cwd=str(tmp_path), dimensions=(50, 220))
    try:
        _open_selected_archive(tui)
        assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        assert tui.send_and_wait_for_screen_change(Keys.F1)
        assert tui.wait_for_condition(
            lambda lines: any(re.search(r"\bC:", line) for line in lines)
        ), screen_text(tui)
        text = screen_text(tui)
        for writing_key in ("M", "D", "R"):
            assert not re.search(r"\b" + writing_key + ":", text), text
        assert "{key:" not in text
    finally:
        tui.quit()
