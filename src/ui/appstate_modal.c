#include "ytnova_appstate_modal.h"

#include "ytnova_appstate_actions.h"
#include "ytnova_appstate_panel.h"

BOOL AppStateCommitPreviewMode(ViewContext *ctx, BOOL preview_mode) {
  if (!AppStateValidatedGenerationDomain("target.modal-command.session"))
    return FALSE;
  if (!AppStateValidatedOwnerField("ctx.modal_state"))
    return FALSE;
  if (!ctx)
    return FALSE;

  ctx->preview_mode = preview_mode ? TRUE : FALSE;
  return TRUE;
}

BOOL AppStateCommitPreviewReturn(ViewContext *ctx, YtreeNovaPanel *panel,
                                 ViewFocus focus) {
  if (!AppStateValidatedGenerationDomain("target.modal-command.session"))
    return FALSE;
  if (!AppStateValidatedOwnerField("ctx.modal_state"))
    return FALSE;
  if (!ctx)
    return FALSE;

  ctx->preview_return_panel = panel;
  ctx->preview_return_focus = focus;
  return TRUE;
}

BOOL AppStateCommitPreviewEntryFocus(ViewContext *ctx, ViewFocus focus) {
  if (!AppStateValidatedGenerationDomain("target.modal-command.session"))
    return FALSE;
  if (!AppStateValidatedOwnerField("ctx.modal_state"))
    return FALSE;
  if (!ctx)
    return FALSE;

  ctx->preview_entry_focus = focus;
  return TRUE;
}

BOOL AppStateCommitHistoryViewport(ViewContext *ctx, int disp_begin_pos,
                                   int cursor_pos) {
  if (!AppStateValidatedGenerationDomain("target.modal-command.session"))
    return FALSE;
  if (!AppStateValidatedOwnerField("ctx.modal_state"))
    return FALSE;
  if (!ctx)
    return FALSE;

  ctx->disp_begin_pos = disp_begin_pos;
  ctx->cursor_pos = cursor_pos;
  return TRUE;
}

BOOL AppStateCommitCompletionViewport(ViewContext *ctx, int disp_begin_pos,
                                      int cursor_pos) {
  if (!AppStateValidatedGenerationDomain("target.modal-command.session"))
    return FALSE;
  if (!AppStateValidatedOwnerField("ctx.modal_state"))
    return FALSE;
  if (!ctx)
    return FALSE;

  ctx->tab_disp_begin_pos = disp_begin_pos;
  ctx->tab_cursor_pos = cursor_pos;
  return TRUE;
}

BOOL AppStateCommitPreviewComposition(ViewContext *ctx, BOOL split_last,
                                       BOOL side_by_side) {
  if (!ctx || !AppStateValidatedGenerationDomain("target.modal-command.session") ||
      !AppStateValidatedOwnerField("ctx.modal_state"))
    return FALSE;
  ctx->preview_split_last = split_last;
  ctx->preview_side_by_side = side_by_side;
  return TRUE;
}

BOOL AppStateCommitPanelPreview(YtreeNovaPanel *panel,
                                 const PanelPreviewState *preview) {
  if (!panel || !preview ||
      !AppStateValidatedGenerationDomain("target.modal-command.session") ||
      !AppStateValidatedOwnerField("panel.preview_state"))
    return FALSE;
  BOOL changed = strcmp(panel->preview.target, preview->target) != 0 ||
                 panel->preview.line_offset != preview->line_offset ||
                 panel->preview.column_offset != preview->column_offset ||
                 panel->preview.mode != preview->mode;
  if (changed && !AppStateCommitPanelGeneration(panel))
    return FALSE;
  panel->preview = *preview;
  return TRUE;
}
