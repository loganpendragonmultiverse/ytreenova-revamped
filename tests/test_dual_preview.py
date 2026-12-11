"""Composing F7/F8 preserves pane identities and each preview's own viewport."""
import pytest
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _prepare(binary, root):
    (root / "a_left.txt").write_text("".join(f"LEFT_LINE_{i:03d}\n" for i in range(100)))
    (root / "b_right.txt").write_text("".join(f"RIGHT_LINE_{i:03d}\n" for i in range(100)))
    tui = YtreeNovaTUI(executable=binary, cwd=str(root))
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("J compare")
    tui.send_keystroke(Keys.F8)
    tui.send_keystroke(Keys.TAB)
    if not tui.wait_for_text("J compare", timeout=0.3):
        tui.send_keystroke(Keys.ENTER)
    tui.send_keystroke(Keys.DOWN)
    tui.send_keystroke(Keys.TAB)
    return tui


def _both(tui, left="LEFT_LINE_000", right="RIGHT_LINE_000"):
    assert tui.wait_for_text(left), "\n".join(tui.get_screen_dump())
    assert tui.wait_for_text(right), "\n".join(tui.get_screen_dump())


def _absent(tui, marker):
    assert tui.wait_for_condition(lambda snapshot: marker not in "\n".join(snapshot)), "\n".join(tui.get_screen_dump())


@pytest.mark.parametrize("entry", ["split-first", "preview-first"])
def test_preview_layers_compose_and_escape_removes_latest(ytnova_binary, tmp_path, entry):
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        if entry == "preview-first":
            tui.send_keystroke(Keys.F8)
            tui.send_keystroke(Keys.F7)
            assert tui.wait_for_text("LEFT_LINE_000")
            tui.send_keystroke(Keys.F8)
        else:
            tui.send_keystroke(Keys.F7)
        _both(tui)
        tui.send_keystroke(Keys.ESC)
        if entry == "preview-first":
            assert tui.wait_for_text("LEFT_LINE_000")
            _absent(tui, "RIGHT_LINE_000")
            tui.send_keystroke(Keys.F7)
        else:
            _absent(tui, "LEFT_LINE_000")
        # The source file remains selected after the composition is unwound.
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        assert tui.wait_for_text("a_left.txt")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


def test_dual_preview_scroll_focus_swap_and_resize(ytnova_binary, tmp_path):
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        tui.send_keystroke(Keys.F7)
        _both(tui)
        tui.send_keystroke("\x0e")  # Existing preview next-line control.
        _both(tui, left="LEFT_LINE_001")
        _absent(tui, "LEFT_LINE_000")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke("\x0e")
        _both(tui, left="LEFT_LINE_001", right="RIGHT_LINE_001")
        _absent(tui, "RIGHT_LINE_000")
        tui.send_keystroke(Keys.SHIFT_F8)
        assert tui.wait_for_condition(
            lambda snapshot: all(marker in "\n".join(snapshot) for marker in ("RIGHT_LINE_001", "LEFT_LINE_001"))
            and "\n".join(snapshot).index("RIGHT_LINE_001") < "\n".join(snapshot).index("LEFT_LINE_001")
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke("\x10")  # Only the active preview moves back.
        _both(tui, left="LEFT_LINE_001")
        tui.send_keystroke("o")
        _both(tui, left="LEFT_LINE_001")
        tui.child.setwinsize(30, 100)
        tui.screen.resize(30, 100)
        _both(tui, left="LEFT_LINE_001")
        tui.send_keystroke(Keys.F7)
        _absent(tui, "RIGHT_LINE_000")
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        assert tui.wait_for_text("b_right.txt")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize("dual,key", [(True, "O"), (False, "o"), (False, "O")])
def test_preview_retains_output_and_cancel(ytnova_binary, tmp_path, dual, key):
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        if not dual:
            tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("LEFT_LINE_000")
        tui.send_keystroke(key)
        assert tui.wait_for_text("Output to:")
        assert tui.wait_for_text("Hardcopy")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("LEFT_LINE_000")
        if dual:
            _both(tui)
            tui.send_keystroke("o")
            assert tui.wait_for_condition(lambda screen: "Output to:" not in "\n".join(screen))
            _both(tui)
    finally:
        tui.quit()


@pytest.mark.parametrize("payload,marker", [(b"", "a_left.txt"), (b"\x00\x01BINARY", "00 01 42 49"), (b"LARGE_SAFE_HEAD\n" + b"x\n" * 1000000, "LARGE_SAFE_HEAD")])
def test_dual_preview_empty_binary_large_and_refresh(ytnova_binary, tmp_path, payload, marker):
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        (tmp_path / "a_left.txt").write_bytes(payload)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text(marker)
        assert tui.wait_for_text("RIGHT_LINE_000")
        (tmp_path / "a_left.txt").write_text("REFRESHED_LEFT\n")
        tui.send_keystroke(Keys.F5)
        assert tui.wait_for_text("REFRESHED_LEFT")
        assert tui.wait_for_text("RIGHT_LINE_000")
        _absent(tui, "No files")
        assert tui.wait_for_text("b_right.txt")
        # A disappeared target fails safely while the other pane stays usable.
        (tmp_path / "a_left.txt").unlink()
        tui.send_keystroke(Keys.F5)
        assert tui.wait_for_text("RIGHT_LINE_000")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("RIGHT_LINE_001")
    finally:
        tui.quit()


def test_dual_archive_members_keep_independent_cache_and_refresh(ytnova_binary, tmp_path):
    from test_archive_ui import _create_tar, _enter_archive_from_selected_file

    archive = tmp_path / "members.tar"
    _create_tar(archive, {"a_left.txt": "ARCHIVE_LEFT\n", "b_right.txt": "ARCHIVE_RIGHT\n"})
    cache_dir = tmp_path / "preview_cache"
    cache_dir.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), env_extra={"TMPDIR": str(cache_dir)})
    try:
        _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        if not tui.wait_for_text("J compare", timeout=0.3):
            tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke(Keys.DOWN)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F7)
        _both(tui, "ARCHIVE_LEFT", "ARCHIVE_RIGHT")
        cached = list(cache_dir.glob("ytnova_preview_*"))
        assert len(cached) == 2
        assert {path.read_text() for path in cached} == {"ARCHIVE_LEFT\n", "ARCHIVE_RIGHT\n"}
        _create_tar(archive, {"a_left.txt": "ARCHIVE_NEW_LEFT\n", "b_right.txt": "ARCHIVE_NEW_RIGHT\n"})
        tui.send_keystroke(Keys.F5)
        _both(tui, "ARCHIVE_NEW_LEFT", "ARCHIVE_NEW_RIGHT")
        assert {path.read_text() for path in cache_dir.glob("ytnova_preview_*")} == {"ARCHIVE_NEW_LEFT\n", "ARCHIVE_NEW_RIGHT\n"}
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F8)
        assert tui.wait_for_text("ARCHIVE_NEW_RIGHT")
        _absent(tui, "ARCHIVE_NEW_LEFT")
        tui.send_keystroke(Keys.F7)
        if not tui.wait_for_text("J compare", timeout=0.3):
            tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY:"), "\n".join(tui.get_screen_dump())
        assert tui.wait_for_text("b_right.txt")
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke("q")
        if tui.wait_for_text("quit ytnova", timeout=0.3):
            tui.send_keystroke("Y")
        import pexpect
        tui.child.expect(pexpect.EOF, timeout=3)
    finally:
        tui.quit()
    assert not list(cache_dir.glob("ytnova_preview_*"))


@pytest.mark.parametrize("binding,key", [("o", "o"), ("O", "O"), ("o", "O")])
def test_dual_preview_preserves_explicit_user_command_precedence(ytnova_binary, tmp_path, binding, key):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(f"[FILE]\n{binding} | {binding} | UserOutput | user-command | printf COMMAND_RAN > command-result\n")
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        tui.send_keystroke(Keys.F7)
        _both(tui)
        tui.send_keystroke(key)
        result = tmp_path / "command-result"
        assert tui.wait_for_condition(lambda _: result.exists())
        assert result.read_text() == "COMMAND_RAN"
        tui.send_keystroke(Keys.ENTER)
        _both(tui)
    finally:
        tui.quit()


def test_dual_preview_restores_inactive_tree_focus_after_visiting_it(ytnova_binary, tmp_path):
    (tmp_path / "source.txt").write_text("TREE_RETURN_PREVIEW\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("source.txt")
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("TREE_RETURN_PREVIEW")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F7)
        _absent(tui, "TREE_RETURN_PREVIEW")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke("M")
        assert tui.wait_for_text("MAKE DIRECTORY"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


def test_tree_origin_dual_preview_with_empty_peer_stays_in_tree(ytnova_binary, tmp_path):
    (tmp_path / "source.txt").write_text("BLOCKED_PREVIEW_BODY\n")
    (tmp_path / "empty").mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("source.txt")
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.DOWN)
        assert tui.wait_for_condition(lambda screen: "/empty" in screen[0])
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("Both panes need a file")
        _absent(tui, "BLOCKED_PREVIEW_BODY")
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("M")
        assert tui.wait_for_text("MAKE DIRECTORY"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


def test_reopening_dual_preview_resets_retargeted_peer_scroll(ytnova_binary, tmp_path):
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        tui.send_keystroke(Keys.F7)
        _both(tui)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke("\x0e")
        _both(tui, right="RIGHT_LINE_001")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F8)
        _absent(tui, "RIGHT_LINE_001")
        tui.send_keystroke(Keys.F7)
        _absent(tui, "LEFT_LINE_000")
        (tmp_path / "b_right.txt").rename(tmp_path / "c_right.txt")
        (tmp_path / "c_right.txt").write_text("".join(f"RESEEDED_LINE_{i:03d}\n" for i in range(100)))
        tui.send_keystroke(Keys.F5)
        assert tui.wait_for_text("c_right.txt")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("LEFT_LINE_000")
        tui.send_keystroke(Keys.F8)
        _both(tui, right="RESEEDED_LINE_000")
    finally:
        tui.quit()


def test_dual_preview_unreadable_target_keeps_peer_usable(ytnova_binary, tmp_path):
    tui = _prepare(ytnova_binary, tmp_path)
    source = tmp_path / "a_left.txt"
    try:
        source.chmod(0)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("Error opening file:")
        assert tui.wait_for_text("RIGHT_LINE_000")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("RIGHT_LINE_001")
        source.chmod(0o600)
        tui.send_keystroke(Keys.F5)
        _both(tui, right="RIGHT_LINE_001")
    finally:
        source.chmod(0o600)
        tui.quit()


def test_shift_preview_scroll_repaints_only_the_active_preview(ytnova_binary, tmp_path):
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nAUTO_REFRESH=0\n")
    replacement = "RIGHT_REPLACEMENT"
    tui = _prepare(ytnova_binary, tmp_path)
    try:
        tui.send_keystroke(Keys.F7)
        _both(tui)
        (tmp_path / "b_right.txt").write_text(replacement + "\n")

        tui.send_keystroke("\x1b[1;2B")  # Shift+Down in xterm.
        _absent(tui, "LEFT_LINE_000")
        _both(tui, left="LEFT_LINE_001")
        assert not any(replacement in line for line in tui.peek_screen_dump())

        tui.send_keystroke("\x1b[1;2A")  # Shift+Up in xterm.
        _both(tui)
        tui.send_keystroke(Keys.F5)
        _both(tui, right=replacement)
    finally:
        tui.quit()


@pytest.mark.parametrize("file_origin", [False, True])
def test_closing_preview_split_keeps_active_volume(ytnova_binary, tmp_path, file_origin):
    left = tmp_path / "left-volume"
    right = tmp_path / "right-volume"
    left.mkdir()
    right.mkdir()
    (left / ".ytnova").write_text("[GLOBAL]\nAUTO_REFRESH=0\n")
    (left / "left-item.txt").write_text("LEFT_VOLUME_BODY\n")
    (right / "right-item.txt").write_text("RIGHT_VOLUME_BODY\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(left))

    try:
        assert tui.wait_for_text("left-item.txt")
        if file_origin:
            tui.send_keystroke(Keys.ENTER)
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        if file_origin:
            tui.send_keystroke(Keys.ESC)
        assert tui.send_and_wait_for_screen_change(Keys.LOG)
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_U + str(right) + Keys.ENTER,
            lambda lines: any("right-item.txt" in line for line in lines),
        ), "\n".join(tui.get_screen_dump())
        if file_origin:
            tui.send_keystroke(Keys.ENTER)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("LEFT_VOLUME_BODY")
        tui.send_keystroke(Keys.F8)
        _both(tui, "LEFT_VOLUME_BODY", "RIGHT_VOLUME_BODY")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.F8)
        assert tui.wait_for_text("RIGHT_VOLUME_BODY")
        _absent(tui, "LEFT_VOLUME_BODY")
        tui.send_keystroke(Keys.F7)
        _absent(tui, "RIGHT_VOLUME_BODY")
        if not file_origin:
            tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("right-item.txt")
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
    finally:
        tui.quit()
