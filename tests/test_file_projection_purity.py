"""Painting clamps its projection without publishing panel authority."""

import subprocess

import pytest
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys
from helpers_ui import _detect_split_column, _tree_panel_segment, _panel_path_header, drive_action_until, footer_lines_from_lines


def _file_focus(snapshot):
    return any(line.lstrip().startswith("FILE ") for line in footer_lines_from_lines(snapshot))


def test_file_window_paint_preserves_authority(tmp_path):
    probe = tmp_path / "probe.c"
    probe.write_text(r'''
#include "ytnova_ui.h"
#include <assert.h>
#include <string.h>
static int projected_start, projected_highlight;
static ViewFocus focus;
void BuildDirEntryList(ViewContext *ctx, struct Volume *vol, int *current) {
  (void)ctx; (void)vol; (void)current; assert(0);
}
DirEntry *ResolvePanelAnchorTarget(const YtreeNovaPanel *p, const struct Volume *v,
                                    const char *path) {
  (void)p; (void)path; return v->vol_stats.tree;
}
const char *PanelFilespec(const YtreeNovaPanel *p, const struct Volume *v) {
  (void)p; (void)v; return "*";
}
BOOL FsMatchFilespec(const FileEntry *file, const char *spec) {
  (void)file; (void)spec; return TRUE;
}
void FsApplyFilespec(DirEntry *d, const char *spec) { (void)d; (void)spec; }
void ApplyFilespecToTree(DirEntry *d, const char *spec) { (void)d; (void)spec; }
int StrVisualLength(const char *text) { return (int)strlen(text); }
int UI_Error(ViewContext *ctx, const char *module, int line, const char *fmt, ...) {
  (void)ctx; (void)module; (void)line; (void)fmt; assert(0); return 0;
}
void Panel_Sort(YtreeNovaPanel *p, int method) { (void)p; (void)method; }
void SetFileRenderingMetrics(YtreeNovaPanel *p, unsigned name, unsigned link,
                              unsigned user) {
  (void)p; (void)name; (void)link; (void)user;
}
void SetPanelFileMode(ViewContext *ctx, YtreeNovaPanel *p, int mode) {
  (void)ctx; (void)p; (void)mode;
}
int GetPanelFileMode(const YtreeNovaPanel *p) { return p->file_mode; }
void DisplayFiles(ViewContext *ctx, YtreeNovaPanel *p, const DirEntry *d,
                  int start, int highlight, int x, WINDOW *w) {
  (void)ctx;(void)p;(void)d;(void)x;(void)w;
  projected_start = start; projected_highlight = highlight;
}
int AppStateValidatedGenerationDomain(const char *id) {return id != NULL;}
int AppStateValidatedOwnerField(const char *id) {return id != NULL;}
ViewFocus AppStateResolveActivePanelFocus(const ViewContext *ctx) {
  (void)ctx; return focus;
}
int main(void) {
  ViewContext ctx = {0}; YtreeNovaPanel panels[2] = {{0}};
  struct Volume volume = {0}; DirEntry directory = {0}, child = {0};
  DirEntryList directories[1] = {{0}}; FileEntry *files[5], *child_files[5];
  volume.total_dirs = 1; volume.dir_entry_list = directories;
  volume.vol_stats.tree = &directory; directories[0].dir_entry = &directory;
  for (int index = 0; index < 5; ++index) {
    files[index] = calloc(1, sizeof(FileEntry) + 8);
    assert(files[index]);
    snprintf(files[index]->name, 8, "file%d", index);
    files[index]->matching = TRUE;
    files[index]->stat_struct.st_mode = S_IFREG;
    if (index > 0) files[index - 1]->next = files[index];
    child_files[index] = calloc(1, sizeof(FileEntry) + 8);
    assert(child_files[index]);
    snprintf(child_files[index]->name, 8, "child%d", index);
    child_files[index]->matching = TRUE;
    child_files[index]->stat_struct.st_mode = S_IFREG;
    child_files[index]->dir_entry = &child;
    if (index > 0) child_files[index - 1]->next = child_files[index];
  }
  directory.sub_tree = &child; child.up_tree = &directory;
  const int starts[] = {2, 99, -3, 0};
  const int cursors[] = {1, 1, -1, 0};
  const unsigned counts[] = {5, 5, 5, 0};
  const int projected[] = {2, 4, 0, 0};
  const int highlights[] = {3, 4, 0, -1};
  ctx.left = &panels[0]; ctx.right = &panels[1];
  for (int aggregate = 0; aggregate < 2; ++aggregate) {
  directory.global_flag = aggregate;
  for (int active = 0; active < 2; ++active) {
    ctx.active = &panels[active];
    for (int pane = 0; pane < 2; ++pane) {
      for (int mode = 0; mode < 2; ++mode) {
        focus = mode ? FOCUS_FILE : FOCUS_TREE;
        for (int item = 0; item < 4; ++item) {
          YtreeNovaPanel *p = &panels[pane], before;
          DirEntry *d = &directory;
          int directory_start = 43, directory_cursor = 9;
          directory.file = counts[item] ? files[0] : NULL;
          child.file = counts[item] ? child_files[0] : NULL;
          p->vol = &volume; p->pan_file_window = (WINDOW *)1;
          p->saved_focus = focus;
          p->panel_generation = 7; p->start_file = starts[item];
          p->file_cursor_pos = cursors[item];
          d->start_file = directory_start; d->cursor_pos = directory_cursor;
          snprintf(p->file_selection_dir_path, sizeof(p->file_selection_dir_path), "/stable");
          snprintf(p->file_selection_name, sizeof(p->file_selection_name), "selected");
          before = *p;
          DisplayFileWindow(&ctx, p, d);
          assert(p->file_count == counts[item] * (aggregate ? 2 : 1));
          assert(p->panel_generation == before.panel_generation);
          assert(p->start_file == before.start_file);
          assert(p->file_cursor_pos == before.file_cursor_pos);
          assert(p->cursor_pos == before.cursor_pos);
          assert(p->disp_begin_pos == before.disp_begin_pos);
          assert(p->saved_focus == before.saved_focus);
          assert(p->file_dir_entry == before.file_dir_entry);
          assert(p->hide_dot_files == before.hide_dot_files);
          assert(strcmp(p->file_selection_dir_path, before.file_selection_dir_path) == 0);
          assert(strcmp(p->file_selection_name, before.file_selection_name) == 0);
          assert(d->start_file == directory_start);
          assert(d->cursor_pos == directory_cursor);
          int expected_start = aggregate && item == 1 ? 9 : projected[item];
          int expected_highlight = aggregate && item == 1 ? 9 : highlights[item];
          assert(projected_start == (mode ? expected_start : 0));
          assert(projected_highlight == (mode ? expected_highlight : -1));
        }
      }
    }
  }
  }
  free(panels[0].file_entry_list); free(panels[1].file_entry_list);
  for (int index = 0; index < 5; ++index) {
    free(files[index]); free(child_files[index]);
  }
  return 0;
}
''')
    binary = tmp_path / "probe"
    subprocess.run([
        "cc", "-std=c99", "-D_DEFAULT_SOURCE", "-ffunction-sections",
        "-fdata-sections", "-Iinclude", str(probe), "src/ui/file_list.c",
        "src/ui/appstate_panel.c", "src/ui/appstate_render.c",
        "-Wl,--gc-sections", "-o", str(binary),
    ], check=True)
    subprocess.run([str(binary)], check=True)


def test_file_resize_settles_viewport_before_paint(tmp_path):
    probe = tmp_path / "resize_probe.c"
    probe.write_text(r'''
#include "ytnova_ui.h"
#include <assert.h>
#include <string.h>
void SetPanelFileMode(ViewContext *ctx, YtreeNovaPanel *p, int mode) {
  (void)ctx; (void)p; (void)mode;
}
int GetPanelFileMode(const YtreeNovaPanel *p) { return p->file_mode; }
int GetPanelMaxColumn(const YtreeNovaPanel *p) { (void)p; return 1; }
ViewFocus AppStateResolveActivePanelFocus(const ViewContext *ctx) {
  return ctx->active->saved_focus;
}
int AppStateValidatedGenerationDomain(const char *id) { return id != NULL; }
int AppStateValidatedOwnerField(const char *id) { return id != NULL; }
int main(void) {
  ViewContext ctx = {0}; YtreeNovaPanel panel = {0}, peer = {0};
  DirEntry directory = {0};
  FILE *input = tmpfile(), *output = tmpfile();
  assert(input && output);
  SCREEN *terminal = newterm("xterm", output, input);
  assert(terminal);
  WINDOW *window = newwin(4, 80, 0, 0);
  assert(window); ctx.ctx_file_window = window;
  const unsigned counts[] = {100, 5, 0};
  const int starts[] = {3, 99, 99};
  const int cursors[] = {8, 1, 1};
  const int settled_starts[] = {8, 4, 0};
  const int settled_cursors[] = {3, 0, 0};
  ctx.active = ctx.left = &panel; ctx.right = &peer;
  panel.saved_focus = FOCUS_FILE;
  snprintf(panel.file_selection_name, sizeof(panel.file_selection_name), "selected");
  for (int item = 0; item < 3; ++item) {
    panel.file_count = counts[item]; panel.panel_generation = 7;
    panel.start_file = starts[item]; panel.file_cursor_pos = cursors[item];
    directory.start_file = 0; directory.cursor_pos = 0;
    FileNav_RereadWindowSize(&ctx, &directory);
    assert(panel.start_file == settled_starts[item]);
    assert(panel.file_cursor_pos == settled_cursors[item]);
    assert(directory.start_file == panel.start_file);
    assert(directory.cursor_pos == panel.file_cursor_pos);
    assert(panel.panel_generation == 8);
    assert(panel.saved_focus == FOCUS_FILE);
    assert(strcmp(panel.file_selection_name, "selected") == 0);
    assert(peer.panel_generation == 0 && peer.start_file == 0);
    FileNav_RereadWindowSize(&ctx, &directory);
    assert(panel.panel_generation == 9);
  }
  panel.saved_focus = FOCUS_TREE; panel.panel_generation = 7;
  panel.start_file = 43; panel.file_cursor_pos = 9;
  directory.start_file = 0; directory.cursor_pos = -1;
  FileNav_RereadWindowSize(&ctx, &directory);
  assert(panel.start_file == 43 && panel.file_cursor_pos == 9);
  assert(panel.panel_generation == 7 && directory.cursor_pos == -1);
  FileNav_RereadWindowSize(NULL, &directory);
  ctx.active = NULL; FileNav_RereadWindowSize(&ctx, &directory);
  assert(panel.panel_generation == 7 && peer.panel_generation == 0);
  delwin(window); endwin(); delscreen(terminal); fclose(input); fclose(output);
  return 0;
}
''')
    binary = tmp_path / "resize_probe"
    subprocess.run([
        "cc", "-std=c99", "-D_DEFAULT_SOURCE", "-ffunction-sections",
        "-fdata-sections", "-Iinclude", str(probe), "src/ui/file_nav.c",
        "src/ui/appstate_panel.c", "src/ui/appstate_render.c",
        "-Wl,--gc-sections", "-lncursesw", "-o", str(binary),
    ], check=True)
    subprocess.run([str(binary)], check=True)


def test_file_navigation_publishes_the_drawn_viewport(tmp_path):
    probe = tmp_path / "navigation.c"
    probe.write_text(r'''
#include "ytnova_ui.h"
#include "ytnova_fs.h"
#include <assert.h>
static int paints;
int AppStateValidatedGenerationDomain(const char *id) { return id != NULL; }
int AppStateValidatedOwnerField(const char *id) { return id != NULL; }
void DisplayFiles(ViewContext *ctx, YtreeNovaPanel *p, const DirEntry *d,
                  int start, int highlight, int x, WINDOW *w) {
  (void)x; (void)w;
  ctx->ctrl_file_hide_right = 0;
  assert(p->start_file == d->start_file && p->start_file == start);
  assert(p->file_cursor_pos == d->cursor_pos);
  assert(highlight == p->start_file + p->file_cursor_pos);
  assert(p->panel_generation == 8);
  paints++;
}
char *GetPath(DirEntry *directory, char *path) {
  (void)directory; path[0] = 0; return path;
}
void DisplayHeaderPath(ViewContext *ctx, const char *path) { (void)ctx; (void)path; }
void CapturePanelSelectionAnchor(ViewContext *ctx, YtreeNovaPanel *panel,
                                  const DirEntry *directory) {
  (void)ctx; (void)panel; (void)directory;
}
int main(void) {
  ViewContext ctx = {0}; YtreeNovaPanel panel = {0}; DirEntry directory = {0};
  int x = 0;
  ctx.active = &panel; ctx.ctrl_file_max_disp_files = 6; panel.file_count = 20;
  for (int step = 1; step <= 3; step += 2) {
    ctx.ctrl_file_x_step = step;
    for (int left = 0; left < 2; ++left) {
      panel.panel_generation = 7; panel.start_file = 9; panel.file_cursor_pos = 0;
      directory.start_file = 2; directory.cursor_pos = 3;
      ctx.ctrl_file_hide_right = 99;
      if (left) FileNav_MoveLeft(&ctx, &directory, &x);
      else FileNav_MoveRight(&ctx, &directory, &x);
      assert(panel.panel_generation == 8);
      if (step == 1 && !left) assert(x == 0);
    }
  }
  assert(paints == 4);
  return 0;
}
''')
    binary = tmp_path / "navigation"
    subprocess.run([
        "cc", "-std=c99", "-D_DEFAULT_SOURCE", "-ffunction-sections",
        "-fdata-sections", "-Iinclude", str(probe), "src/ui/file_nav.c",
        "src/ui/appstate_panel.c", "src/ui/appstate_render.c",
        "-Wl,--gc-sections", "-o", str(binary),
    ], check=True)
    subprocess.run([str(binary)], check=True)


def test_inactive_paint_does_not_reload_an_unlogged_file_anchor(tmp_path):
    probe = tmp_path / "inactive.c"
    probe.write_text(r'''
#include "ytnova_ui.h"
#include "ytnova_fs.h"
#include <assert.h>
static int reloads, paints, builds;
int GetPanelVisibleSelectionIndex(const YtreeNovaPanel *p) { (void)p; return 0; }
BOOL PanelComputeViewportPosition(const YtreeNovaPanel *p, int target, int height,
                                   int *begin, int *cursor) {
  (void)p; (void)target; (void)height; *begin = *cursor = 0; return TRUE;
}
DirEntry *ResolvePanelAnchorTarget(const YtreeNovaPanel *p, const struct Volume *v,
                                    const char *path) {
  (void)p; (void)path; return v->vol_stats.tree;
}
char *GetPath(DirEntry *directory, char *path) {
  (void)directory; snprintf(path, PATH_LENGTH + 1, "/logged"); return path;
}
void DirOps_ReloadPanelFileAnchorIfMissing(ViewContext *ctx, YtreeNovaPanel *p,
                                           DirEntry *directory) {
  (void)ctx; (void)directory; reloads++; p->panel_generation++;
}
void FreeFileEntryList(YtreeNovaPanel *p) { p->file_entry_list = NULL; }
void BuildFileEntryList(ViewContext *ctx, YtreeNovaPanel *p) {
  (void)ctx; builds++; p->file_count = 0;
}
void DisplayTree(ViewContext *ctx, struct Volume *v, WINDOW *w,
                  int start, int highlight, BOOL active) {
  (void)ctx; (void)v; (void)w; (void)start; (void)highlight; (void)active;
}
void DisplayFiles(ViewContext *ctx, YtreeNovaPanel *p, const DirEntry *d,
                   int start, int highlight, int x, WINDOW *w) {
  (void)ctx; (void)p; (void)d; (void)x; (void)w;
  assert(start == 0 && highlight == -1); paints++;
}
ViewFocus AppStateResolveActivePanelFocus(const ViewContext *ctx) {
  return ctx->active->saved_focus;
}
int main(void) {
  ViewContext ctx = {0}; YtreeNovaPanel peer = {0}, panel = {0};
  struct Volume volume = {0}; DirEntry directory = {0};
  DirEntryList directories[1] = {{0}};
  FILE *input = tmpfile(), *output = tmpfile();
  assert(input && output);
  SCREEN *terminal = newterm("xterm", output, input);
  assert(terminal);
  WINDOW *tree = newwin(10, 40, 0, 0), *files = newwin(3, 40, 11, 0);
  assert(tree && files);
  ctx.active = &peer; ctx.left = &panel; ctx.right = &peer;
  volume.vol_stats.tree = &directory; volume.total_dirs = 1;
  volume.dir_entry_list = directories; directories[0].dir_entry = &directory;
  volume.volume_generation = 11;
  directory.not_scanned = directory.unlogged_flag = TRUE;
  panel.vol = &volume; panel.saved_focus = FOCUS_FILE;
  panel.pan_dir_window = tree; panel.pan_file_window = files;
  panel.start_file = 43; panel.file_cursor_pos = 9; panel.panel_generation = 7;
  snprintf(panel.file_selection_dir_path, sizeof(panel.file_selection_dir_path), "/logged");
  snprintf(panel.file_selection_name, sizeof(panel.file_selection_name), "remembered");
  RenderInactivePanel(&ctx, &panel);
  assert(reloads == 0 && builds == 1 && paints == 1);
  assert(panel.panel_generation == 7 && volume.volume_generation == 11);
  assert(panel.start_file == 43 && panel.file_cursor_pos == 9);
  assert(directory.not_scanned && directory.unlogged_flag && !directory.file);
  assert(strcmp(panel.file_selection_name, "remembered") == 0);
  delwin(files); delwin(tree); endwin(); delscreen(terminal);
  fclose(input); fclose(output); return 0;
}
''')
    binary = tmp_path / "inactive"
    subprocess.run([
        "cc", "-std=c99", "-D_DEFAULT_SOURCE", "-ffunction-sections",
        "-fdata-sections", "-Iinclude", str(probe), "src/ui/display.c",
        "src/ui/appstate_render.c", "-Wl,--gc-sections", "-lncursesw",
        "-o", str(binary),
    ], check=True)
    subprocess.run([str(binary)], check=True)


@pytest.mark.parametrize("split", [False, True])
def test_tree_preview_detour_preserves_last_file_selection(
    ytnova_binary, tmp_path, split
):
    root = tmp_path / "workspace"
    alpha, beta = root / "alpha", root / "beta"
    alpha.mkdir(parents=True)
    beta.mkdir()
    destination = tmp_path / "destination"
    destination.mkdir()
    for index in range(40):
        (alpha / f"alpha_{index:02}.txt").write_text(f"payload {index}\n")
    (beta / "beta.txt").write_text("different directory\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        assert tui.wait_for_text("alpha")
        tui.send_keystroke(Keys.DOWN)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_condition(_file_focus)
        tui.send_keystroke(Keys.END)
        if split:
            tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke(Keys.DOWN)
        assert tui.wait_for_text("beta.txt")
        tui.child.setwinsize(30, 100)
        tui.screen.resize(30, 100)
        assert tui.wait_for_text("beta.txt")
        tui.send_keystroke(Keys.UP)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_condition(_file_focus)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: alpha_39.txt"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        copied = destination / "alpha_39.txt"
        expected = (alpha / "alpha_39.txt").read_bytes()
        assert tui.wait_for_condition(lambda _: copied.exists() and copied.read_bytes() == expected)
        assert copied.read_bytes() == expected
    finally:
        tui.quit()


@pytest.mark.parametrize("remember_file", [False, True])
def test_inactive_tree_summary_ignores_frozen_and_peer_file_scroll(
    ytnova_binary, tmp_path, remember_file
):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / ".ytnova").write_text("[GLOBAL]\nSMALLWINDOWSKIP=1\n")
    alpha, beta = root / "alpha", root / "beta"
    alpha.mkdir()
    beta.mkdir()
    for index in range(300):
        (alpha / f"alpha_{index:03d}.txt").write_text(f"alpha {index}\n")
        (beta / f"beta_{index:03d}.txt").write_text(f"beta {index}\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        assert tui.wait_for_text("alpha")
        tui.send_keystroke(Keys.DOWN)
        if remember_file:
            tui.send_keystroke(Keys.ENTER)
            assert tui.wait_for_condition(_file_focus)
            tui.send_keystroke(Keys.END)
            tui.send_keystroke(Keys.ESC)
            tui.send_keystroke(Keys.DOWN)
        prefix = "beta" if remember_file else "alpha"
        tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_condition(_file_focus)
        tui.send_keystroke(f"/{prefix}_299.txt" + Keys.ENTER)
        tui.child.setwinsize(30, 100)
        tui.screen.resize(30, 100)

        def summary_starts_at_first_file(snapshot):
            split_column = _detect_split_column(snapshot)
            return split_column is not None and any(
                f"{prefix}_000.txt" in _tree_panel_segment(line, split_column, "left")
                for line in snapshot
            )

        assert tui.wait_for_condition(summary_starts_at_first_file), "\n".join(tui.get_screen_dump())
        if remember_file:
            tui.send_keystroke(Keys.TAB)
            tui.send_keystroke(Keys.UP)
            tui.send_keystroke(Keys.ENTER)
            assert tui.wait_for_condition(_file_focus)
            tui.send_keystroke(Keys.COPY)
            assert tui.wait_for_text("COPY: alpha_299.txt"), "\n".join(tui.get_screen_dump())
            tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()


def test_shared_refresh_hydrates_frozen_file_anchor_before_paint(
    ytnova_binary, tmp_path, frame_tracer
):
    root = tmp_path / "workspace"
    inner = root / "alpha" / "inner"
    inner.mkdir(parents=True)
    (root / ".ytnova").write_text("[GLOBAL]\nTREEDEPTH=1\nSMALLWINDOWSKIP=1\n")
    (inner / "keep.txt").write_text("remembered file\n")
    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(root),
        env_extra={"LD_PRELOAD": str(frame_tracer)},
        frame_token="projection-shared-refresh",
    )
    try:
        assert tui.wait_for_text("alpha")
        tui.send_keystroke(Keys.DOWN)
        assert drive_action_until(
            tui, Keys.RIGHT,
            lambda snapshot: (_panel_path_header(snapshot) or "").endswith("/inner"),
            max_actions=3,
        )
        assert drive_action_until(
            tui, Keys.ENTER, _file_focus,
            max_actions=2,
        )
        tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.TAB)
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke(Keys.HOME)
        assert tui.wait_for_condition(
            lambda snapshot: (_panel_path_header(snapshot) or "").endswith("/workspace")
        )
        (inner / "fresh.txt").write_text("new payload after shared refresh\n")
        tui.clear_committed_frames()

        def left_contains(snapshot, name):
            split_column = _detect_split_column(snapshot)
            return split_column is not None and any(
                name in _tree_panel_segment(line, split_column, "left")
                for line in snapshot
            )

        assert tui.send_and_wait_for_condition(
            Keys.F5, lambda snapshot: left_contains(snapshot, "fresh.txt")
        ), "\n".join(tui.get_screen_dump())
        assert tui.committed_frames
        assert all(left_contains(frame, "keep.txt") for frame in tui.committed_frames)
        tui.send_keystroke(Keys.TAB)
        assert tui.wait_for_condition(_file_focus)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text("COPY: keep.txt"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()
