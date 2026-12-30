"""J compares read-only text and restores its selected file on return."""
import hashlib
import pytest
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _open(binary, root, dimensions=(36, 120)):
    tui = YtreeNovaTUI(executable=binary, cwd=str(root), dimensions=dimensions)
    tui.send_keystroke(Keys.ENTER)
    tui.send_keystroke("J")
    assert tui.wait_for_text("COMPARE TARGET:")
    tui.send_keystroke(Keys.CTRL_U + str(root / "z_target.txt") + Keys.ENTER)
    return tui


@pytest.mark.parametrize("left,right", [
    ("same\n", "same\n"), ("", ""), ("", "added\n"),
    ("removed\n", ""), ("old\n", "new\n"), ("old", "new"),
    ("café 界\n", "thé 界\n"),
    ("X" * 10000 + "\n", "Y" * 10000 + "\n"),
])
def test_j_integrated_text_read_only(ytnova_binary, tmp_path, left, right):
    source = tmp_path / "a_source.txt"
    target = tmp_path / "z_target.txt"
    source.write_text(left)
    target.write_text(right)
    before = [hashlib.sha256(p.read_bytes()).digest() for p in (source, target)]
    tui = _open(ytnova_binary, tmp_path)
    try:
        assert tui.wait_for_text("COMPARISON"), "\n".join(tui.get_screen_dump())
        assert tui.wait_for_text("a_source.txt")
        assert tui.wait_for_text("z_target.txt")
        assert tui.wait_for_text("identical" if left == right else "difference")
        if "café" in left:
            assert tui.wait_for_text("café 界")
            assert tui.wait_for_text("thé 界")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("J compare")
        # Reopening uses the original source identity, even after a modal view.
        tui.send_keystroke("J")
        assert tui.wait_for_text(str(source))
        tui.send_keystroke(Keys.ESC)
        assert [hashlib.sha256(p.read_bytes()).digest() for p in (source, target)] == before
    finally:
        tui.quit()


def test_j_difference_navigation_orientation_help_and_resize(ytnova_binary, tmp_path):
    common = "".join(f"equal_{i}\n" for i in range(80))
    (tmp_path / "a_source.txt").write_text("OLD_FIRST\n" + common + "OLD_LAST\n")
    (tmp_path / "z_target.txt").write_text("NEW_FIRST\n" + common + "NEW_LAST\n")
    tui = _open(ytnova_binary, tmp_path)
    try:
        assert tui.wait_for_text("OLD_FIRST")
        tui.send_keystroke("n")
        assert tui.wait_for_text("OLD_LAST")
        tui.send_keystroke("o")
        assert tui.wait_for_text("OLD_LAST")
        tui.send_keystroke(Keys.F1)
        assert tui.wait_for_text("COMPARISON HELP")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("OLD_LAST")
        tui.child.setwinsize(30, 70)
        tui.screen.resize(30, 70)
        assert tui.wait_for_text("OLD_LAST")
        tui.send_keystroke("p")
        assert tui.wait_for_text("OLD_FIRST")
        tui.send_keystroke("q")
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize("payload,outcome", [
    (b"binary\x00payload", "Non-text file"),
    (b"x" * (1024 * 1024 + 1), "Comparison input limit"),
])
def test_j_rejects_unsafe_input(ytnova_binary, tmp_path, payload, outcome):
    (tmp_path / "a_source.txt").write_text("safe\n")
    (tmp_path / "z_target.txt").write_bytes(payload)
    tui = _open(ytnova_binary, tmp_path)
    try:
        assert tui.wait_for_condition(lambda snapshot: all(word in " ".join(snapshot) for word in outcome.split())), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize("script,outcome", [
    ("exit 127", "provider unavailable"),
    ("exit 2", "provider failed"),
    ("kill -TERM $$", "provider terminated by signal"),
    ("printf 'unsupported metadata\\n'; exit 1", "Unsupported comparison"),
])
def test_j_provider_errors_restore_ui(ytnova_binary, tmp_path, script, outcome):
    (tmp_path / "a_source.txt").write_text("source\n")
    (tmp_path / "z_target.txt").write_text("target\n")
    commands = tmp_path / ".commands"
    commands.mkdir()
    provider = commands / "diff"
    provider.write_text("#!/bin/sh\n" + script + "\n")
    provider.chmod(0o755)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"PATH": str(commands)})
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "z_target.txt") + Keys.ENTER)
        assert tui.wait_for_condition(lambda snapshot: all(word in " ".join(snapshot) for word in outcome.split())), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize("kind,outcome", [
    ("unreadable", "file is unreadable"),
    ("fifo", "requires regular files"),
    ("lines", "Comparison line limit"),
])
def test_j_input_errors(ytnova_binary, tmp_path, kind, outcome):
    import os
    (tmp_path / "a_source.txt").write_text("safe\n")
    target = tmp_path / "z_target.txt"
    if kind == "fifo":
        os.mkfifo(target)
    elif kind == "unreadable":
        target.write_text("private\n")
        target.chmod(0)
    else:
        target.write_text("\n" * 32769)
    tui = _open(ytnova_binary, tmp_path)
    try:
        assert tui.wait_for_condition(lambda snapshot: all(word in " ".join(snapshot) for word in outcome.split())), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()
        if kind == "unreadable":
            target.chmod(0o600)


def test_j_narrow_requires_explicit_orientation(ytnova_binary, tmp_path):
    (tmp_path / "a_source.txt").write_text("left_payload\n")
    (tmp_path / "z_target.txt").write_text("right_payload\n")
    tui = _open(ytnova_binary, tmp_path, dimensions=(30, 48))
    try:
        assert tui.wait_for_text("Terminal too small")
        tui.send_keystroke("o")
        assert tui.wait_for_text("F1 help")
        assert tui.wait_for_text("q quit")
        assert tui.wait_for_text("n/p diff")
        assert tui.wait_for_text("o layout")
        assert tui.wait_for_text("left_payload")
        assert tui.wait_for_text("right_payload")
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


@pytest.mark.parametrize("payload,outcome", [
    (b"archive payload\n", "COMPARISON"),
    (b"archive\x00payload", "Non-text file"),
    (b"a" * (1024 * 1024 + 1), "Comparison input limit"),
])
def test_j_integrated_logged_archive_and_cleanup(ytnova_binary, tmp_path, payload, outcome):
    import zipfile
    archive = tmp_path / "a_bundle.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr("child/member.txt", payload)
    source = tmp_path / "b_source.txt"
    source.write_text("disk payload\n")
    before = archive.read_bytes(), source.read_bytes()
    temps = tmp_path / ".temps"
    temps.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"TMPDIR": str(temps)})
    try:
        tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke(Keys.LOG)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("ARCHIVE")
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke(Keys.DOWN)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(archive) + "/child/member.txt" + Keys.ENTER)
        assert tui.wait_for_text(outcome), "\n".join(tui.get_screen_dump())
        if outcome == "COMPARISON":
            assert tui.wait_for_text("member.txt")
            assert tui.wait_for_text("archive payload")
            tui.send_keystroke("q")
        else:
            tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert not list(temps.glob("ytnova_diff_*"))
        assert not list(temps.glob("ytnova_compare_*"))
        assert (archive.read_bytes(), source.read_bytes()) == before
    finally:
        tui.quit()


@pytest.mark.parametrize("mode", ["output", "timeout", "cancel"])
def test_j_provider_limits_and_cancellation(ytnova_binary, tmp_path, mode):
    import shlex
    from helpers_files import wait_for_file
    (tmp_path / "a_source.txt").write_text("source\n")
    (tmp_path / "z_target.txt").write_text("target\n")
    commands = tmp_path / ".commands"
    commands.mkdir()
    marker = commands / "started"
    provider = commands / "diff"
    body = "exec /usr/bin/head -c 6000000 /dev/zero" if mode == "output" else "exec /bin/sleep 30"
    provider.write_text("#!/bin/sh\n: > " + shlex.quote(str(marker)) + "\n" + body + "\n")
    provider.chmod(0o755)
    temps = tmp_path / ".temps"
    temps.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"PATH": str(commands), "TMPDIR": str(temps)})
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "z_target.txt") + Keys.ENTER)
        assert wait_for_file(tui, marker)
        if mode == "cancel":
            tui.send_keystroke(Keys.ESC)
        outcome = {"cancel": "Comparison cancelled", "timeout": "provider time limit",
                   "output": "Comparison output limit"}[mode]
        assert tui.wait_for_text(outcome, timeout=12), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert not list(temps.glob("ytnova_diff_*"))
    finally:
        tui.quit()


def test_j_provider_retries_interrupted_wait(ytnova_binary, tmp_path):
    import subprocess
    shim = tmp_path / ".waitpid.c"
    library = tmp_path / ".waitpid.so"
    shim.write_text('''#define _GNU_SOURCE
#include <sys/types.h>
#include <sys/wait.h>
#include <dlfcn.h>
#include <errno.h>
pid_t waitpid(pid_t pid, int *status, int options) {
  static int interrupted;
  pid_t (*next_wait)(pid_t, int *, int) = dlsym(RTLD_NEXT, "waitpid");
  if ((options & WNOHANG) && !interrupted) {
    interrupted = 1;
    errno = EINTR;
    return -1;
  }
  return next_wait(pid, status, options);
}
''')
    subprocess.run(["cc", "-shared", "-fPIC", str(shim), "-ldl", "-o", str(library)], check=True)
    (tmp_path / "a_source.txt").write_text("old\n")
    (tmp_path / "z_target.txt").write_text("new\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"LD_PRELOAD": str(library)})
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "z_target.txt") + Keys.ENTER)
        assert tui.wait_for_text("COMPARISON"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke("q")
        assert tui.wait_for_text("J compare")
    finally:
        tui.quit()


def test_j_uses_viewer_vi_navigation(ytnova_binary, tmp_path):
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nVI_KEYS=1\n")
    content = "".join(f"row_{i}\n" for i in range(100))
    (tmp_path / "a_source.txt").write_text(content + "old\n")
    (tmp_path / "z_target.txt").write_text(content + "new\n")
    tui = _open(ytnova_binary, tmp_path)
    try:
        assert tui.wait_for_text("row_0")
        tui.send_keystroke("j")
        assert tui.wait_for_text("row 2/"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke("k")
        assert tui.wait_for_text("row 1/")
        tui.send_keystroke("\x04")
        assert tui.wait_for_condition(lambda snapshot: "row_0 " not in "\n".join(snapshot))
        tui.send_keystroke("q")
        assert tui.wait_for_text("J compare")
    finally:
        tui.quit()


def test_j_restores_shared_screen_theme_when_quitting_help(ytnova_binary, tmp_path):
    import os
    import shlex
    import subprocess
    shim = tmp_path / ".screen_state.c"
    library = tmp_path / ".screen_state.so"
    state = tmp_path / ".screen_state"
    shim.write_text('''#define _GNU_SOURCE
#include <curses.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
int doupdate(void) {
  int (*next_update)(void) = dlsym(RTLD_NEXT, "doupdate");
  int result = next_update();
  const char *path = getenv("YTNOVA_SCREEN_STATE");
  if (path && stdscr) {
    char temp[4096];
    int length = snprintf(temp, sizeof(temp), "%s.tmp", path);
    if (length < 0 || (size_t)length >= sizeof(temp))
      return result;
    FILE *file = fopen(temp, "w");
    if (file) {
      fprintf(file, "%lu %lu", (unsigned long)getbkgd(stdscr),
              (unsigned long)getattrs(stdscr));
      if (fclose(file) == 0)
        rename(temp, path);
    }
  }
  return result;
}
''')
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), "-shared", "-fPIC",
                    str(shim), "-lncursesw", "-ltinfo", "-ldl", "-o", str(library)], check=True)
    (tmp_path / "a_source.txt").write_text("source\n")
    (tmp_path / "z_target.txt").write_text("target\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"LD_PRELOAD": str(library), "YTNOVA_SCREEN_STATE": str(state)})
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        original = state.read_text()
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "z_target.txt") + Keys.ENTER)
        assert tui.wait_for_text("COMPARISON")
        tui.send_keystroke(Keys.F1)
        assert tui.wait_for_text("COMPARISON HELP")
        assert state.read_text() != original
        tui.send_keystroke("q")
        assert tui.wait_for_text("J compare")
        assert state.read_text() == original
    finally:
        tui.quit()


def test_j_german_catalog_and_context_help(ytnova_binary, tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    repository = Path(__file__).resolve().parents[1]
    locale = tmp_path / ".data" / "locale" / "de" / "LC_MESSAGES"
    locale.mkdir(parents=True)
    subprocess.run([sys.executable, str(repository / "scripts" / "compile_mo.py"),
                    str(repository / "po" / "de.po"), str(locale / "ytnova.mo")], check=True)
    (tmp_path / "a_source.txt").write_text("source_payload\n")
    (tmp_path / "z_target.txt").write_text("target_payload\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"LC_ALL": "de_DE.UTF-8", "XDG_DATA_HOME": str(tmp_path / ".data")})
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "z_target.txt") + Keys.ENTER)
        assert tui.wait_for_text("VERGLEICH")
        assert tui.wait_for_text("source_payload")
        assert tui.wait_for_text("F1 Hilfe")
        tui.send_keystroke(Keys.F1)
        assert tui.wait_for_text("VERGLEICHSHILFE")
        tui.send_keystroke("q")
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


def test_j_provider_receives_absolute_snapshots_with_relative_tmpdir(ytnova_binary, tmp_path):
    (tmp_path / "a_source.txt").write_text("source\n")
    (tmp_path / "z_target.txt").write_text("target\n")
    commands = tmp_path / ".commands"
    commands.mkdir()
    provider = commands / "diff"
    provider.write_text('''#!/bin/sh
case "$3" in /*) ;; *) exit 2 ;; esac
case "$4" in /*) ;; *) exit 2 ;; esac
exec /usr/bin/diff "$@"
''')
    provider.chmod(0o755)
    (tmp_path / ".temps").mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                       env_extra={"PATH": str(commands), "TMPDIR": ".temps"})
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(tmp_path / "z_target.txt") + Keys.ENTER)
        assert tui.wait_for_text("COMPARISON"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke("q")
        assert tui.wait_for_text("J compare")
        assert not list((tmp_path / ".temps").glob("ytnova_diff_*"))
    finally:
        tui.quit()


def test_j_header_falls_back_for_incomplete_locale_placeholder(ytnova_binary, tmp_path):
    """A malformed catalog cannot replace the comparison header's format contract."""
    import json
    import subprocess
    import sys
    from pathlib import Path

    root = tmp_path / "files"
    root.mkdir()
    (root / "a_source.txt").write_text("old\n")
    (root / "z_target.txt").write_text("new\n")
    catalog = tmp_path / "data" / "locale" / "de" / "LC_MESSAGES"
    catalog.mkdir(parents=True)
    po = tmp_path / "header.po"
    message = "COMPARISON %s | differences: %zu | row %zu/%zu"
    po.write_text('msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
                  + "msgid " + json.dumps(message) + "\n"
                  + 'msgstr "localized comparison 100%"\n')
    subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1]
                                      / "scripts" / "compile_mo.py"),
                    str(po), str(catalog / "ytnova.mo")], check=True)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root), env_extra={
        "XDG_DATA_HOME": str(tmp_path / "data"),
        "LANG": "de_DE.UTF-8", "LC_ALL": "de_DE.UTF-8",
    })
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("file view")
        tui.send_keystroke("J")
        assert tui.wait_for_text("COMPARE TARGET:")
        tui.send_keystroke(Keys.CTRL_U + str(root / "z_target.txt") + Keys.ENTER)
        assert tui.wait_for_text("COMPARISON")
        assert tui.wait_for_text("differences: 1")
        assert tui.wait_for_text("row 1/1")
    finally:
        tui.quit()
