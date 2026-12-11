/***************************************************************************
 *
 * src/ui/dialog.c
 * Centralized Dialog Manager and Window Stack
 *
 ***************************************************************************/

#include "ytnova_dialog.h"
#include "ytnova_ui.h"

static DialogCtx dialog_stack[MAX_DIALOG_STACK];
static int dialog_count = 0;

void UI_Dialog_Init(void) { dialog_count = 0; }

int UI_Dialog_Push(WINDOW *win, UITier tier) {
  if (dialog_count >= MAX_DIALOG_STACK) {
    return -1; /* Stack full */
  }
  dialog_stack[dialog_count].win = win;
  dialog_stack[dialog_count].tier = tier;
  dialog_count++;
  return 0;
}

int UI_Dialog_Pop(const WINDOW *win) {
  if (dialog_count <= 0)
    return -1;

  /* Typically we pop the top, but we allow specifying the win to be safe */
  if (dialog_stack[dialog_count - 1].win == win) {
    dialog_count--;
    return 0;
  }

  /* Find it and remove */
  int i, found = -1;
  for (i = 0; i < dialog_count; i++) {
    if (dialog_stack[i].win == win) {
      found = i;
      break;
    }
  }

  if (found != -1) {
    for (i = found; i < dialog_count - 1; i++) {
      dialog_stack[i] = dialog_stack[i + 1];
    }
    dialog_count--;
    return 0;
  }
  return -1;
}

static void StageWindow(WINDOW *window) {
  if (window) {
    touchwin(window);
    wnoutrefresh(window);
  }
}

static void StagePanel(const YtreeNovaPanel *panel) {
  if (!panel)
    return;

  BOOL big = panel->saved_focus == FOCUS_FILE && panel->saved_big_file_view;
  if (!big)
    StageWindow(panel->pan_dir_window);
  StageWindow(big ? panel->pan_big_file_window : panel->pan_file_window);
}

void UI_Dialog_StageStack(void) {
  for (int i = 0; i < dialog_count; i++)
    StageWindow(dialog_stack[i].win);
}

void UI_Dialog_RefreshAll(ViewContext *ctx) {
  if (!ctx || !ctx->ctx_border_window) {
    StageWindow(stdscr);
  } else {
    StageWindow(ctx->ctx_border_window);
    StageWindow(ctx->ctx_path_window);
    StageWindow(ctx->ctx_time_window);
    if (ctx->preview_mode) {
      StageWindow(ctx->ctx_file_window);
      StageWindow(ctx->ctx_preview_window);
    } else {
      StagePanel(ctx->active);
      if (ctx->is_split_screen)
        StagePanel(ctx->active == ctx->left ? ctx->right : ctx->left);
    }
    if (!ctx->preview_mode)
      StageWindow(ctx->ctx_menu_window);
  }
  UI_Dialog_StageStack();
}

void UI_Dialog_Close(ViewContext *ctx, WINDOW *win) {
  if (!win)
    return;
  UI_Dialog_Pop(win);
  delwin(win);
  /* Flicker free redraw */
  UI_Dialog_RefreshAll(ctx);
  doupdate();
}

void UI_Dialog_CloseNoRefresh(WINDOW *win) {
  if (!win)
    return;
  UI_Dialog_Pop(win);
  delwin(win);
}
