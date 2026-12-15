"""The dedicated command end key is opt-in. Shell syntax stays editable."""

import pexpect
import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


F12 = "\x1b[24~"
PASTE_START = "\x1b[200~"
PASTE_END = "\x1b[201~"


def open_prompt(tmp_path, binary, action, enabled=True):
    root = tmp_path / "disk"
    root.mkdir()
    (root / "seed.txt").write_text("payload", encoding="utf-8")
    profile = tmp_path / "profile"
    setting = "COMMAND_TERMINATOR=F12\n" if enabled else ""
    profile.write_text(f"[GLOBAL]\n{setting}", encoding="utf-8")
    tui = YtreeNovaTUI(
        executable=binary, cwd=str(root), args=["-p", str(profile)],
        env_extra={"HOME": str(tmp_path)},
    )
    assert tui.wait_for_text("seed.txt")
    tui.send_keystroke(action)
    assert tui.wait_for_text("COMMAND (" if action == "x" else "Pipe-Command")
    return tui


@pytest.mark.parametrize("action", ["x", "p"])
def test_opt_in_end_key_submits_command(ytnova_binary, tmp_path, action):
    marker = tmp_path / "reply"
    tui = open_prompt(tmp_path, ytnova_binary, action)
    try:
        command = "printf '%s' 'two; words' > ../reply;" if action == "x" else "cat > ../reply"
        tui.send_keystroke("\x15" + command)
        assert tui.wait_for_text("../reply")
        assert not marker.exists()
        tui.send_keystroke(F12)
        assert tui.wait_for_condition(lambda _: marker.exists() and marker.stat().st_size)
        expected = "two; words" if action == "x" else "seed.txt\n"
        assert marker.read_text() == expected
        if action == "p":
            # The pipe child can finish before the interactive parent returns.
            assert tui.wait_for_text("Hit return to continue")
            tui.send_keystroke(Keys.ENTER)
            assert tui.wait_for_condition(
                lambda lines: any("dir view" in line for line in lines)
                and not any("Hit return" in line for line in lines)
            )
            tui.send_keystroke(Keys.QUIT)
            tui.send_keystroke(Keys.CONFIRM_YES)
            tui.child.expect(pexpect.EOF, timeout=5)
            tui.child.close()
            assert tui.child.exitstatus == 0
    finally:
        tui.quit()


def test_default_command_end_key_is_enter(ytnova_binary, tmp_path):
    marker = tmp_path / "reply"
    tui = open_prompt(tmp_path, ytnova_binary, "x", enabled=False)
    try:
        tui.send_keystroke(f"\x15touch '{marker}'" + F12 + " #editable")
        assert tui.wait_for_text("#editable")
        assert not marker.exists()
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_condition(lambda _: marker.exists())
    finally:
        tui.quit()


def test_paste_cannot_trigger_configured_end_key(ytnova_binary, tmp_path):
    marker = tmp_path / "reply"
    tui = open_prompt(tmp_path, ytnova_binary, "x")
    try:
        command = f"touch '{marker}';"
        tui.send_keystroke("\x15" + PASTE_START + command + F12 + "\r\n" + PASTE_END)
        tui.send_keystroke(" #still_editable")
        assert tui.wait_for_text("#still_editable")
        assert not marker.exists()
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("dir view")
        assert not marker.exists()
    finally:
        tui.quit()


def test_raw_shell_syntax_does_not_terminate_prompt(ytnova_binary, tmp_path):
    marker = tmp_path / "reply"
    tui = open_prompt(tmp_path, ytnova_binary, "x")
    try:
        command = rf"printf '%s' a\;b 'F12' '\n' > '{marker}';"
        tui.send_keystroke("\x15" + command + " #editable")
        assert tui.wait_for_text("#editable")
        assert not marker.exists()
        tui.send_keystroke(F12)
        assert tui.wait_for_condition(lambda _: marker.exists() and marker.stat().st_size)
        assert marker.read_text() == r"a;bF12\n"
    finally:
        tui.quit()


def test_command_end_key_is_visible_only_when_enabled(ytnova_binary, tmp_path):
    tui = open_prompt(tmp_path, ytnova_binary, "x")
    try:
        assert tui.wait_for_text("F12")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("dir view")
        tui.send_keystroke("f")
        assert tui.wait_for_text("FILTER:")
        assert not any("F12" in row for row in tui.get_screen_dump())
        tui.send_keystroke("sample" + F12 + "suffix")
        assert tui.wait_for_text("samplesuffix")
    finally:
        tui.quit()


def test_kitty_unicode_code_point_cannot_alias_end_key(ytnova_binary, tmp_path):
    marker = tmp_path / "reply"
    tui = open_prompt(tmp_path, ytnova_binary, "x")
    try:
        tui.send_keystroke("\x15touch ../reply")
        assert tui.wait_for_text("../reply")
        # U+0114 happens to have the same integer value as ncurses KEY_F(12).
        tui.send_keystroke("\x1b[276;1u")
        tui.send_keystroke(" #safe")
        assert tui.wait_for_text("#safe")
        assert not marker.exists()
    finally:
        tui.quit()


def test_custom_action_blocks_prompt_key(ytnova_binary, tmp_path):
    catalog = tmp_path / ".config" / "ytnova"
    catalog.mkdir(parents=True)
    (catalog / "commands.conf").write_text(
        "dir | F12 | F12 | Example | user-command | touch ../custom\n",
        encoding="utf-8",
    )
    tui = open_prompt(tmp_path, ytnova_binary, "x")
    try:
        tui.send_keystroke("\x15touch ../reply" + F12 + " #editing")
        assert tui.wait_for_text("#editing")
        assert not (tmp_path / "reply").exists()
        assert not (tmp_path / "custom").exists()
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("dir view")
        tui.send_keystroke(F12)
        assert tui.wait_for_condition(lambda _: (tmp_path / "custom").exists())
    finally:
        tui.quit()
