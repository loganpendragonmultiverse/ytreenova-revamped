/***************************************************************************
 *
 * src/ui/error.c
 * Output of error messages
 *
 ***************************************************************************/

#include "ytnova_appstate_message.h"
#include "ytnova_appstate_focus.h"
#include "ytnova_appstate_render.h"
#include "ytnova_i18n.h"
#include "ytnova_ui.h"
#include "ytnova_dialog.h"

#include <stdarg.h>
#include <ctype.h>

typedef enum ModalSeverity {
  MODAL_SEVERITY_INFO = 0,
  MODAL_SEVERITY_WARNING,
  MODAL_SEVERITY_ERROR
} ModalSeverity;

enum {
  MODAL_MIN_WIDTH = 8,
  MODAL_MIN_HEIGHT = 7,
  MODAL_MAX_WIDTH = 72,
  MODAL_MAX_HEIGHT = 14
};

static short ModalSeverityColorPair(ModalSeverity severity);
static void MapModalWindow(ViewContext *ctx, const char *header,
                           const char *prompt,
                           ModalSeverity severity);
static void UnmapErrorWindow(ViewContext *ctx);
static void PrintCenteredLine(WINDOW *win, int y, const char *text, int attr);
static int GetWrappedChunk(const char *segment, int segment_len, int line_start,
                           int body_width, int *chunk_offset, int *chunk_len);
static int CountWrappedSegmentLines(const char *segment, int segment_len,
                                    int body_width);
static int CountWrappedBodyLines(const char *msg, int body_width);
static void DisplayMessage(WINDOW *win, const char *msg, int attr);
static int PrintMessage(ViewContext *ctx, const char *msg, const char *title,
                        ModalSeverity severity);
static void ClearStatusLineErrorLine(ViewContext *ctx);
static void RestoreStatusLineFooter(ViewContext *ctx);

void UI_Beep(ViewContext *ctx, BOOL critical) {
  (void)ctx;
  (void)critical;
  /* Audible bell behavior is permanently disabled. */
}

void UI_RenderStatusLineError(ViewContext *ctx) {
  if (!ctx || !ctx->ctx_menu_window || !ctx->status_line_error_pending)
    return;

  wmove(ctx->ctx_menu_window, 2, 0);
  wclrtoeol(ctx->ctx_menu_window);
  UI_RenderClippedText(ctx->ctx_menu_window, 2, 0,
                       getmaxx(ctx->ctx_menu_window) - 1, ctx->status_line_error_text,
                       COLOR_PAIR(UI_ROLE_ERROR));
  wnoutrefresh(ctx->ctx_menu_window);
}

void UI_ShowStatusLineError(ViewContext *ctx, const char *fmt, ...) {
  va_list ap;
  char message[PATH_LENGTH + 1];

  if (!ctx || !fmt)
    return;

  va_start(ap, fmt);
  (void)I18n_VFormat(message, sizeof(message), fmt, ap);
  va_end(ap);

  if (!AppStateCommitStatusLineError(ctx, message))
    return;
  UI_RenderStatusLineError(ctx);
  doupdate();
}

void UI_RenderStatusLineNotice(ViewContext *ctx) {
  if (!ctx || !ctx->ctx_menu_window || !ctx->status_line_notice_pending ||
      ctx->status_line_error_pending)
    return;

  wmove(ctx->ctx_menu_window, 2, 0);
  wclrtoeol(ctx->ctx_menu_window);
  UI_RenderClippedText(ctx->ctx_menu_window, 2, 0,
                       getmaxx(ctx->ctx_menu_window) - 1, ctx->status_line_notice_text,
                       COLOR_PAIR(UI_ROLE_INFO));
  wnoutrefresh(ctx->ctx_menu_window);
}

void UI_ShowStatusLineNotice(ViewContext *ctx, const char *fmt, ...) {
  va_list ap;
  char message[PATH_LENGTH + 1];

  if (!ctx || !fmt)
    return;

  va_start(ap, fmt);
  (void)I18n_VFormat(message, sizeof(message), fmt, ap);
  va_end(ap);

  if (!AppStateCommitStatusLineNotice(ctx, message))
    return;
  UI_RenderStatusLineNotice(ctx);
  doupdate();
}

void UI_ClearStatusLineError(ViewContext *ctx) {
  if (!ctx || !ctx->status_line_error_pending)
    return;

  if (!AppStateClearStatusLineError(ctx))
    return;
  ClearStatusLineErrorLine(ctx);
  RestoreStatusLineFooter(ctx);
}

void UI_ClearStatusLineNotice(ViewContext *ctx) {
  if (!ctx || !ctx->status_line_notice_pending)
    return;

  if (!AppStateClearStatusLineNotice(ctx))
    return;
  ClearStatusLineErrorLine(ctx);
  RestoreStatusLineFooter(ctx);
}

int UI_Message(ViewContext *ctx, const char *fmt, ...) {
  char buffer[MESSAGE_LENGTH + 1];
  va_list ap;

  va_start(ap, fmt);
  (void)I18n_VFormat(buffer, sizeof(buffer), fmt, ap);
  va_end(ap);

  if (ctx == NULL || ctx->ctx_error_window == NULL) {
    fprintf(stderr, "%s\n", buffer);
    return 0;
  }

  return PrintMessage(ctx, buffer, _("I N F O"), MODAL_SEVERITY_INFO);
}

int UI_Notice(ViewContext *ctx, const char *fmt, ...) {
  char buffer[MESSAGE_LENGTH + 1];
  va_list ap;

  va_start(ap, fmt);
  (void)I18n_VFormat(buffer, sizeof(buffer), fmt, ap);
  va_end(ap);

  if (ctx == NULL || ctx->ctx_error_window == NULL) {
    fprintf(stderr, "%s\n", buffer);
    return 0;
  }

  MapModalWindow(ctx, _("N O T I C E"), _("PLEASE WAIT"),
                 MODAL_SEVERITY_INFO);
  DisplayMessage(ctx->ctx_error_window, buffer, COLOR_PAIR(UI_ROLE_INFO));
  RefreshWindow(ctx->ctx_error_window);
  doupdate();
  return 0;
}

int UI_Warning(ViewContext *ctx, const char *fmt, ...) {
  char buffer[MESSAGE_LENGTH + 1];
  va_list ap;

  va_start(ap, fmt);
  (void)I18n_VFormat(buffer, sizeof(buffer), fmt, ap);
  va_end(ap);

  if (ctx == NULL || ctx->ctx_error_window == NULL) {
    fprintf(stderr, "%s\n", buffer);
    return 0;
  }

  return PrintMessage(ctx, buffer, _("W A R N I N G"), MODAL_SEVERITY_WARNING);
}

void AboutBox(ViewContext *ctx) {
  static char version[80];

  (void)I18n_Format(version, sizeof(version),
#ifdef WITH_UTF8
                 "ytnova (UTF8) Version %s %s*",
#else
                 "ytnova Version %s %s*",
#endif
                 VERSION, VERSIONDATE);

  (void)PrintMessage(ctx, version, _("ABOUT"), MODAL_SEVERITY_INFO);
}

static void AppendModalMessage(char *dst, size_t dst_size, const char *src) {
  size_t used;

  if (dst == NULL || dst_size == 0)
    return;
  if (src == NULL)
    src = "";

  used = strlen(dst);
  while (used + 1 < dst_size && *src != '\0')
    dst[used++] = *src++;
  dst[used] = '\0';
}

int UI_Error(ViewContext *ctx, const char *module, int line, const char *fmt,
             ...) {
  char msg_buffer[MESSAGE_LENGTH + 1];
  char final_buffer[MESSAGE_LENGTH + 1];
  char line_buffer[32];
  va_list ap;

  va_start(ap, fmt);
  (void)I18n_VFormat(msg_buffer, sizeof(msg_buffer), fmt, ap);
  va_end(ap);

  if (ctx == NULL || ctx->ctx_error_window == NULL) {
    fprintf(stderr, "%s (module=%s line=%d)\n", msg_buffer, module, line);
    return -1;
  }

  final_buffer[0] = '\0';
  AppendModalMessage(final_buffer, sizeof(final_buffer), msg_buffer);
  AppendModalMessage(final_buffer, sizeof(final_buffer),
                     _("*In Module \""));
  AppendModalMessage(final_buffer, sizeof(final_buffer), module);
  AppendModalMessage(final_buffer, sizeof(final_buffer), _("\"*Line "));
  (void)snprintf(line_buffer, sizeof(line_buffer), "%d", line);
  AppendModalMessage(final_buffer, sizeof(final_buffer), line_buffer);
  return PrintMessage(ctx, final_buffer, _("INTERNAL ERROR"),
                      MODAL_SEVERITY_ERROR);
}

static short ModalSeverityColorPair(ModalSeverity severity) {
  switch (severity) {
    case MODAL_SEVERITY_INFO:
      return UI_ROLE_INFO;
    case MODAL_SEVERITY_WARNING:
      return UI_ROLE_WARNING;
    case MODAL_SEVERITY_ERROR:
    default:
      return UI_ROLE_ERROR;
  }
}

static void MapModalWindow(ViewContext *ctx, const char *header,
                           const char *prompt,
                           ModalSeverity severity) {
  WINDOW *win = ctx->ctx_error_window;
  int attr = COLOR_PAIR(ModalSeverityColorPair(severity));
  int width = MINIMUM(MODAL_MAX_WIDTH, COLS - 4);
  int height = MINIMUM(MODAL_MAX_HEIGHT, LINES - 2);

  if (width >= MODAL_MIN_WIDTH && height >= MODAL_MIN_HEIGHT) {
    wresize(win, height, width);
    mvwin(win, (LINES - getmaxy(win)) / 2, (COLS - getmaxx(win)) / 2);
  }
  height = getmaxy(win);
  width = getmaxx(win);
  UI_Dialog_StageShadow(win);
  WbkgdSet(ctx, win, attr);
  werase(win);
  wattrset(win, attr);
  box(win, 0, 0);
  mvwhline(win, height - 3, 1, ACS_HLINE, width - 2);
  mvwaddch(win, height - 3, 0, ACS_LTEE);
  mvwaddch(win, height - 3, width - 1, ACS_RTEE);
  PrintCenteredLine(win, height - 2, prompt, attr);
  PrintCenteredLine(win, 1, header, attr);
}

static void UnmapErrorWindow(ViewContext *ctx) {
  werase(ctx->ctx_error_window);

  /* Restore full UI state after error dialog */
  DirEntry *current = GetSelectedDirEntry(ctx, ctx->active->vol);
  RefreshView(ctx, current);

  doupdate();
}

void UnmapNoticeWindow(ViewContext *ctx) {
  werase(ctx->ctx_error_window);
  touchwin(stdscr);
  doupdate();
}

static void PrintCenteredLine(WINDOW *win, int y, const char *text, int attr) {
  int inner_width = getmaxx(win) - 2;
  int text_width = MINIMUM(inner_width, StrVisualLength(text));
  int x = 1 + (inner_width - text_width) / 2;

  UI_RenderClippedText(win, y, x, inner_width + 1 - x, text, attr);
}

static int GetWrappedChunk(const char *segment, int segment_len, int line_start,
                           int body_width, int *chunk_offset, int *chunk_len) {
  int fitted_bytes, visual_end, wrap_end, next_start;

  while (line_start < segment_len &&
         isspace((unsigned char)segment[line_start]))
    line_start++;

  if (line_start >= segment_len) {
    *chunk_offset = segment_len;
    *chunk_len = 0;
    return segment_len;
  }

  if (StrVisualLength(segment + line_start) <= body_width) {
    *chunk_offset = line_start;
    *chunk_len = segment_len - line_start;
    return segment_len;
  }

  fitted_bytes = VisualPositionToBytePosition(segment + line_start, body_width);
  visual_end = line_start + MAXIMUM(0, MINIMUM(fitted_bytes, segment_len - line_start));
  wrap_end = visual_end;
  while (wrap_end > line_start && !isspace((unsigned char)segment[wrap_end]))
    wrap_end--;

  if (wrap_end == line_start)
    wrap_end = visual_end;

  next_start = wrap_end;
  while (next_start < segment_len &&
         isspace((unsigned char)segment[next_start]))
    next_start++;

  while (wrap_end > line_start && isspace((unsigned char)segment[wrap_end - 1]))
    wrap_end--;

  if (wrap_end <= line_start)
    wrap_end = visual_end;

  *chunk_offset = line_start;
  *chunk_len = wrap_end - line_start;
  return next_start;
}

static int CountWrappedSegmentLines(const char *segment, int segment_len,
                                    int body_width) {
  int line_start, line_count;
  int chunk_offset, chunk_len;

  if (segment_len <= 0)
    return 1;

  line_start = 0;
  line_count = 0;
  while (line_start < segment_len) {
    line_start = GetWrappedChunk(segment, segment_len, line_start, body_width,
                                 &chunk_offset, &chunk_len);
    if (chunk_len <= 0)
      break;
    line_count++;
  }

  if (line_count <= 0)
    return 1;
  return line_count;
}

static int CountWrappedBodyLines(const char *msg, int body_width) {
  int i, segment_len, line_count;
  char segment[MESSAGE_LENGTH + 1];

  line_count = 0;
  segment_len = 0;
  for (i = 0;; i++) {
    if (msg[i] == '*' || msg[i] == '\0') {
      segment[segment_len] = '\0';
      line_count += CountWrappedSegmentLines(segment, segment_len, body_width);
      segment_len = 0;
      if (msg[i] == '\0')
        break;
    } else {
      if (segment_len < MESSAGE_LENGTH)
        segment[segment_len++] = msg[i];
    }
  }

  return line_count;
}

static void DisplayMessage(WINDOW *win, const char *msg, int attr) {
  int y, i, segment_len, line_start, chunk_offset, chunk_len, next_start;
  int body_top, body_bottom, body_rows, body_width;
  int total_lines, rendered_lines;
  BOOL center_body;
  char buffer[MESSAGE_LENGTH + 1];
  char segment[MESSAGE_LENGTH + 1];

  body_top = 2;
  body_bottom = getmaxy(win) - 4;
  body_rows = body_bottom - body_top + 1;
  body_width = getmaxx(win) - 2;

  total_lines = CountWrappedBodyLines(msg, body_width);
  rendered_lines = total_lines;
  if (rendered_lines > body_rows)
    rendered_lines = body_rows;
  y = body_top;
  if (rendered_lines < body_rows)
    y += (body_rows - rendered_lines) >> 1;
  center_body = (total_lines == 1);

  segment_len = 0;
  for (i = 0;; i++) {
    if (msg[i] == '*' || msg[i] == '\0') {
      segment[segment_len] = '\0';
      if (segment_len == 0) {
        if (y > body_bottom)
          break;
        y++;
      } else {
        line_start = 0;
        while (line_start < segment_len) {
          if (y > body_bottom)
            break;
          next_start = GetWrappedChunk(segment, segment_len, line_start,
                                       body_width, &chunk_offset, &chunk_len);
          if (chunk_len <= 0)
            break;
          memcpy(buffer, segment + chunk_offset, chunk_len);
          buffer[chunk_len] = '\0';
          if (center_body)
            PrintCenteredLine(win, y, buffer, attr);
          else
            UI_RenderClippedText(win, y, 1, body_width, buffer, attr);
          y++;
          line_start = next_start;
        }
      }

      if (y > body_bottom || msg[i] == '\0')
        break;
      segment_len = 0;
    } else {
      if (segment_len < MESSAGE_LENGTH)
        segment[segment_len++] = msg[i];
    }
  }
}

static int PrintMessage(ViewContext *ctx, const char *msg, const char *title,
                        ModalSeverity severity) {
  int c;

  for (;;) {
    MapModalWindow(ctx, title, _("PRESS ENTER"), severity);
    DisplayMessage(ctx->ctx_error_window, msg,
                   COLOR_PAIR(ModalSeverityColorPair(severity)));
    RefreshWindow(ctx->ctx_error_window);
    doupdate();
    c = WGetch(ctx, ctx->ctx_error_window);
    if (c != ERR || !ctx->resize_request)
      break;
    (void)AppStateClearResizeRequest(ctx);
    UnmapErrorWindow(ctx);
  }
  UnmapErrorWindow(ctx);
  touchwin(ctx->ctx_dir_window);
  return (c);
}

static void ClearStatusLineErrorLine(ViewContext *ctx) {
  if (!ctx || !ctx->ctx_menu_window)
    return;
  wmove(ctx->ctx_menu_window, 2, 0);
  wclrtoeol(ctx->ctx_menu_window);
}

static void RestoreStatusLineFooter(ViewContext *ctx) {
  const DirEntry *dir_entry = NULL;

  if (!ctx || !ctx->ctx_menu_window)
    return;

  if (ctx->preview_mode) {
    DisplayPreviewHelp(ctx);
    return;
  }

  if (ctx->active)
    dir_entry = GetPanelDirEntry(ctx->active);
  if (AppStateResolveActivePanelFocus(ctx) == FOCUS_TREE)
    DisplayDirHelp(ctx, dir_entry);
  else
    DisplayFileHelp(ctx, dir_entry);
}
