#include "ytnova_preview.h"
#include "watcher.h"
#include "ytnova_appstate_actions.h"
#include "ytnova_appstate_focus.h"
#include "ytnova_appstate_layout.h"
#include "ytnova_appstate_modal.h"
#include "ytnova_appstate_panel.h"
#include "ytnova_appstate_window.h"
#include "ytnova_split_transition.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include <string.h>

BOOL Preview_InitializeSession(ViewContext *ctx, DirEntry *directory) {
  YtreeNovaPanel *panels[] = {ctx->left, ctx->right};
  if (!Preview_PreparePanels(ctx, directory))
    return FALSE;
  for (size_t index = 0; index < 2; ++index) {
    YtreeNovaPanel *panel = panels[index];
    PanelPreviewState state;
    if (!ctx->is_split_screen && panel != ctx->active)
      continue;
    state = panel->preview;
    state.saved_fixed_width = panel->fixed_col_width;
    state.return_focus = panel == ctx->active ? ctx->preview_return_focus : panel->saved_focus;
    state.return_start_file = panel == ctx->active ? directory->start_file : panel->start_file;
    state.return_cursor = panel == ctx->active ? directory->cursor_pos : panel->file_cursor_pos;
    snprintf(state.return_target, sizeof(state.return_target), "%s", state.target);
    if (!AppStateCommitPanelPreview(panel, &state))
      return FALSE;
  }
  return AppStateCommitPreviewComposition(ctx, FALSE, FALSE);
}

static BOOL PreviewReturnPositionMatches(const YtreeNovaPanel *panel) {
  const PanelPreviewState *state = &panel->preview;
  int index = state->return_start_file + state->return_cursor;
  char path[PATH_LENGTH + 1];

  /* A scan can move the same target to a new row. Keep its live selection
   * when the old viewport would put the cursor on a different file. */
  if (strcmp(state->target, state->return_target) != 0 || index < 0 ||
      !panel->file_entry_list || (unsigned int)index >= panel->file_count)
    return FALSE;
  const FileEntry *file = panel->file_entry_list[index].file;
  if (!file)
    return FALSE;
  GetFileNamePath(file, path);
  return strcmp(path, state->return_target) == 0;
}

static BOOL ClosePreview(ViewContext *ctx, PreviewTransitionResult *result) {
  const PanelPreviewState *state = &ctx->active->preview;
  if (!AppStateCommitPreviewMode(ctx, FALSE) ||
      !AppStateCommitPreviewReturn(ctx, ctx->active, state->return_focus) ||
      !AppStateCommitPanelFocus(ctx, ctx->active, state->return_focus) ||
      !AppStateCommitFixedColumnWidth(ctx, state->saved_fixed_width))
    return FALSE;
  if (PreviewReturnPositionMatches(ctx->active)) {
    (void)AppStateCommitDirEntryFileViewport(result->directory,
                                             state->return_start_file, state->return_cursor);
    (void)AppStateCommitPanelFileViewport(ctx->active,
                                          state->return_start_file, state->return_cursor);
  }
  if (ctx->is_split_screen) {
    YtreeNovaPanel *other = ctx->active == ctx->left ? ctx->right : ctx->left;
    if (!AppStateCommitPanelFocus(ctx, other, other->preview.return_focus) ||
        !AppStateCommitPanelFixedColumnWidth(other, other->preview.saved_fixed_width))
      return FALSE;
    if (PreviewReturnPositionMatches(other) &&
        !AppStateCommitPanelFileViewport(other, other->preview.return_start_file,
                                          other->preview.return_cursor))
      return FALSE;
  }
  result->return_to_tree = state->return_focus == FOCUS_TREE;
  Preview_Cleanup(ctx);
  return TRUE;
}

BOOL Preview_HandleAction(ViewContext *ctx, YtreeNovaAction action,
                            PreviewTransitionResult *result) {
  BOOL changed = FALSE;
  if (!ctx || !result || !result->directory ||
      !AppStateValidatedDispatchSurface("surface.preview-layer-dispatch"))
    return FALSE;
  action = AppStateValidatedKeyAction(action);
  if (action == ACTION_REFRESH && ctx->preview_mode) {
    Preview_Cleanup(ctx);
    return FALSE;
  }
  if (action == ACTION_VIEW_PREVIEW) {
    if (ctx->preview_mode) {
      changed = ClosePreview(ctx, result);
    } else {
      ViewFocus focus = AppStateResolveActivePanelFocus(ctx);
      if (!AppStateCommitPreviewReturn(ctx, ctx->active, focus))
        return TRUE;
      if (!Preview_InitializeSession(ctx, result->directory)) {
        UI_Message(ctx, "Both panes need a file for dual preview.");
        return TRUE;
      }
      changed = AppStateCommitPreviewMode(ctx, TRUE);
    }
  } else if (action == ACTION_PREVIEW_SPLIT && ctx->preview_mode) {
    BOOL enabling = !ctx->is_split_screen;
    changed = SplitTransition_PreviewSplit(ctx, enabling, &result->directory);
    if (changed && enabling) {
      YtreeNovaPanel *other = ctx->active == ctx->left ? ctx->right : ctx->left;
      ViewFocus return_focus = other->saved_focus;
      int return_width = other->fixed_col_width;
      int return_start = other->start_file;
      int return_cursor = other->file_cursor_pos;
      PanelPreviewState state;
      if (!Preview_PreparePanels(ctx, result->directory)) {
        (void)SplitTransition_PreviewSplit(ctx, FALSE, &result->directory);
        UI_Message(ctx, "Both panes need a file for dual preview.");
        return TRUE;
      }
      state = other->preview;
      state.return_focus = return_focus;
      state.saved_fixed_width = return_width;
      state.return_start_file = return_start;
      state.return_cursor = return_cursor;
      snprintf(state.return_target, sizeof(state.return_target), "%s", state.target);
      (void)AppStateCommitPanelPreview(other, &state);
    }
    if (changed)
      (void)AppStateCommitPreviewComposition(ctx, enabling, ctx->preview_side_by_side);
  } else if (action == ACTION_PREVIEW_FOCUS && ctx->preview_mode && ctx->is_split_screen) {
    changed = SplitTransition_PreviewFocus(ctx, &result->directory);
    result->switched_panel = changed;
    if (changed) {
      char path[PATH_LENGTH + 1] = "";
      int mode = ctx->active->vol->vol_stats.log_mode;

      /* The preview handoff stays in FileWindow, bypassing its watch setup. */
      if (mode == DISK_MODE || mode == USER_MODE)
        GetPath(result->directory, path);
      Watcher_SetDir(ctx, path);
    }
  } else if (action == ACTION_PREVIEW_ORIENTATION && ctx->preview_mode && ctx->is_split_screen) {
    changed = AppStateCommitPreviewComposition(ctx, ctx->preview_split_last,
                                               !ctx->preview_side_by_side);
  } else if (action == ACTION_PREVIEW_CLOSE_LAST && ctx->preview_mode) {
    if (ctx->is_split_screen && ctx->preview_split_last) {
      changed = SplitTransition_PreviewSplit(ctx, FALSE, &result->directory);
      if (changed)
        (void)AppStateCommitPreviewComposition(ctx, FALSE, ctx->preview_side_by_side);
    } else {
      changed = ClosePreview(ctx, result);
    }
  } else {
    return FALSE;
  }
  if (changed) {
    if (ctx->preview_mode && !ctx->is_split_screen)
      Preview_InvalidatePanel(ctx->active == ctx->left ? ctx->right : ctx->left);
    ReCreateWindows(ctx);
    (void)AppStateSyncActiveWindowHandles(ctx);
    FileNav_RereadWindowSize(ctx, result->directory);
    RefreshView(ctx, result->directory);
  }
  return TRUE;
}

BOOL Preview_InitializeFileWindow(ViewContext *ctx, DirEntry *directory) {
  int width;
  if (!Preview_InitializeSession(ctx, directory)) {
    (void)AppStateCommitPreviewMode(ctx, FALSE);
    return FALSE;
  }
  ReCreateWindows(ctx);
  width = MAXIMUM(1, ctx->layout.big_file_win_width - 2);
  if (!AppStateCommitFixedColumnWidth(ctx, width))
    return FALSE;
  FileNav_RereadWindowSize(ctx, directory);
  RefreshView(ctx, directory);
  Preview_RenderPanel(ctx, ctx->active);
  return TRUE;
}
