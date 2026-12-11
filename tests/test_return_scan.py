import subprocess
import sys
import time

import pytest

from tui_harness import YtreeNovaTUI


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux inotify and LD_PRELOAD")
def test_directory_return_scan(ytnova_binary, tmp_path):
    """Count sibling opens, independent of disk or terminal speed."""
    root = tmp_path / "disk"
    root.mkdir()
    for i in range(120):
        (root / f"branch{i:03}").mkdir()
    source = tmp_path / "calls.c"
    source.write_text(r"""
#define _GNU_SOURCE
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
DIR *opendir(const char *s) {
    DIR *(*real_open)(const char *) = dlsym(RTLD_NEXT, "opendir");
    const char *log = getenv("CALL_LOG");
    FILE *out = log ? fopen(log, "a") : NULL;
    if (out) {
        fprintf(out, "%s\n", s);
        fclose(out);
    }
    return real_open(s);
}
""")
    lib = tmp_path / "trace.so"
    subprocess.run(["cc", "-shared", "-fPIC", str(source), "-o", str(lib), "-ldl"], check=True)
    log = tmp_path / "trace"
    ui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(root),
        env_extra={"LD_PRELOAD": str(lib), "CALL_LOG": str(log)},
    )
    try:
        assert ui.wait_for_text("branch000")
        assert log.read_text().count("branch") >= 120
        for command in (None, "df -f", "df -h", "df -h > changed.txt", "touch other.txt"):
            ui.send_keystroke("x" if command else "m", wait=0.01)
            assert ui.wait_for_text("COMMAND (" if command else "MAKE DIRECTORY:")
            log.write_text("")
            if command:
                ui.send_keystroke("\x15" + command + "\r", wait=0.01)
                assert ui.wait_for_text("Hit return")
            start = time.monotonic()
            ui.send_keystroke("\r" if command else "00\r", wait=0.01)
            assert ui.wait_for_text("Makedir")
            ui.send_keystroke("f", wait=0.01)
            assert ui.wait_for_text("FILTER:")
            elapsed = time.monotonic() - start
            ui.send_keystroke("\x1b", wait=0.01)
            assert ui.wait_for_text("Makedir")
            opened = log.read_text().count("branch")
            print(command or "mkdir", opened, elapsed)
            if command in (None, "df -f", "df -h"):
                assert opened == 0
            else:
                assert opened >= 120
                assert ui.wait_for_text(command.split()[-1])
            if not command:
                assert (root / "00").is_dir()
                assert ui.wait_for_condition(
                    lambda lines: any("00" in line and "branch" not in line
                                      and "Path:" not in line and ":" not in line
                                      for line in lines)
                )
        (root / "external.txt").touch()
        assert ui.wait_for_text("external.txt")
    finally:
        ui.quit()
