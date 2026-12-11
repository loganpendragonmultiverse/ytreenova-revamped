"""Observe flush boundaries, never incidental PTY read chunk boundaries."""
import io
import os
import shlex
import subprocess
import uuid

import pyte
import pytest
import tui_harness
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


TOKEN = "frame-parser-test"
MARKER = "\x1b]777;ytnova-frame=" + TOKEN + "\x07"
CLEAR = "\x1b[2J\x1b[H"


def _capture(limit=8):
    screen = pyte.Screen(80, 24)
    return tui_harness.CommittedFrameCapture(
        pyte.Stream(screen), screen, TOKEN, limit
    )


def _text(frame):
    return "\n".join(frame)


def test_multiple_commits_in_one_chunk_keep_distinct_immutable_frames():
    capture = _capture()
    capture.feed(CLEAR + "SOURCE_IDENTITY" + MARKER + CLEAR + "PEER_IDENTITY" + MARKER)
    first, second = capture.frames
    assert isinstance(first, tuple)
    assert "SOURCE_IDENTITY" in _text(first)
    assert "PEER_IDENTITY" not in _text(first)
    assert "PEER_IDENTITY" in _text(second)
    assert "SOURCE_IDENTITY" not in _text(second)
    capture.feed(CLEAR + "UNCOMMITTED")
    assert len(capture.frames) == 2
    assert "UNCOMMITTED" not in _text(first)


@pytest.mark.parametrize("split", range(1, len(MARKER)))
def test_fragmented_marker_does_not_capture_partial_state(split):
    capture = _capture()
    capture.feed(CLEAR + "VISIBLE_IDENTITY" + MARKER[:split])
    assert capture.frames == ()
    assert len(capture.pending_marker_prefix) < len(MARKER)
    capture.feed(MARKER[split:])
    assert len(capture.frames) == 1
    assert "VISIBLE_IDENTITY" in _text(capture.frames[0])


def test_fragmented_terminal_escape_and_false_marker_prefix():
    capture = _capture()
    capture.feed("\x1b[")
    assert capture.frames == ()
    capture.feed("2J\x1b[HBEFORE" + MARKER[:12])
    assert capture.frames == ()
    capture.feed("unrelated\x07AFTER" + MARKER)
    assert len(capture.frames) == 1
    assert "BEFOREAFTER" in _text(capture.frames[0])


def test_pending_marker_storage_is_bounded_independent_of_output_volume():
    capture = _capture()
    capture.feed("x" * 100000 + MARKER[:9])
    assert capture.pending_marker_prefix == MARKER[:9]
    capture.feed(MARKER[9:])
    assert len(capture.frames) == 1
    assert capture.pending_marker_prefix == ""


def test_overflow_fails_explicitly_instead_of_dropping_frames():
    capture = _capture(limit=2)
    with pytest.raises(tui_harness.FrameCaptureOverflow, match="2"):
        capture.feed("one" + MARKER + "two" + MARKER + "three" + MARKER)
    assert capture.overflowed
    assert len(capture.frames) == 2
    with pytest.raises(tui_harness.FrameCaptureOverflow):
        capture.feed("later" + MARKER)


@pytest.fixture(scope="session")
def frame_tracer(tmp_path_factory):
    library = tmp_path_factory.mktemp("frame-trace") / "terminal_frame_trace.so"
    subprocess.run(
        [*shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-Wall", "-Wextra", "-Werror",
         "-shared", "-fPIC", "tests/terminal_frame_trace.c", "-ldl", "-o", str(library)],
        check=True, capture_output=True, text=True,
    )
    return library


def test_real_flushes_capture_both_refresh_and_doupdate(frame_tracer, tmp_path):
    source = tmp_path / "frame_driver.c"
    binary = tmp_path / "frame_driver"
    source.write_text('''#include <curses.h>
int main(void) {
  initscr();
  addstr("Path: FIRST_FLUSH_IDENTITY");
  if (wrefresh(stdscr) == ERR) return 1;
  erase();
  addstr("Path: SECOND_FLUSH_IDENTITY");
  if (wnoutrefresh(stdscr) == ERR || doupdate() == ERR) return 2;
  endwin();
  return 0;
}
''')
    subprocess.run(
        [*shlex.split(os.environ.get("CC", "cc")), str(source), "-lncursesw", "-ltinfo", "-o", str(binary)],
        check=True,
    )
    tui = YtreeNovaTUI(executable=str(binary), cwd=str(tmp_path),
        env_extra={"LD_PRELOAD": str(frame_tracer)}, frame_token=uuid.uuid4().hex)
    try:
        assert tui.wait_for_exit()
        assert len(tui.committed_frames) == 2
        assert "FIRST_FLUSH_IDENTITY" in _text(tui.committed_frames[0])
        assert "SECOND_FLUSH_IDENTITY" in _text(tui.committed_frames[1])
        assert "FIRST_FLUSH_IDENTITY" not in _text(tui.committed_frames[1])
    finally:
        tui.quit()


def test_frame_capture_preserves_real_keyboard_negotiation(ytnova_binary, frame_tracer, tmp_path):
    identity = "FRAME_RUNTIME_FILE_IDENTITY"
    (tmp_path / identity).write_text("payload\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
        env_extra={"LD_PRELOAD": str(frame_tracer)}, frame_token=uuid.uuid4().hex)
    try:
        assert tui.wait_for_text(identity)
        assert tui.keyboard_probe_count >= 1
        assert any(identity in _text(frame) for frame in tui.committed_frames)
        tui.clear_committed_frames()
        assert tui.committed_frames == ()
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert any(identity in _text(frame) for frame in tui.committed_frames)
    finally:
        tui.quit()


def test_disabled_capture_emits_no_marker_and_keeps_normal_input(ytnova_binary, frame_tracer, tmp_path):
    identity = "DEFAULT_RUNTIME_FILE_IDENTITY"
    (tmp_path / identity).write_text("payload\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
        env_extra={"LD_PRELOAD": str(frame_tracer)})
    output = io.StringIO()
    try:
        assert tui.wait_for_text(identity)
        tui.child.logfile_read = output
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert tui.keyboard_probe_count >= 1
        assert tui.committed_frames == ()
        assert "\x1b]777;ytnova-frame=" not in output.getvalue()
    finally:
        tui.quit()


def test_split_mkdir_keeps_source_identity_in_every_observed_flush(
    ytnova_binary, frame_tracer, tmp_path
):
    source = tmp_path / "source-branch"
    source.mkdir()
    identity = "INACTIVE_SOURCE_FILE_IDENTITY.txt"
    (source / identity).write_text("source payload\n")
    unrelated = tmp_path / "unrelated-branch"
    unrelated.mkdir()
    (unrelated / "UNRELATED_FILE_IDENTITY.txt").write_text("other payload\n")
    created = tmp_path / "new-branch"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
        env_extra={"LD_PRELOAD": str(frame_tracer)}, frame_token=uuid.uuid4().hex)
    try:
        tui.send_keystroke("/source-branch")
        assert tui.wait_for_text(identity)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("dir view"), _text(tui.get_screen_dump())
        tui.send_keystroke(Keys.HOME)
        tui.send_keystroke("M")
        assert tui.wait_for_text("MAKE DIRECTORY:"), _text(tui.get_screen_dump())
        tui.clear_committed_frames()
        tui.send_keystroke(created.name + Keys.ENTER)
        assert tui.wait_for_condition(
            lambda snapshot: created.is_dir() and created.name in _text(snapshot)
            and "MAKE DIRECTORY:" not in _text(snapshot),
            description="completed split mkdir projection",
        )
        observed = tui.committed_frames
        assert observed
        missing = next((frame for frame in observed if identity not in _text(frame)), None)
        assert missing is None, _text(missing)
        tui.send_keystroke(Keys.TAB)
        assert tui.wait_for_text("dir view")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: " + identity), _text(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize("token", ["", "x" * 65, "bad;token", "bad\n", "é"])
def test_invalid_capture_token_is_rejected_before_launch(monkeypatch, token):
    def unexpected_launch(*_args, **_kwargs):
        pytest.fail("invalid frame token launched a child")

    monkeypatch.setattr(tui_harness.pexpect, "spawn", unexpected_launch)
    with pytest.raises(ValueError, match="token"):
        YtreeNovaTUI(frame_token=token)


@pytest.mark.parametrize("limit", [0, -1, "2"])
def test_invalid_capture_limit_is_rejected(limit):
    with pytest.raises(ValueError, match="limit"):
        _capture(limit)


@pytest.mark.parametrize("failed", [False, True])
def test_nested_flush_marks_once_and_failed_flush_never_commits(frame_tracer, tmp_path, failed):
    wrapper = tmp_path / "nested_flush.c"
    library = tmp_path / "nested_flush.so"
    driver = tmp_path / "nested_driver.c"
    binary = tmp_path / "nested_driver"
    wrapper.write_text('''#include <curses.h>
#include <stdlib.h>
int doupdate(void) {
  return getenv("YTNOVA_TEST_FAIL_FLUSH") ? ERR : OK;
}
int wrefresh(WINDOW *window) {
  (void)window;
  return doupdate();
}
''')
    driver.write_text('''#include <curses.h>
#include <stdio.h>
int main(void) {
  fputs("Path: NESTED_FLUSH_IDENTITY", stdout);
  fflush(stdout);
  (void)wrefresh(NULL);
  return 0;
}
''')
    compiler = shlex.split(os.environ.get("CC", "cc"))
    subprocess.run([*compiler, "-shared", "-fPIC", str(wrapper), "-o", str(library)], check=True)
    subprocess.run([*compiler, str(driver), "-lncursesw", "-ltinfo", "-o", str(binary)], check=True)
    environment = {"LD_PRELOAD": str(frame_tracer) + os.pathsep + str(library)}
    if failed:
        environment["YTNOVA_TEST_FAIL_FLUSH"] = "1"
    tui = YtreeNovaTUI(executable=str(binary), cwd=str(tmp_path),
        env_extra=environment, frame_token=uuid.uuid4().hex)
    try:
        assert tui.wait_for_exit()
        assert len(tui.committed_frames) == (0 if failed else 1)
        if not failed:
            assert "NESTED_FLUSH_IDENTITY" in _text(tui.committed_frames[0])
    finally:
        tui.quit()


def test_startup_capture_overflow_closes_the_owned_child(monkeypatch, tmp_path):
    class FakeChild:
        closed = False

        def read_nonblocking(self, **_kwargs):
            return CLEAR + "Path: FIRST" + MARKER + CLEAR + "Path: SECOND" + MARKER

        def close(self, force=False):
            self.closed = force

    child = FakeChild()
    monkeypatch.setattr(tui_harness.pexpect, "spawn", lambda *_args, **_kwargs: child)
    with pytest.raises(tui_harness.FrameCaptureOverflow):
        YtreeNovaTUI(cwd=str(tmp_path), frame_token=TOKEN, frame_limit=1)
    assert child.closed
