import os
from pathlib import Path

import pytest
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _preview_session(binary, tmp_path, script, peer=False):
    source = tmp_path / "source"
    source.mkdir()
    selected = source / "a spaced; literal.txt"
    selected.write_text("INTERNAL_DISK_PREVIEW\n", encoding="utf-8")
    if peer:
        (source / "z peer.txt").write_text("PEER_SOURCE\n", encoding="utf-8")
    helper = tmp_path / "render file"
    helper.write_text("#!/bin/sh\n" + script, encoding="utf-8")
    helper.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(
        f"[GLOBAL]\nPREVIEW_HELPER={helper}\nCONFIRMQUIT=0\n",
        encoding="utf-8",
    )
    env = {"HOME": str(tmp_path), "TMPDIR": str(tmp_path), "PATH": os.environ["PATH"]}
    tui = YtreeNovaTUI(
        executable=binary, cwd=str(source), args=["-p", str(profile)], env_extra=env,
    )
    assert tui.wait_for_text("a spaced;")
    return tui, selected


def test_preview_helper_keeps_literal_path_and_reuses_capture(ytnova_binary, tmp_path):
    tui, selected = _preview_session(
        ytnova_binary, tmp_path,
        "printf '%s\\n' \"$1\" >> \"$HOME/invocations\"\n"
        "printf 'HELPER_DISK_PREVIEW\\n'\n",
    )
    calls = tmp_path / "invocations"
    try:
        assert tui.send_and_wait_for_condition(
            Keys.F7, lambda lines: any("HELPER_DISK_PREVIEW" in line for line in lines),
        )
        tui.child.setwinsize(31, 100)
        tui.screen.resize(31, 100)
        assert tui.wait_for_text("HELPER_DISK_PREVIEW")
        assert [Path(line) for line in calls.read_text().splitlines()] == [selected]
        tui.send_keystroke(Keys.F5)
        assert tui.wait_for_condition(
            lambda _lines: calls.exists() and len(calls.read_text().splitlines()) == 2
        )
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_condition(
            lambda snapshot: all("HELPER_DISK_PREVIEW" not in line for line in snapshot)
        )
        tui.send_keystroke(Keys.QUIT)
        assert tui.wait_for_exit()
    finally:
        tui.quit()
    assert not list(tmp_path.glob("ytnova_render_*"))


@pytest.mark.parametrize("script", [
    "printf BROKEN_OUTPUT; exit 7\n",
    "printf 'BROKEN_OUTPUT\\000'\n",
    "yes BROKEN_OUTPUT\n",
    "sleep 4; printf BROKEN_OUTPUT\n",
])
def test_preview_helper_falls_back_on_error_or_limit(ytnova_binary, tmp_path, script):
    tui, _selected = _preview_session(ytnova_binary, tmp_path, script)
    try:
        assert tui.send_and_wait_for_condition(
            Keys.F7, lambda lines: any("INTERNAL_DISK_PREVIEW" in line for line in lines),
            timeout=2.5,
        )
        assert all("BROKEN_OUTPUT" not in line for line in tui.get_screen_dump())
        assert not list(tmp_path.glob("ytnova_render_*"))
    finally:
        tui.quit()



def test_preview_helper_keeps_split_capture_paths_independent(ytnova_binary, tmp_path):
    tui, _selected = _preview_session(
        ytnova_binary, tmp_path,
        "case \"$1\" in\n"
        "  */z*) printf 'HELPER_RIGHT_PANE\\n';;\n"
        "  *) printf 'HELPER_LEFT_PANE\\n';;\n"
        "esac\n",
        peer=True,
    )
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
        assert tui.wait_for_text("HELPER_LEFT_PANE")
        assert tui.wait_for_text("HELPER_RIGHT_PANE")
    finally:
        tui.quit()
