"""FileInfo summary metadata is prepared once, outside redraw operations."""
import os
import sys

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _summary_tui(tmp_path, binary, auto_refresh=0):
    root = tmp_path / "files"
    root.mkdir()
    for name in ("alpha.txt", "beta.txt"):
        (root / name).write_text(name)
    helpers = tmp_path / "helpers"
    helpers.mkdir()
    log = tmp_path / "calls"
    helper = helpers / "file"
    helper.write_text(
        f"#!{sys.executable}\n"
        "import sys\nfrom pathlib import Path\n"
        f"with open({str(log)!r}, 'a') as stream: stream.write(sys.argv[-1] + '\\n')\n"
        "print('TYPE_' + Path(sys.argv[-1]).name)\n"
    )
    helper.chmod(0o755)
    config = root / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "ytnova.conf").write_text(f"[GLOBAL]\nAUTO_REFRESH={auto_refresh}\n")
    (config / "applications.conf").write_text("summary key barrier |  | true\n")
    tui = YtreeNovaTUI(binary, cwd=str(root), env_extra={"PATH": f"{helpers}:{os.environ.get('PATH', '')}", "YTNOVA_DEBUG_LOG_PATH": str(tmp_path / "summary-debug.log")})
    return tui, root, log


def test_summary_repaints_reuse_metadata(tmp_path, ytnova_binary):
    tui, _, log = _summary_tui(tmp_path, ytnova_binary)
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_text("TYPE_alpha")
        assert tui.wait_for_text("TYPE_beta")
        original = log.read_text().splitlines()
        assert len(original) == 2, "one provider query per file identity, not per paint"
        tui.child.setwinsize(38, 140)
        tui.screen.resize(38, 140)
        assert tui.wait_for_text("TYPE_beta")
        tui.child.send(Keys.DOWN)
        assert tui.wait_for_text("TYPE_alpha")
        assert log.read_text().splitlines() == original, "resize/cursor paint spawned a provider"
    finally:
        tui.quit()


def test_summary_queued_actions_run_before_metadata(tmp_path, ytnova_binary):
    tui, _, log = _summary_tui(tmp_path, ytnova_binary)
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("88" + Keys.F9)
        assert tui.wait_for_text("summary key barrier")
        assert not log.exists(), "queued toggle-off and F9 were delayed by metadata"
        tui.child.send(Keys.ESC)
    finally:
        tui.quit()


def test_summary_cancel_preserves_navigation_and_refresh_retries(tmp_path, ytnova_binary):
    from helpers_stats import current_file_from_stats
    tui, _, log = _summary_tui(tmp_path, ytnova_binary)
    helper = tmp_path / "helpers" / "file"
    normal = helper.read_text()
    helper.write_text(normal.replace("print('TYPE_'", "import signal\nsignal.pause()\nprint('TYPE_'"))
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        if current_file_from_stats(tui.peek_screen_dump()) != "alpha.txt":
            tui.child.send(Keys.F6)
        assert tui.wait_for_condition(lambda frame: current_file_from_stats(frame) == "alpha.txt")
        tui.child.send("8")
        assert tui.wait_for_condition(lambda frame: log.exists() and bool(log.read_text()))
        tui.child.send(Keys.DOWN)
        assert tui.wait_for_condition(lambda frame: current_file_from_stats(frame) == "beta.txt", timeout=1)
        assert len(log.read_text().splitlines()) == 1
        helper.write_text(normal)
        tui.child.send(Keys.F5)
        assert tui.wait_for_text("TYPE_alpha")
        assert tui.wait_for_text("TYPE_beta")
        assert current_file_from_stats(tui.get_screen_dump()) == "beta.txt"
    finally:
        tui.quit()


def test_summary_panes_keep_independent_caches_through_swap_and_close(tmp_path, ytnova_binary):
    tui, _, log = _summary_tui(tmp_path, ytnova_binary)
    helper = tmp_path / "helpers" / "file"
    stage = tmp_path / "stage"
    stage.write_text("single")
    helper.write_text(helper.read_text().replace(
        "print('TYPE_' + Path(sys.argv[-1]).name)",
        f"print('TYPE_' + Path(sys.argv[-1]).name + '_' + Path({str(stage)!r}).read_text())",
    ))
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_text("TYPE_beta.txt_single")
        stage.write_text("split")
        tui.child.send(Keys.F8)
        assert tui.wait_for_text("TYPE_beta.txt_split")
        stage.write_text("peer")
        tui.child.send(Keys.TAB + "8")
        assert tui.wait_for_text("TYPE_beta.txt_peer")
        # Opening the peer rebinds the shared generation: single, refreshed
        # original, then peer are three distinct two-row preparation cohorts.
        assert len(log.read_text().splitlines()) == 6
        before = log.read_text()
        tui.child.send(Keys.SHIFT_F8)
        assert tui.wait_for_condition(
            lambda frame: "TYPE_beta.txt_peer" in "\n".join(frame)
            and "TYPE_beta.txt_split" in "\n".join(frame)
            and "\n".join(frame).index("TYPE_beta.txt_peer")
            < "\n".join(frame).index("TYPE_beta.txt_split")
        )
        assert log.read_text() == before
        tui.child.send(Keys.F8)
        assert tui.wait_for_condition(
            lambda frame: "TYPE_beta.txt_peer" in "\n".join(frame)
            and "TYPE_beta.txt_split" not in "\n".join(frame)
        )
        assert log.read_text() == before
    finally:
        tui.quit()


def test_summary_provider_budget_is_shared_and_input_remains_responsive(tmp_path, ytnova_binary):
    tui, root, log = _summary_tui(tmp_path, ytnova_binary)
    for index in range(4):
        (root / f"extra{index}.txt").write_text("extra")
    helper = tmp_path / "helpers" / "file"
    helper.write_text(helper.read_text().replace("print('TYPE_'", "import signal\nsignal.pause()\nprint('TYPE_'"))
    try:
        # Explicit refresh admits the extra fixture files before metadata mode.
        tui.child.send(Keys.F5 + Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_condition(lambda frame: log.exists() and len(log.read_text().splitlines()) == 6,
                                      timeout=2.5)
        tui.child.send(Keys.F9)
        assert tui.wait_for_text("summary key barrier", timeout=0.75)
        assert len(log.read_text().splitlines()) == 6
        tui.child.send(Keys.ESC)
    finally:
        tui.quit()


def test_summary_rejects_a_stat_change_during_provider_execution(tmp_path, ytnova_binary):
    tui, _, _ = _summary_tui(tmp_path, ytnova_binary)
    helper = tmp_path / "helpers" / "file"
    marker = tmp_path / "changed-once"
    normal = helper.read_text()
    helper.write_text(normal.replace("print('TYPE_'", (
        f"marker = Path({str(marker)!r})\n"
        "if not marker.exists() and Path(sys.argv[-1]).name == 'alpha.txt':\n"
        "    Path(sys.argv[-1]).write_text('changed identity fingerprint')\n"
        "    marker.write_text('done')\n"
        "print('TYPE_'"
    )))
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_text("TYPE_beta")
        assert not any("TYPE_alpha" in text for text in tui.get_screen_dump())
        tui.child.send(Keys.F5)
        assert tui.wait_for_text("TYPE_alpha")
    finally:
        tui.quit()


def test_summary_uses_each_entrys_actual_volume_kind(tmp_path):
    import shlex
    import subprocess
    source = tmp_path / "source-volume.c"
    source.write_text(r'''
#include "ytnova_fileinfo_summary.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>
void GetFileNamePath(FileEntry *file, char *path) { (void)file; memcpy(path, "x", 2); }
int main(void) {
  FILE *in = tmpfile(), *out = tmpfile();
  SCREEN *screen = newterm("xterm", out, in);
  assert(screen);
  WINDOW *window = newwin(8, 80, 0, 0);
  assert(window);
  ViewContext ctx = {0}; YtreeNovaPanel panel = {0};
  struct Volume volumes[2] = {{0}}; DirEntry roots[2] = {{0}};
  FileEntry *file = calloc(1, sizeof(*file) + 2);
  FileEntryList list = {file};
  volumes[0].vol_stats.tree = &roots[0]; volumes[0].vol_stats.log_mode = DISK_MODE;
  volumes[1].vol_stats.tree = &roots[1]; volumes[1].vol_stats.log_mode = ARCHIVE_MODE;
  volumes[0].hh.next = &volumes[1];
  ctx.volumes_head = volumes; ctx.left = ctx.active = &panel;
  panel.vol = &volumes[0]; panel.fileinfo_overlay_mode = FILEINFO_OVERLAY_SUMMARY;
  panel.pan_file_window = window; panel.file_entry_list = &list;
  panel.file_count = 1; panel.max_column = 1;
  file->dir_entry = &roots[1];
  assert(!FileInfoSummaryPending(&ctx)); /* Archive member on disk-active Global list. */
  panel.vol = &volumes[1]; file->dir_entry = &roots[0];
  assert(FileInfoSummaryPending(&ctx)); /* Disk entry on archive-active Global list. */
  delwin(window); endwin(); delscreen(screen); fclose(in); fclose(out); free(file);
  return 0;
}
''')
    output = tmp_path / "source-volume"
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
                    "-Wall", "-Wextra", "-Werror", "-ffunction-sections", "-fdata-sections",
                    "-Iinclude", str(source), "src/ui/fileinfo_summary.c", "-Wl,--gc-sections",
                    "-lncursesw", "-o", str(output)], check=True)
    subprocess.run([str(output)], check=True, timeout=3)


def test_summary_prepares_new_viewport_on_idle_without_moving_selection(tmp_path, ytnova_binary):
    from helpers_stats import current_file_from_stats, detect_stats_split_x
    tui, root, _ = _summary_tui(tmp_path, ytnova_binary)
    for index in range(40):
        (root / f"item{index:02}.txt").write_text("viewport fixture")
    try:
        tui.child.send(Keys.F5 + Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_text("TYPE_alpha")
        tui.child.send(Keys.END)
        assert tui.wait_for_text("TYPE_item39")
        assert tui.wait_for_condition(lambda frame: current_file_from_stats(frame, detect_stats_split_x(frame)) == "item39.txt")
        tui.child.send(Keys.HOME)
        assert tui.wait_for_text("TYPE_alpha")
        assert tui.wait_for_condition(lambda frame: current_file_from_stats(frame, detect_stats_split_x(frame)) == "alpha.txt")
    finally:
        tui.quit()


def test_summary_watcher_refresh_preempts_captured_metadata(tmp_path, ytnova_binary):
    tui, root, log = _summary_tui(tmp_path, ytnova_binary, auto_refresh=1)
    helper = tmp_path / "helpers" / "file"
    normal = helper.read_text()
    helper.write_text(normal.replace("print('TYPE_'", "import signal\nsignal.pause()\nprint('TYPE_'"))
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_condition(lambda frame: log.exists() and bool(log.read_text()))
        helper.write_text(normal)
        (root / "gamma.txt").write_text("watcher refresh identity")
        assert tui.wait_for_text("TYPE_gamma", timeout=1.5)
    finally:
        tui.quit()


@pytest.mark.parametrize("provider_body", [
    "raise SystemExit(0)",
    "raise SystemExit(7)",
    "print('X' * 300)",
    "sys.stdout.write('X' * 100000)",
])
def test_summary_failed_or_oversized_output_keeps_basic_fallback(tmp_path, ytnova_binary, provider_body):
    tui, _, log = _summary_tui(tmp_path, ytnova_binary)
    helper = tmp_path / "helpers" / "file"
    helper.write_text(helper.read_text().replace("print('TYPE_' + Path(sys.argv[-1]).name)", provider_body))
    try:
        tui.child.send(Keys.ENTER)
        assert tui.wait_for_condition(lambda frame: any(line.lstrip().startswith("FILE ") for line in frame))
        tui.child.send("8")
        assert tui.wait_for_condition(lambda frame: log.exists() and len(log.read_text().splitlines()) == 2)
        tui.child.send(Keys.F9)
        assert tui.wait_for_text("summary key barrier")
        before = log.read_text()
        tui.child.send(Keys.ESC)
        assert tui.wait_for_condition(lambda frame: "summary key barrier" not in "\n".join(frame))
        tui.child.send(Keys.F9)
        assert tui.wait_for_text("summary key barrier")
        assert log.read_text() == before
        tui.child.send(Keys.ESC)
    finally:
        tui.quit()


def _summary_ownership_driver(tmp_path):
    import shlex
    import subprocess
    source = tmp_path / "ownership.c"
    source.write_text(r'''
#include "ytnova_fileinfo_summary.h"
#include "ytnova_appstate_layout.h"
#include <assert.h>
#include <errno.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
volatile sig_atomic_t ytnova_shutdown_flag;
int AppStateValidatedOwnerField(const char *name) { return name != NULL; }
int AppStateValidatedTransition(const char *name) { return name != NULL; }
int AppStateValidatedDispatchSurface(const char *name) { return name != NULL; }
int AppStateValidatedEvent(const char *name) { return name != NULL; }
int AppStateValidatedGenerationDomain(const char *name) { return name != NULL; }
int Watcher_GetFD(ViewContext *ctx) { (void)ctx; return -1; }
void GetFileNamePath(FileEntry *file, char *path) {
  (void)file; memcpy(path, "/nonexistent-summary-fixture", 29);
}
RuntimeCaptureResult RuntimeCaptureRun(const RuntimeCaptureRequest *request) {
  (void)request; assert(0); abort();
}
static int fail_allocation;
static int fail_clock;
void *__real_calloc(size_t, size_t);
void *__wrap_calloc(size_t count, size_t size) {
  return fail_allocation ? NULL : __real_calloc(count, size);
}
int __real_clock_gettime(clockid_t, struct timespec *);
int __wrap_clock_gettime(clockid_t clock, struct timespec *value) {
  if (fail_clock) { errno = EIO; return -1; }
  return __real_clock_gettime(clock, value);
}
int main(int argc, char **argv) {
  int input[2], saved = dup(STDIN_FILENO);
  assert(pipe(input) == 0 && dup2(input[0], STDIN_FILENO) >= 0);
  close(input[0]);
  FILE *in = tmpfile(), *out = tmpfile();
  SCREEN *screen = newterm("xterm", out, in); assert(screen);
  WINDOW *window = newwin(8, 80, 0, 0); assert(window);
  ViewContext ctx = {0}; YtreeNovaPanel panels[2] = {{0}}, before[2];
  struct Volume volume = {0}; DirEntry directory = {0};
  FileEntry *file = calloc(1, sizeof(*file) + 2); FileEntryList list = {file};
  volume.vol_stats.tree = &directory; volume.vol_stats.log_mode = DISK_MODE;
  volume.id = 7; volume.volume_generation = 9; file->dir_entry = &directory;
  ctx.volumes_head = &volume; ctx.left = ctx.active = &panels[0];
  ctx.right = &panels[1]; ctx.is_split_screen = TRUE;
  for (size_t index = 0; index < 2; ++index) {
    panels[index].vol = &volume; panels[index].panel_generation = 12;
    panels[index].fileinfo_overlay_mode = FILEINFO_OVERLAY_SUMMARY;
    panels[index].pan_file_window = window; panels[index].file_entry_list = &list;
    panels[index].file_count = 1; panels[index].max_column = 1;
    before[index] = panels[index];
  }
  assert(FileInfoSummaryPending(&ctx));
  (void)FileInfoSummaryPrepare(&ctx);
  assert(!FileInfoSummaryPending(&ctx));
  assert(panels[0].summary_cache && panels[1].summary_cache);
  assert(panels[0].summary_cache != panels[1].summary_cache);
  assert(volume.volume_generation == 9);
  for (size_t index = 0; index < 2; ++index) {
    before[index].summary_cache = panels[index].summary_cache;
    before[index].summary_cache_unavailable = panels[index].summary_cache_unavailable;
    assert(memcmp(&before[index], &panels[index], sizeof(panels[index])) == 0);
  }
  if (argc > 1) {
    ++volume.volume_generation;
    assert(FileInfoSummaryPending(&ctx));
    fail_allocation = strcmp(argv[1], "allocation") == 0;
    fail_clock = strcmp(argv[1], "clock") == 0;
    FileInfoSummaryResult failed = FileInfoSummaryPrepare(&ctx);
    assert(!FileInfoSummaryPending(&ctx));
    assert(failed.outcome == RUNTIME_CAPTURE_ERROR);
    assert(panels[0].summary_cache_unavailable && panels[1].summary_cache_unavailable);
    assert(!panels[0].summary_cache && !panels[1].summary_cache);
    fail_allocation = fail_clock = 0;
    FileInfoSummaryInvalidate(&panels[0]);
    assert(FileInfoSummaryPending(&ctx));
    (void)FileInfoSummaryPrepare(&ctx);
    assert(!FileInfoSummaryPending(&ctx));
    assert(panels[0].summary_cache && !panels[0].summary_cache_unavailable);
    assert(!panels[1].summary_cache && panels[1].summary_cache_unavailable);
    FileInfoSummaryInvalidate(&panels[1]);
    (void)FileInfoSummaryPrepare(&ctx);
    assert(panels[0].summary_cache && panels[1].summary_cache);
    ctx.is_split_screen = FALSE;
    fail_clock = 1;
    assert(FileInfoSummaryPending(&ctx));
    (void)FileInfoSummaryPrepare(&ctx);
    assert(!FileInfoSummaryPending(&ctx));
    assert(!panels[1].summary_cache && !panels[1].summary_cache_unavailable);
    fail_clock = 0;
    FileInfoSummaryInvalidate(&panels[0]);
    ctx.is_split_screen = TRUE;
    (void)FileInfoSummaryPrepare(&ctx);
    assert(!FileInfoSummaryPending(&ctx));
    assert(panels[0].summary_cache && panels[1].summary_cache);
  }
  struct FileInfoSummaryCache *first = panels[0].summary_cache;
  struct FileInfoSummaryCache *second = panels[1].summary_cache;
  assert(AppStateCommitSwapPanelPositions(&ctx));
  assert(ctx.active == &panels[0] && ctx.right->summary_cache == first);
  assert(ctx.left->summary_cache == second);
  FileInfoSummaryCleanup(&ctx);
  assert(!panels[0].summary_cache && !panels[1].summary_cache);
  delwin(window); endwin(); delscreen(screen); fclose(in); fclose(out); free(file);
  assert(dup2(saved, STDIN_FILENO) >= 0); close(saved); close(input[1]);
  return 0;
}
''')
    output = tmp_path / "ownership"
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
                    "-Wall", "-Wextra", "-Werror", "-ffunction-sections", "-fdata-sections",
                    "-Iinclude", str(source), "src/ui/fileinfo_summary.c", "src/ui/appstate_layout.c",
                    "-Wl,--gc-sections", "-Wl,--wrap=calloc", "-Wl,--wrap=clock_gettime",
                    "-lncursesw", "-o", str(output)], check=True)
    return output


def test_summary_owned_resources_are_separate_and_generation_neutral(tmp_path):
    import subprocess
    output = _summary_ownership_driver(tmp_path)
    subprocess.run([str(output)], check=True, timeout=3)


@pytest.mark.parametrize("failure", ["allocation", "clock"])
def test_summary_invalid_cohort_failure_latches_without_idle_retry(tmp_path, failure):
    import subprocess
    output = _summary_ownership_driver(tmp_path)
    subprocess.run([str(output), failure], check=True, timeout=3)
