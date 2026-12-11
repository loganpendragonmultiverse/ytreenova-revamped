/* Explicit same-path relog transaction. Persistent restore records retain their
 * strict generation guards; this short-lived transaction resolves fresh keys. */
#include "ytnova_relog.h"
#include "ytnova_appstate_actions.h"
#include "ytnova_appstate_focus.h"
#include "ytnova_appstate_layout.h"
#include "ytnova_appstate_mode.h"
#include "ytnova_appstate_panel.h"
#include "ytnova_appstate_visibility.h"
#include "ytnova_appstate_volume.h"
#include "ytnova_appstate_window.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_panel_anchor.h"
#include "ytnova_preview.h"
#include "ytnova_ui.h"
#include <string.h>

typedef struct {
  YtreeNovaPanel *panel;
  PanelViewportSnapshot tree;
  char file_directory[PATH_LENGTH + 1];
  char selected_file[PATH_LENGTH + 1];
  char top_file[PATH_LENGTH + 1];
  char filespec[FILE_SPEC_LENGTH + 1];
  PathList *tags;
  ViewFocus focus;
  BOOL big_file;
  BOOL hidden;
  BOOL global;
  BOOL global_all;
  BOOL tagged;
  int relative_row;
  int file_mode;
  int dir_mode;
  int fixed_width;
} RelogPanelSnapshot;

struct RelogSnapshot {
  RelogPanelSnapshot panes[2];
  int volume_id;
  int sort;
};

BOOL Relog_MarkAcceptedFileRequest(YtreeNovaPanel *panel) {
  if (!panel || !panel->vol)
    return FALSE;
  if (panel->saved_focus != FOCUS_FILE)
    return TRUE;
  DirEntry *directory = GetPanelDirEntry(panel);
  return directory && AppStateCommitDirEntryLogFlag(directory, TRUE);
}

BOOL Relog_IsCurrentPath(const YtreeNovaPanel *panel, const char *path) {
  char resolved[PATH_LENGTH + 1];
  return panel && panel->vol && path && realpath(path, resolved) &&
         strcmp(resolved, panel->vol->vol_stats.log_path) == 0;
}

void Relog_Free(RelogSnapshot *snapshot) {
  if (!snapshot)
    return;
  for (size_t index = 0; index < 2; ++index)
    FreePathList(snapshot->panes[index].tags);
  free(snapshot);
}

static void CaptureFilePath(const YtreeNovaPanel *panel, int index, char *path) {
  path[0] = '\0';
  if (panel->file_entry_list && index >= 0 && (unsigned)index < panel->file_count)
    GetFileNamePath(panel->file_entry_list[index].file, path);
}

static void CaptureRelogPanel(ViewContext *ctx, RelogPanelSnapshot *saved,
                               YtreeNovaPanel *panel) {
  DirEntry *directory = GetPanelDirEntry(panel);
  saved->panel = panel;
  saved->focus = panel->saved_focus;
  saved->big_file = panel->saved_big_file_view;
  saved->hidden = panel->hide_dot_files;
  saved->file_mode = panel->file_mode;
  saved->dir_mode = panel->dir_mode;
  saved->fixed_width = panel->fixed_col_width;
  saved->relative_row = MAXIMUM(0, panel->file_cursor_pos);
  CapturePanelViewportSnapshot(panel, panel->vol, &saved->tree);
  snprintf(saved->filespec, sizeof(saved->filespec), "%s", PanelFilespec(panel, panel->vol));
  saved->tags = PanelTags_ClonePaths(panel);
  if (!directory)
    return;
  GetPath(directory, saved->file_directory);
  saved->global = directory->global_flag;
  saved->global_all = directory->global_all_volumes;
  saved->tagged = directory->tagged_flag;
  if (!panel->file_entry_list)
    BuildFileEntryList(ctx, panel);
  if (saved->focus == FOCUS_FILE && panel->file_selection_name[0] &&
      panel->file_selection_dir_path[0] && !saved->global) {
    (void)Path_Join(saved->selected_file, sizeof(saved->selected_file),
                    panel->file_selection_dir_path, panel->file_selection_name);
  } else {
    CaptureFilePath(panel, panel->start_file + panel->file_cursor_pos, saved->selected_file);
  }
  CaptureFilePath(panel, panel->start_file, saved->top_file);
  DEBUG_LOG("Relog capture: pane=%p selected='%s' top='%s' start=%d row=%d",
            (void *)panel, saved->selected_file, saved->top_file,
            panel->start_file, panel->file_cursor_pos);
}

RelogSnapshot *Relog_Capture(ViewContext *ctx, const struct Volume *volume) {
  RelogSnapshot *snapshot;
  if (!ctx || !ctx->active || ctx->active->vol != volume || !volume ||
      !AppStateValidatedTransition("transition.refresh-rebuild.explicit-log"))
    return NULL;
  YtreeNovaPanel *panels[] = {ctx->left, ctx->right};
  snapshot = xcalloc(1, sizeof(*snapshot));
  snapshot->volume_id = volume->id;
  snapshot->sort = volume->vol_stats.kind_of_sort;
  for (size_t index = 0; index < 2; ++index)
    if (panels[index] && panels[index]->vol == volume)
      CaptureRelogPanel(ctx, &snapshot->panes[index], panels[index]);
  return snapshot;
}

static int FindRelogFile(const YtreeNovaPanel *panel, const char *path, BOOL nearest) {
  int next = -1, previous = -1;
  char next_path[PATH_LENGTH + 1] = "";
  char previous_path[PATH_LENGTH + 1] = "";
  char candidate[PATH_LENGTH + 1];
  for (unsigned index = 0; index < panel->file_count; ++index) {
    GetFileNamePath(panel->file_entry_list[index].file, candidate);
    int relation = strcmp(candidate, path);
    if (relation == 0)
      return (int)index;
    if (!nearest)
      continue;
    if (relation > 0 && (next < 0 || strcmp(candidate, next_path) < 0)) {
      next = (int)index;
      snprintf(next_path, sizeof(next_path), "%s", candidate);
    } else if (relation < 0 && (previous < 0 || strcmp(candidate, previous_path) > 0)) {
      previous = (int)index;
      snprintf(previous_path, sizeof(previous_path), "%s", candidate);
    }
  }
  return next >= 0 ? next : previous;
}

static BOOL RestoreRelogFiles(ViewContext *ctx, const RelogPanelSnapshot *saved) {
  YtreeNovaPanel *panel = saved->panel;
  DirEntry *directory = ResolvePanelAnchorTarget(panel, panel->vol, saved->file_directory);
  char directory_path[PATH_LENGTH + 1];
  int selected, top, height;
  if (!directory)
    directory = GetPanelDirEntry(panel);
  if (!directory || !AppStateCommitPanelFileAnchor(panel, directory) ||
      !AppStateCommitDirEntryGlobalFilter(directory, saved->global, saved->global_all) ||
      !AppStateCommitDirEntryTaggedFilter(directory, saved->tagged) ||
      !AppStateCommitDirEntryFileShape(directory, saved->big_file))
    return FALSE;
  GetPath(directory, directory_path);
  if (!AppStateCommitPanelFileSelection(panel, directory_path, NULL))
    return FALSE;
  PanelTags_ApplyToTree(ctx, panel);
  BuildFileEntryList(ctx, panel);
  selected = FindRelogFile(panel, saved->selected_file, TRUE);
  DEBUG_LOG("Relog resolve: pane=%p requested='%s' selected=%d count=%u",
            (void *)panel, saved->selected_file, selected, panel->file_count);
  if (selected < 0) {
    if (!AppStateCommitPanelFileViewport(panel, 0, 0))
      return FALSE;
    return saved->focus != FOCUS_FILE || AppStateCommitPanelFocus(ctx, panel, FOCUS_TREE);
  }
  top = FindRelogFile(panel, saved->top_file, FALSE);
  if (top < 0)
    top = MAXIMUM(0, selected - saved->relative_row);
  height = panel->pan_file_window
               ? MAXIMUM(1, getmaxy(panel->pan_file_window)) * MAXIMUM(1, panel->max_column)
               : INT_MAX;
  if (saved->focus == FOCUS_FILE) {
    if (selected < top)
      top = selected;
    else if (selected - top >= height)
      top = MAXIMUM(0, selected - MINIMUM(saved->relative_row, height - 1));
  }
  if (!AppStateCommitPanelFileViewport(panel, top, selected - top) ||
      !AppStateCommitPanelFileSelection(panel, directory_path,
                                        panel->file_entry_list[selected].file->name))
    return FALSE;
  /* Shared DirEntry is only the active projection, never an inactive owner. */
  return panel != ctx->active ||
         AppStateCommitDirEntryFileViewport(directory, top, selected - top);
}

static BOOL RestoreRelogPanel(ViewContext *ctx, const RelogPanelSnapshot *saved) {
  YtreeNovaPanel *panel = saved->panel;
  if (!panel)
    return TRUE;
  if (!AppStateSeedPanelVisibilityFilter(panel, saved->hidden) ||
      !SetPanelFilespec(panel, saved->filespec) ||
      !AppStateCommitPanelFocus(ctx, panel, saved->focus) ||
      !AppStateCommitPanelFileShape(panel, saved->big_file) ||
      !AppStateCommitPanelFileDisplayMode(panel, saved->file_mode) ||
      !AppStateCommitPanelDirectoryDisplayMode(panel, saved->dir_mode) ||
      !AppStateCommitPanelFixedColumnWidth(panel, saved->fixed_width) ||
      !AppStateSetPanelFileWindowHandle(ctx, panel,
          saved->focus == FOCUS_FILE && saved->big_file))
    return FALSE;
  PanelTags_RestorePaths(panel, saved->tags);
  if (!RestorePanelViewportSnapshot(panel->vol, panel, &saved->tree, NULL) ||
      !RestoreRelogFiles(ctx, saved))
    return FALSE;
  return TRUE;
}

static BOOL SaveRelogPanelSnapshot(YtreeNovaPanel *panel) {
  if (!panel)
    return TRUE;
  SavePanelTreeViewportSnapshot(panel);
  PanelVolumeFileState *state = GetPanelVolumeFileState(panel, panel->vol->id);
  return AppStateCommitPanelVolumeFileSnapshot(
      state, panel->start_file, panel->file_cursor_pos, panel->panel_generation,
      panel->vol->volume_generation, panel->saved_focus, panel->saved_big_file_view,
      panel->file_selection_dir_path, panel->file_selection_dir_path,
      panel->file_selection_name);
}

BOOL Relog_Restore(ViewContext *ctx, const RelogSnapshot *snapshot,
                    struct Volume *volume, BOOL topology_changed) {
  const RelogPanelSnapshot *active = NULL;
  if (!ctx || !ctx->active || !snapshot || !volume ||
      ctx->active->vol != volume || volume->id != snapshot->volume_id ||
      !AppStateValidatedTransition("transition.rebuild-rebind-callback.panel-anchor") ||
      !AppStateValidatedOwnerField("panel.restore_snapshot"))
    return FALSE;
  unsigned int generation_before = volume->volume_generation;
  for (size_t index = 0; index < 2; ++index) {
    const YtreeNovaPanel *panel = snapshot->panes[index].panel;
    if (panel && ((panel != ctx->left && panel != ctx->right) || panel->vol != volume))
      return FALSE;
  }
  if (topology_changed && !AppStateCommitVolumeGeneration(volume))
    return FALSE;
  SetKindOfSort(snapshot->sort, &volume->vol_stats);
  int directory_count = 0;
  BuildDirEntryList(ctx, volume, &directory_count);
  for (size_t index = 0; index < 2; ++index) {
    const RelogPanelSnapshot *saved = &snapshot->panes[index];
    if (saved->panel == ctx->active)
      active = saved;
    else if (!RestoreRelogPanel(ctx, saved))
      return FALSE;
  }
  if (!active || !RestoreRelogPanel(ctx, active) ||
      !AppStateCommitViewMode(ctx, volume->vol_stats.log_mode) ||
      !AppStateCommitDirectoryDisplayMode(ctx, ctx->active->dir_mode) ||
      !AppStateCommitFixedColumnWidth(ctx, ctx->active->fixed_col_width) ||
      !AppStateSyncActiveWindowHandles(ctx))
    return FALSE;
  if (topology_changed) {
    for (size_t index = 0; index < 2; ++index)
      Preview_InvalidatePanel(snapshot->panes[index].panel);
  }
  PanelTags_ApplyToTree(ctx, ctx->active);
  DirEntry *directory = GetPanelDirEntry(ctx->active);
  if (!directory)
    return FALSE;
  if (ctx->hook_recalculate_sys_stats)
    ctx->hook_recalculate_sys_stats(ctx, &volume->vol_stats);
  unsigned int projection_generation[2] = {0};
  for (size_t index = 0; index < 2; ++index) {
    YtreeNovaPanel *panel = snapshot->panes[index].panel;
    if (!SaveRelogPanelSnapshot(panel))
      return FALSE;
    if (panel)
      projection_generation[index] = panel->panel_generation;
  }
  RefreshView(ctx, directory);
  DEBUG_LOG("Relog generation: topology_changed=%d before=%u after=%u",
            topology_changed, generation_before, volume->volume_generation);
  for (size_t index = 0; index < 2; ++index) {
    const YtreeNovaPanel *panel = snapshot->panes[index].panel;
    if (panel)
      DEBUG_LOG("Relog projection generation: pane=%zu before=%u after=%u",
                index, projection_generation[index], panel->panel_generation);
  }
  DEBUG_LOG("Relog projected: selected='%s' start=%d row=%d",
            ctx->active->file_selection_name, ctx->active->start_file,
            ctx->active->file_cursor_pos);
  return TRUE;
}
