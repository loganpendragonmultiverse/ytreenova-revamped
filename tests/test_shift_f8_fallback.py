"""The shipped Shift+F8 wire keeps its identity with an incomplete key database."""
import os
import shlex
import subprocess

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.fixture(scope="module")
def key_fallback_driver(tmp_path_factory):
    output = tmp_path_factory.mktemp("key-fallback") / "driver"
    subprocess.run(
        [*shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
         "-Iinclude", "tests/terminal_key_fallback_driver.c",
         "src/ui/terminal_input.c", "-o", str(output)],
        check=True,
    )
    return output


@pytest.mark.parametrize("mode,expected", [
    ("missing", "RESULT=0 CALLS=1 SWAP=1 F8=0 ESC=0 SESSION=1"),
    ("existing", "RESULT=0 CALLS=0 SWAP=0 F8=1 ESC=0 SESSION=1"),
    ("same", "RESULT=0 CALLS=0 SWAP=1 F8=0 ESC=0 SESSION=1"),
    ("prefix", "RESULT=0 CALLS=0 SWAP=0 F8=0 ESC=1 SESSION=1"),
    ("failure", "RESULT=-1 CALLS=1 SWAP=0 F8=0 ESC=0 SESSION=0"),
    ("no-screen", "RESULT=0 CALLS=0 SWAP=0 F8=0 ESC=0 SESSION=1"),
])
def test_missing_modified_key_mapping_boundary(key_fallback_driver, mode, expected):
    result = subprocess.run([str(key_fallback_driver), mode],
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == expected


@pytest.fixture(scope="module")
def missing_shift_f8_terminfo(tmp_path_factory):
    root = tmp_path_factory.mktemp("missing-shift-f8")
    source = root / "entry.ti"
    source.write_text("ytnova-no-shift-f8|xterm without shifted F8,\n"
                      "\tkf20@,\n\tuse=xterm,\n", encoding="ascii")
    subprocess.run(["tic", "-x", "-o", str(root), str(source)], check=True)
    return {"TERM": "ytnova-no-shift-f8", "TERMINFO": str(root)}


@pytest.mark.parametrize("protocol", ["enhanced", "legacy"])
def test_shift_f8_swaps_preview_when_capability_is_missing(
    ytnova_binary, tmp_path, missing_shift_f8_terminfo, protocol
):
    (tmp_path / "a_left.txt").write_text("LEFT_PREVIEW_SENTINEL\n")
    (tmp_path / "b_right.txt").write_text("RIGHT_PREVIEW_SENTINEL\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra=missing_shift_f8_terminfo,
                       keyboard_protocol=protocol)
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        if not tui.wait_for_text("J compare", timeout=0.3):
            tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke(Keys.DOWN)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("LEFT_PREVIEW_SENTINEL")
        assert tui.wait_for_text("RIGHT_PREVIEW_SENTINEL")
        tui.send_keystroke(Keys.SHIFT_F8)
        assert tui.wait_for_condition(
            lambda screen: all(text in "\n".join(screen) for text in
                               ("LEFT_PREVIEW_SENTINEL", "RIGHT_PREVIEW_SENTINEL"))
            and "\n".join(screen).index("RIGHT_PREVIEW_SENTINEL")
            < "\n".join(screen).index("LEFT_PREVIEW_SENTINEL")
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("J compare")
        assert tui.wait_for_condition(
            lambda screen: all(text not in "\n".join(screen) for text in
                               ("LEFT_PREVIEW_SENTINEL", "RIGHT_PREVIEW_SENTINEL"))
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()
