"""Selected-file commands use the identity chosen by selection seek."""

import pytest
import subprocess
from helpers_ui import footer_lines_from_lines
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize("completion,selected", [(Keys.ENTER, 15), (Keys.ESC, 3)])
def test_file_list_jump_copy_uses_selected_identity(
    ytnova_binary, tmp_path, completion, selected
):
    root = tmp_path / "source"
    root.mkdir()
    destination = tmp_path / "destination"
    destination.mkdir()
    (root / ".ytnova").write_text("[GLOBAL]\nSMALLWINDOWSKIP=1\n")
    for index in range(20):
        (root / f"alpha_{index:03d}.txt").write_text(f"payload {index}\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.DOWN + Keys.DOWN + Keys.DOWN)
        tui.send_keystroke("/alpha_015.txt" + completion)
        tui.send_keystroke(Keys.COPY)
        name = f"alpha_{selected:03d}.txt"
        assert tui.wait_for_text(f"COPY: {name}"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        copied = destination / name
        expected = (root / name).read_bytes()
        assert tui.wait_for_condition(lambda _: copied.exists() and copied.read_bytes() == expected)
    finally:
        tui.quit()


@pytest.mark.parametrize("action,selected", [(Keys.HOME, 0), (Keys.END, 19)])
@pytest.mark.parametrize("split", [False, True])
def test_file_home_end_copy_and_cancel_preserve_selected_identity(
    ytnova_binary, tmp_path, action, selected, split
):
    root = tmp_path / "source"
    root.mkdir()
    destination = tmp_path / "destination"
    destination.mkdir()
    for index in range(20):
        (root / f"alpha_{index:03d}.txt").write_text(f"payload {index}\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_condition(lambda snapshot: any(
            line.lstrip().startswith("FILE ") for line in footer_lines_from_lines(snapshot)
        ))
        if split:
            tui.send_keystroke(Keys.F8)
        tui.send_keystroke(Keys.DOWN + Keys.DOWN + Keys.DOWN)
        tui.send_keystroke(action)
        name = f"alpha_{selected:03d}.txt"
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text(f"COPY: {name}"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text(f"COPY: {name}")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke(Keys.COPY)
        assert tui.wait_for_text(f"COPY: {name}")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        copied = destination / name
        expected = (root / name).read_bytes()
        assert tui.wait_for_condition(lambda _: copied.exists() and copied.read_bytes() == expected)
    finally:
        tui.quit()


def test_tree_home_end_preserve_frozen_file_snapshot(tmp_path):
    probe = tmp_path / "tree_seek.c"
    probe.write_text(r'''
#include "ytnova_ui.h"
#include "ytnova_fs.h"
#include <assert.h>
YtreeNovaAction AppStateValidatedKeyAction(YtreeNovaAction action) { return action; }
int AppStateValidatedDispatchSurface(const char *id) { return id != NULL; }
int AppStateValidatedGenerationDomain(const char *id) { return id != NULL; }
int AppStateValidatedOwnerField(const char *id) { return id != NULL; }
int PanelFindFirstVisibleDirIndex(const YtreeNovaPanel *p) { (void)p; return 0; }
int PanelFindLastVisibleDirIndex(const YtreeNovaPanel *p) { return p->vol->total_dirs - 1; }
int PanelFindNextVisibleDirIndex(const YtreeNovaPanel *p, int idx, int direction) {
  (void)p; (void)direction; return idx;
}
BOOL PanelComputeViewportPosition(const YtreeNovaPanel *p, int idx, int height,
                                   int *begin, int *cursor) {
  (void)p; (void)height; *begin = 0; *cursor = idx; return TRUE;
}
DirEntry *GetPanelDirEntry(YtreeNovaPanel *p) {
  return p->vol->dir_entry_list[p->disp_begin_pos + p->cursor_pos].dir_entry;
}
void DisplayFileWindow(ViewContext *ctx, YtreeNovaPanel *p, const DirEntry *d) {
  (void)ctx; (void)d;
  assert(p->saved_focus == FOCUS_TREE);
  assert(p->start_file == 43 && p->file_cursor_pos == 9);
  assert(strcmp(p->file_selection_name, "remembered") == 0);
}
void DisplayTree(ViewContext *ctx, struct Volume *v, WINDOW *w,
                  int start, int highlight, BOOL active) {
  (void)ctx; (void)v; (void)w; (void)start; (void)highlight; (void)active;
}
void RefreshWindow(WINDOW *window) { (void)window; }
void UpdateStatsPanel(ViewContext *ctx, const DirEntry *d, const Statistic *s) {
  (void)ctx; (void)d; (void)s;
}
char *GetPath(DirEntry *d, char *path) { (void)d; path[0] = 0; return path; }
void DisplayHeaderPath(ViewContext *ctx, const char *path) { (void)ctx; (void)path; }
int main(void) {
  ViewContext ctx = {0}; YtreeNovaPanel panel = {0}, peer = {0};
  struct Volume volume = {0}; DirEntry directory[3] = {{0}};
  DirEntryList directories[3] = {{0}}; DirEntry *selected = &directory[1];
  PanelVolumeFileState snapshot = {0}; PathList tags = {0};
  volume.total_dirs = 3; volume.dir_entry_list = directories;
  for (int index = 0; index < 3; ++index) directories[index].dir_entry = &directory[index];
  ctx.active = ctx.left = &panel; ctx.right = &peer; ctx.layout.dir_win_height = 10;
  panel.vol = &volume; panel.saved_focus = FOCUS_TREE;
  panel.start_file = 43; panel.file_cursor_pos = 9; panel.cursor_pos = 1;
  panel.volume_file_state = &snapshot; panel.tagged_paths = &tags;
  snapshot.saved_file_start = 43; snapshot.saved_file_cursor = 9;
  snapshot.saved_panel_generation = panel.panel_generation = 7;
  snprintf(panel.file_selection_name, sizeof(panel.file_selection_name), "remembered");
  snprintf(panel.file_selection_dir_path, sizeof(panel.file_selection_dir_path), "/remembered");
  DirNav_MoveHome(&ctx, &selected, &panel);
  assert(selected == &directory[0]);
  DirNav_MoveEnd(&ctx, &selected, &panel);
  assert(selected == &directory[2]);
  assert(panel.start_file == 43 && panel.file_cursor_pos == 9);
  assert(strcmp(panel.file_selection_dir_path, "/remembered") == 0);
  assert(strcmp(panel.file_selection_name, "remembered") == 0);
  assert(panel.tagged_paths == &tags && panel.volume_file_state == &snapshot);
  assert(snapshot.saved_file_start == 43 && snapshot.saved_file_cursor == 9);
  assert(snapshot.saved_panel_generation == 7 && panel.panel_generation > 7);
  assert(peer.panel_generation == 0 && peer.start_file == 0);
  return 0;
}
''')
    binary = tmp_path / "tree_seek"
    subprocess.run([
        "cc", "-std=c99", "-D_DEFAULT_SOURCE", "-ffunction-sections", "-fdata-sections",
        "-Iinclude", str(probe), "src/ui/dir_nav.c", "src/ui/nav_utils.c",
        "src/ui/appstate_panel.c", "-Wl,--gc-sections", "-o", str(binary),
    ], check=True)
    subprocess.run([str(binary)], check=True)
