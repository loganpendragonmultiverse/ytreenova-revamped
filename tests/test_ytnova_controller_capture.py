"""Mixed expect/poll consumers must observe one complete terminal stream."""
import sys

import pytest

from ytnova_control import YtreeNovaController


@pytest.fixture
def terminal_controller(tmp_path):
    terminal = tmp_path / "terminal-fixture"
    terminal.write_text(
        f"#!{sys.executable}\n"
        "import os, tty\n"
        "tty.setraw(0)\n"
        "os.write(1, b'\\x1b[2J\\x1b[HPath: fixture\\x1b[4;1Hmember-ready')\n"
        "while True:\n"
        "    key = os.read(0, 1)\n"
        "    if not key or key == b'q': break\n"
        "    if key == b'u': os.write(1, b'\\x1b[5;1HAFTER!')\n"
        "    if key == b'v': os.write(1, b'+DELTA')\n",
        encoding="utf-8",
    )
    terminal.chmod(0o755)
    controller = YtreeNovaController(str(terminal), str(tmp_path))
    try:
        yield controller
    finally:
        controller.quit()


def test_expect_reads_preserve_screen_before_incremental_poll_update(terminal_controller):
    controller = terminal_controller
    controller.child.expect("member-ready")
    controller.child.send("u")
    assert controller.wait_for_text("AFTER!")
    assert any("Path: fixture" in line for line in controller.peek_screen_dump())
    assert any("member-ready" in line for line in controller.peek_screen_dump())


def test_poll_reads_remain_available_to_expect(terminal_controller):
    controller = terminal_controller
    assert controller.wait_for_text("member-ready")
    controller.child.expect("member-ready")
    controller.child.send("u")
    controller.child.expect("AFTER!")
    assert any("AFTER!" in line for line in controller.peek_screen_dump())
    assert any("Path: fixture" in line for line in controller.peek_screen_dump())


def test_polled_append_is_not_duplicated_or_replayed_by_expect(terminal_controller):
    controller = terminal_controller
    assert controller.wait_for_text("member-ready")
    controller.child.send("u")
    assert controller.wait_for_text("AFTER!")
    controller.child.send("v")
    assert controller.wait_for_text("+DELTA")
    assert sum(line.count("+DELTA") for line in controller.peek_screen_dump()) == 1
    controller.child.expect(r"\+DELTA")
    assert sum(line.count("+DELTA") for line in controller.get_screen_dump()) == 1
