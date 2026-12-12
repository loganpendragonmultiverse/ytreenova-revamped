/***************************************************************************
 *
 * src/ui/dialog.c
 * Centralized Dialog Manager and Window Stack
 *
 ***************************************************************************/

#include "ytnova_dialog.h"
#include "ytnova_ui.h"
#include "ytnova_cmd.h"

static DialogCtx dialog_stack[MAX_DIALOG_STACK];
static int dialog_count = 0;

void UI_Dialog_Init(void) { dialog_count = 0; }

/* Shadow strips live only in the pending screen. They never change the
 * windows beneath a dialog and disappear when that stack is restaged. */
static void StageShadowStrip(int top, int left, int height, int width) {
  WINDOW *strip;
  chtype attr = A_DIM;

  if (left < 0 || top < 0 || left >= COLS || top >= LINES || height < 1 || width < 1)
    return;
  if (height > LINES - top)
    height = LINES - top;
  if (width > COLS - left)
    width = COLS - left;
  strip = newwin(height, width, top, left);
  if (!strip)
    return;
#ifdef COLOR_SUPPORT
  if (has_colors())
    attr |= COLOR_PAIR(UI_ROLE_DISABLED);
#endif
  leaveok(strip, TRUE);
  wbkgdset(strip, ' ' | attr);
  werase(strip);
  wnoutrefresh(strip);
  delwin(strip);
}

void UI_Dialog_StageShadow(const WINDOW *win) {
  int y, x, height, width;

  if (!win)
    return;
  getbegyx(win, y, x);
  getmaxyx(win, height, width);
  if (width < 2)
    return;
  StageShadowStrip(y + 1, x + width, height - 1, 2);
  StageShadowStrip(y + height, x + 2, 1, width);
}

int UI_Dialog_Push(WINDOW *win, UITier tier) {
  if (dialog_count >= MAX_DIALOG_STACK) {
    return -1; /* Stack full */
  }
  if (tier == UI_TIER_MODAL)
    UI_Dialog_StageShadow(win);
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

void UI_ModalCommands(const ViewContext *ctx, ModalCommandContext context,
                      const UICommandStripCommand *defaults,
                      UICommandStripCommand *commands, size_t count) {
  for (size_t i = 0; i < count; ++i) {
    const CommandPresentationOverride *entry = ModalCommand(ctx, context, i);
    commands[i] = defaults[i];
    if (entry && entry->label[0]) {
      commands[i].layout = UI_COMMAND_LAYOUT_KEY_PREFIX;
      commands[i].label = entry->label;
      commands[i].primary_key = entry->shown;
      commands[i].translation_context = NULL;
    }
  }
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
  for (int i = 0; i < dialog_count; i++) {
    if (dialog_stack[i].tier == UI_TIER_MODAL)
      UI_Dialog_StageShadow(dialog_stack[i].win);
    StageWindow(dialog_stack[i].win);
  }
}

void UI_Dialog_RefreshAll(ViewContext *ctx) {
  if (!ctx || !ctx->ctx_border_window) {
    StageWindow(stdscr);
  } else {
    StageWindow(ctx->ctx_border_window);
    StageWindow(ctx->ctx_path_window);
    StageWindow(ctx->ctx_time_window);
    if (ctx->preview_mode) {
      if (ctx->is_split_screen) {
        YtreeNovaPanel *peer = ctx->active == ctx->left ? ctx->right : ctx->left;
        if (peer) {
          StageWindow(peer->pan_file_window);
          StageWindow(peer->pan_preview_window);
        }
      }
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
  /* Invalidate terminal cells previously covered by the modal and shadow. */
  if (ctx && ctx->ctx_border_window)
    redrawwin(ctx->ctx_border_window);
  UI_Dialog_RefreshAll(ctx);
  doupdate();
}

void UI_Dialog_CloseNoRefresh(WINDOW *win) {
  if (!win)
    return;
  UI_Dialog_Pop(win);
  delwin(win);
}
