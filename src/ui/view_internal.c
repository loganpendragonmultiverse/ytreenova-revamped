/***************************************************************************
 *
 * src/ui/view_internal.c
 * Internal Hex/Text Viewer implementation
 *
 ***************************************************************************/

#include "ytnova_appstate_render.h"
#include "ytnova_cmd.h"
#include "ytnova_ui.h"
#include <errno.h>
#include <sys/stat.h>
#include <unistd.h>

typedef struct MODIF {
  long pos;
  unsigned char old_char;
  unsigned char new_char;
  struct MODIF *next;
} CHANGES;

enum {
  VIEWER_MIN_ROWS = 7,
  VIEWER_MIN_COLUMNS = 20,
  VIEWER_HEADER_PADDING = sizeof("File: ")
};

static CHANGES *changes;
static int cursor_pos_x;
static int cursor_pos_y;

static long current_line;
static int fd, fd2;
static struct stat fdstat;

#define CURSOR_CALC_X                                                          \
  (10 + (((cursor_pos_x / 2) < (ctx->viewer.bytes / 2)) ? 2 : 3) +             \
   (cursor_pos_x) + (cursor_pos_x / 2))
#define CURSOR_POS_X                                                           \
  ((ctx->viewer.inhex)                                                         \
       ? CURSOR_CALC_X                                                         \
       : (ctx->viewer.wcols - ctx->viewer.bytes + cursor_pos_x))
#define C_POSX (((cursor_pos_x % 2) != 1) ? cursor_pos_x : (cursor_pos_x - 1))
#define CURSOR_POSX ((ctx->viewer.inhex) ? (C_POSX / 2) : cursor_pos_x)
#define CANTX(x) ((ctx->viewer.inhex) ? (x * 2) : x)
#define THECOLOR COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT)

static const UICommandStripCommand view_edit_prompt_commands[] = {
    {UI_COMMAND_LAYOUT_MNEMONIC, NP_("viewer.commands", "Quit"), "Q", NULL,
     "viewer.commands"},
    {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("viewer.commands", "redraw"), "^L",
     NULL, "viewer.commands"},
    {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("viewer.commands", "change edit mode"),
     "<TAB>", NULL, "viewer.commands"}};
static const UICommandStripCommand view_readonly_prompt_commands[] = {
    {UI_COMMAND_LAYOUT_MNEMONIC, NP_("viewer.commands", "Quit"), "Q", NULL,
     "viewer.commands"},
    {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("viewer.commands", "redraw"), "^L",
     NULL, "viewer.commands"},
    {UI_COMMAND_LAYOUT_MNEMONIC, NP_("viewer.commands", "Edit hex"), "E", NULL,
     "viewer.commands"}};
static const UICommandStripCommand view_navigation_commands[] = {
    {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("viewer.commands", "page"), "NEXT",
     "RIGHT", "viewer.commands"},
    {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("viewer.commands", "of line"), "HOME",
     "END", "viewer.commands"},
    {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("viewer.commands", "line"), "DOWN",
     "UP", "viewer.commands"}};

static void hex_edit(ViewContext *ctx, char *file_path,
                     ViewerGeometry *geom);
static void printhexline(const ViewContext *ctx, WINDOW *win, char *line,
                         char *buf, int r, long offset);
static int append_bounded(char *dst, size_t dst_size, const char *src);
static void update_line(ViewContext *ctx, WINDOW *win, long line);
static void scroll_down(ViewContext *ctx, WINDOW *win);
static void scroll_up(ViewContext *ctx, WINDOW *win);
static void update_all_lines(ViewContext *ctx, WINDOW *win, int l);
static void Change2Edit(const ViewContext *ctx, const ViewerGeometry *geom,
                        const char *file_path);
static void Change2View(const ViewContext *ctx, const ViewerGeometry *geom,
                        const char *file_path);

static unsigned char hexval(unsigned char v);
static void change_char(ViewContext *ctx, int ch);
static void move_right(ViewContext *ctx, WINDOW *win);


static int append_bounded(char *dst, size_t dst_size, const char *src) {
  size_t used;
  size_t src_len;

  if (dst_size == 0)
    return -1;

  used = strlen(dst);
  if (used >= dst_size)
    return -1;

  src_len = strlen(src);
  if (src_len >= (dst_size - used)) {
    size_t copy_len = dst_size - used - 1;
    if (copy_len > 0)
      memcpy(dst + used, src, copy_len);
    dst[dst_size - 1] = '\0';
    return -1;
  }

  memcpy(dst + used, src, src_len + 1);
  return 0;
}

static void printhexline(const ViewContext *ctx, WINDOW *win, char *line,
                         char *buf, int r, long offset) {
  char aux[5];
  int line_overflow = 0;

  if (r <= 0) {
    wclrtoeol(win);
    return;
  }
  if (ctx->viewer.hexoffset) {
    snprintf(line, ctx->viewer.wcols, "%010lX  ", offset);
  } else {
    snprintf(line, ctx->viewer.wcols, "%010ld  ", offset);
  }
  for (int i = 1; i <= r; i++) {
    if ((i == (ctx->viewer.bytes / 2)) || (i == ctx->viewer.bytes))
      snprintf(aux, sizeof(aux), "%02X  ", (unsigned char)buf[i - 1]);
    else
      snprintf(aux, sizeof(aux), "%02X ", (unsigned char)buf[i - 1]);
    if (!line_overflow &&
        append_bounded(line, (size_t)ctx->viewer.wcols, aux) != 0) {
      line_overflow = 1;
    }
  }
  for (int i = r + 1; i <= ctx->viewer.bytes; i++) {
    const char *padding;

    buf[i - 1] = ' ';
    if ((i == (ctx->viewer.bytes / 2)) || (i == ctx->viewer.bytes))
      padding = "    ";
    else
      padding = "   ";
    if (!line_overflow &&
        append_bounded(line, (size_t)ctx->viewer.wcols, padding) != 0) {
      line_overflow = 1;
    }
  }
  /*    strcat(line, " ");*/
  if (!line_overflow)
    (void)append_bounded(line, (size_t)ctx->viewer.wcols, " ");
  for (int i = 0; i < ctx->viewer.wcols - ctx->viewer.bytes; i++)
    waddch(win, line[i] | THECOLOR);
  for (int i = 0; i < ctx->viewer.bytes; i++)
    isprint((unsigned char)buf[i]) ? waddch(win, buf[i] | THECOLOR)
                    : waddch(win, ACS_BLOCK | COLOR_PAIR(UI_ROLE_SELECTION));
  return;
}

static void update_line(ViewContext *ctx, WINDOW *win, long line) {
  int r;
  char *buf;
  char *line_string;

  line_string = (char *)xmalloc(ctx->viewer.wcols);
  memset(line_string, ' ', ctx->viewer.wcols);
  line_string[0] = '\0';
  buf = (char *)xmalloc(ctx->viewer.bytes);
  memset(buf, ' ', ctx->viewer.bytes);
  if (lseek(fd, (line - 1) * ctx->viewer.bytes, SEEK_SET) == -1) {
    char msg[50];
    snprintf(msg, sizeof(msg), "File seek failed for line: %ld: %s ", line,
             strerror(errno));
    UI_Error(ctx, __FILE__, __LINE__, "%s", msg);
    fflush(stdout);
    free(line_string);
    free(buf);
    return;
  }
  r = read(fd, buf, ctx->viewer.bytes);
  printhexline(ctx, win, line_string, buf, r, (line - 1) * (ctx->viewer.bytes));
  free(line_string);
  free(buf);
}

static void scroll_down(ViewContext *ctx, WINDOW *win) {
  scrollok(win, TRUE);
  wscrl(win, 1);
  scrollok(win, FALSE);
  wmove(win, ctx->viewer.wlines - 1, 0);
  update_line(ctx, win, current_line + ctx->viewer.wlines - 1);
  wnoutrefresh(win);
  doupdate();
}

static void scroll_up(ViewContext *ctx, WINDOW *win) {
  scrollok(win, TRUE);
  wscrl(win, -1);
  scrollok(win, FALSE);
  wmove(win, 0, 0);
  update_line(ctx, win, current_line);
  wnoutrefresh(win);
  doupdate();
}

static void update_all_lines(ViewContext *ctx, WINDOW *win, int l) {
  long i;

  for (i = current_line; i < current_line + ctx->viewer.wlines && i <= current_line + l; i++) {
    wmove(win, i - current_line, 0);
    update_line(ctx, win, i);
  }
  wnoutrefresh(win);
  doupdate();
}

static void Change2Edit(const ViewContext *ctx, const ViewerGeometry *geom,
                        const char *file_path) {
  int i;
  char str[PATH_LENGTH + 1];

  wmove(stdscr, geom->header_y, 0);
  wclrtoeol(stdscr);

  for (i = geom->message_y; i <= geom->status_y; i++) {
    wmove(stdscr, i, 0);
    wclrtoeol(stdscr);
  }

  doupdate();

  Print(stdscr, geom->header_y, 0, "File: ", UI_ROLE_STATIC_TEXT);
  Print(stdscr, geom->header_y, 6,
        UI_PathTail(str, sizeof(str), file_path, geom->width - VIEWER_HEADER_PADDING), UI_ROLE_DYNAMIC_TEXT);
  Print(stdscr, geom->message_y, 0, "(Edit file in hexadecimal mode)",
        UI_ROLE_STATIC_TEXT);
  wclrtoeol(stdscr);
  UI_RenderAdaptiveCommandStrip(
      stdscr, geom->prompt_y, 0, view_edit_prompt_commands,
      sizeof(view_edit_prompt_commands) / sizeof(view_edit_prompt_commands[0]),
      UI_ROLE_STATIC_TEXT, UI_ROLE_KEYBIND);
  wclrtoeol(stdscr);
  UI_RenderAdaptiveCommandStrip(
      stdscr, geom->status_y, 0, view_navigation_commands,
      sizeof(view_navigation_commands) / sizeof(view_navigation_commands[0]),
      UI_ROLE_STATIC_TEXT, UI_ROLE_KEYBIND);
  wclrtoeol(stdscr);
  wnoutrefresh(stdscr);
  doupdate();
  return;
}

static void Change2View(const ViewContext *ctx, const ViewerGeometry *geom,
                        const char *file_path) {
  int i;
  char str[PATH_LENGTH + 1];

  wmove(stdscr, geom->header_y, 0);
  wclrtoeol(stdscr);
  for (i = geom->message_y; i <= geom->status_y; i++) {
    wmove(stdscr, i, 0);
    wclrtoeol(stdscr);
  }
  doupdate();

  Print(stdscr, geom->header_y, 0, "File: ", UI_ROLE_STATIC_TEXT);
  Print(stdscr, geom->header_y, 6,
        UI_PathTail(str, sizeof(str), file_path, geom->width - VIEWER_HEADER_PADDING), UI_ROLE_DYNAMIC_TEXT);
  Print(stdscr, geom->message_y, 0, "View file in hexadecimal mode",
        UI_ROLE_STATIC_TEXT);
  wclrtoeol(stdscr);
  UI_RenderAdaptiveCommandStrip(
      stdscr, geom->prompt_y, 0, view_readonly_prompt_commands,
      sizeof(view_readonly_prompt_commands) /
          sizeof(view_readonly_prompt_commands[0]),
      UI_ROLE_STATIC_TEXT, UI_ROLE_KEYBIND);
  wclrtoeol(stdscr);
  UI_RenderAdaptiveCommandStrip(
      stdscr, geom->status_y, 0, view_navigation_commands,
      sizeof(view_navigation_commands) / sizeof(view_navigation_commands[0]),
      UI_ROLE_STATIC_TEXT, UI_ROLE_KEYBIND);
  wclrtoeol(stdscr);
  wnoutrefresh(stdscr);
  return;
}

void UI_CloseViewerFrame(ViewContext *ctx) {
  if (ctx->viewer.view)
    delwin(ctx->viewer.view);
  if (ctx->viewer.border)
    delwin(ctx->viewer.border);
  ctx->viewer.view = NULL;
  ctx->viewer.border = NULL;
}

BOOL UI_OpenViewerFrame(ViewContext *ctx, ViewerGeometry *geom) {
  WINDOW *frame;
  WINDOW *body;
  int rows, frame_width;

  /* Both viewers temporarily own the whole screen. Pane dimensions may
   * still describe the pre-resize layout until the file controller resumes. */
  getmaxyx(stdscr, rows, frame_width);
  if (rows < VIEWER_MIN_ROWS || frame_width < VIEWER_MIN_COLUMNS)
    return FALSE;
  geom->header_y = 0;
  geom->message_y = rows - 3;
  geom->prompt_y = rows - 2;
  geom->status_y = rows - 1;
  geom->start_y = geom->header_y + 1;
  geom->start_x = 0;
  geom->height = geom->message_y - geom->start_y;
  geom->width = frame_width;

  frame = newwin(geom->height, frame_width, geom->start_y, geom->start_x);
  if (!frame)
    return FALSE;
  body = newwin(geom->height - 2, frame_width - 2, geom->start_y + 1, 1);
  if (!body) {
    delwin(frame);
    return FALSE;
  }
  UI_CloseViewerFrame(ctx);
  ctx->viewer.border = frame;
  ctx->viewer.view = body;
  ctx->viewer.wlines = geom->height - 2;
  ctx->viewer.wcols = frame_width - 2;
  keypad(body, TRUE);
  scrollok(body, FALSE);
  leaveok(body, FALSE);
  WbkgdSet(ctx, body, COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT));
  WbkgdSet(ctx, frame, COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT));
  werase(body);
  werase(frame);
  return TRUE;
}

static BOOL SetupViewWindow(ViewContext *ctx, const char *file_path,
                            ViewerGeometry *geom) {
  if (!UI_OpenViewerFrame(ctx, geom))
    return FALSE;
  ctx->viewer.bytes = (ctx->viewer.wcols - 13) / 4;
  if (ctx->viewer.inedit)
    Change2Edit(ctx, geom, file_path);
  else
    Change2View(ctx, geom, file_path);
#ifdef COLOR_SUPPORT
  wattron(ctx->viewer.border, COLOR_PAIR(UI_VIEWER_FRAME_PAIR));
#endif
  box(ctx->viewer.border, 0, 0);
#ifdef COLOR_SUPPORT
  wattroff(ctx->viewer.border, COLOR_PAIR(UI_VIEWER_FRAME_PAIR));
#endif
  RefreshWindow(ctx->viewer.border);
  return TRUE;
}

static unsigned char hexval(unsigned char v) {
  if (v >= 'a' && v <= 'f')
    v = v - 'a' + 10;
  else if (v >= '0' && v <= '9')
    v = v - '0';
  return v;
}

static void change_char(ViewContext *ctx, int ch) {
  CHANGES *cambio = NULL;
  char pp = 0;
  char msg[50];

  cambio = malloc(sizeof(struct MODIF));
  if (cambio == NULL) {
    UI_Error(ctx, __FILE__, __LINE__, "Malloc failed*ABORT");
    exit(1);
  }
  cambio->pos =
      ((cursor_pos_y + current_line - 1) * ctx->viewer.bytes) + CURSOR_POSX;
  if (lseek(fd, cambio->pos, SEEK_SET) == -1) {
    snprintf(msg, sizeof(msg), "File seek failed: %s ", strerror(errno));
    UI_Error(ctx, __FILE__, __LINE__, "%s", msg);
    fflush(stdout);
    free(cambio);
    return;
  }

  if ((read(fd, &cambio->old_char, 1) == 1)) {
    if (lseek(fd, cambio->pos, SEEK_SET) != -1) {
      if (ctx->viewer.inhex) {

        switch (ch) {

        case '0':
        case '1':
        case '2':
        case '3':
        case '4':
        case '5':
        case '6':
        case '7':
        case '8':
        case '9':
        case 'a':
        case 'b':
        case 'c':
        case 'd':
        case 'e':
        case 'f':
        case 'A':
        case 'B':
        case 'C':
        case 'D':
        case 'E':
        case 'F':

          if ((cursor_pos_x % 2) == 1)
            pp = (cambio->old_char & 0xF0) | (hexval(ch));
          else
            pp = (cambio->old_char & 0x0F) | (hexval(ch) << 4);
          touchwin(ctx->viewer.view);
          break;

        default:
          if (strtol((GetProfileValue)(ctx, "AUDIBLEERROR"), NULL, 0) != 0)
            UI_Beep(ctx, FALSE);
          touchwin(ctx->viewer.view);
          free(cambio);
          return;
          break;
        }
      } else {
        pp = ch;
      }

      if (write(fd, &pp, 1) != 1) {
        snprintf(msg, sizeof(msg), "Write to file failed: %s ",
                 strerror(errno));
        UI_Error(ctx, __FILE__, __LINE__, "%s", msg);
        fflush(stdout);
        free(cambio);
        return;
      }
      cambio->new_char = pp;
      cambio->next = changes;
      changes = cambio;
    } else {
      snprintf(msg, sizeof(msg), "File seek failed: %s ", strerror(errno));
      UI_Error(ctx, __FILE__, __LINE__, "%s", msg);
      fflush(stdout);
      free(cambio);
      return;
    }
  } else {
    snprintf(msg, sizeof(msg), "Read from file failed: %s ", strerror(errno));
    UI_Error(ctx, __FILE__, __LINE__, "%s", msg);
    fflush(stdout);
    free(cambio);
    return;
  }
  return;
}

static void move_right(ViewContext *ctx, WINDOW *win) {
  fstat(fd, &fdstat);
  cursor_pos_x++;
  if (fdstat.st_size >
      ((cursor_pos_y + current_line - 1) * ctx->viewer.bytes + CURSOR_POSX)) {
    cursor_pos_x--;
    if (cursor_pos_x < CANTX(ctx->viewer.bytes) - 1) {
      cursor_pos_x += 1;
      wmove(win, cursor_pos_y, CURSOR_POS_X);
    } else {
      if (fdstat.st_size >=
          ((current_line + cursor_pos_y) * ctx->viewer.bytes)) {
        if (cursor_pos_y < ctx->viewer.wlines - 1) {
          cursor_pos_y++;
          cursor_pos_x = 0;
          wmove(win, cursor_pos_y, CURSOR_POS_X);
        } else {
          current_line++;
          scroll_down(ctx, win);
          cursor_pos_x = 0;
          wmove(win, cursor_pos_y, CURSOR_POS_X);
        }
      } else {
      }
    }
  } else {
    cursor_pos_x--;
  }
  return;
}

static BOOL DoResize(ViewContext *ctx, char *file_path, ViewerGeometry *geom) {
  /* Anchor the first visible byte when reading and the actual nibble when
   * editing. Reposition arithmetically even for very large file offsets. */
  long offset = (current_line - 1) * ctx->viewer.bytes;
  int nibble = cursor_pos_x % 2;

  if (ctx->viewer.inedit)
    offset += cursor_pos_y * ctx->viewer.bytes + CURSOR_POSX;
  ctx->viewer.resize_done = TRUE;
  if (!SetupViewWindow(ctx, file_path, geom))
    return FALSE;
  current_line = 1 + offset / ctx->viewer.bytes;
  if (ctx->viewer.inedit) {
    int column = (int)(offset % ctx->viewer.bytes);
    cursor_pos_x = ctx->viewer.inhex ? 2 * column + nibble : column;
    if (cursor_pos_y >= ctx->viewer.wlines)
      cursor_pos_y = ctx->viewer.wlines - 1;
    if (cursor_pos_y >= current_line)
      cursor_pos_y = (int)(current_line - 1);
    current_line -= cursor_pos_y;
  }
  update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines - 1);
  if (ctx->viewer.inedit)
    wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
  wnoutrefresh(ctx->viewer.view);
  doupdate();
  return TRUE;
}

static void MoveHexCursorDown(ViewContext *ctx) {
  off_t next = (cursor_pos_y + current_line) * ctx->viewer.bytes;

  if (fstat(fd, &fdstat) || next >= fdstat.st_size)
    return;
  if (next + CURSOR_POSX >= fdstat.st_size) {
    int last_column = (int)(fdstat.st_size - next - 1);
    cursor_pos_x = CANTX(last_column);
  }
  if (cursor_pos_y < ctx->viewer.wlines - 1)
    ++cursor_pos_y;
  else {
    ++current_line;
    scroll_down(ctx, ctx->viewer.view);
  }
  wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
  wnoutrefresh(ctx->viewer.view);
}

static void hex_edit(ViewContext *ctx, char *file_path,
                     ViewerGeometry *geom) {
  int ch;
  char msg[50];

  BOOL QUIT = FALSE;

  cursor_pos_x = cursor_pos_y = 0;
  fd2 = fd;
  fd = open(file_path, O_RDWR);
  if (fd == -1) {
    snprintf(msg, sizeof(msg), "File open failed: %s ", strerror(errno));
    UI_Error(ctx, __FILE__, __LINE__, "%s", msg);
    touchwin(ctx->viewer.view);
    fd = fd2;
    return;
  }
  ctx->viewer.inedit = TRUE;
  update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines - 1);
  leaveok(ctx->viewer.view, FALSE);
  curs_set(1);
  wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
  wnoutrefresh(ctx->viewer.view);

  while (!QUIT) {

    doupdate();
    ch = (ctx->resize_request) ? -1 : Getch(ctx);

    ch = NormalizeViKey(ctx, ch);
    if (ctx->resize_request) {
      if (!DoResize(ctx, file_path, geom))
        break;
      (void)AppStateClearResizeRequest(ctx);
      continue;
    }

    switch (ch) {

#ifdef KEY_RESIZE

    case KEY_RESIZE:
      (void)AppStateMarkResizeRequest(ctx);
      break;
#endif
    case ESC:
      QUIT = TRUE;
      break;

    case KEY_DOWN:
      MoveHexCursorDown(ctx);
      break;
    case KEY_UP: /*ScroollUp();*/
      if (cursor_pos_y > 0) {
        wmove(ctx->viewer.view, --cursor_pos_y, CURSOR_POS_X);
        wnoutrefresh(ctx->viewer.view);
      } else if (current_line > 1) {
        current_line--;
        scroll_up(ctx, ctx->viewer.view);
        wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
        wnoutrefresh(ctx->viewer.view);
      }
      break;
    case KEY_LEFT: /* move 1 char left */
      if (cursor_pos_x > 0) {
        cursor_pos_x -= 1;
        wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      } else if (cursor_pos_y > 0) {
        /*cursor_pos_x=ultimo_caracter;*/
        cursor_pos_x = CANTX(ctx->viewer.bytes) - 1;
        wmove(ctx->viewer.view, --cursor_pos_y, CURSOR_POS_X);
      } else if (current_line > 1) {
        current_line--;
        scroll_up(ctx, ctx->viewer.view);
        cursor_pos_x = CANTX(ctx->viewer.bytes) - 1;
        wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      }
      wnoutrefresh(ctx->viewer.view);
      break;
    case KEY_PPAGE: /*ScrollPageDown();*/
      if (current_line > ctx->viewer.wlines)
        current_line -= ctx->viewer.wlines;
      else if (current_line > 1)
        current_line = 1;
      update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines);
      wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      wnoutrefresh(ctx->viewer.view);
      break;
    case KEY_RIGHT:
      move_right(ctx, ctx->viewer.view);
      wnoutrefresh(ctx->viewer.view);
      break;
    case KEY_NPAGE: /*ScroollPageUp();*/
      fstat(fd, &fdstat);
      if (fdstat.st_size >
          ((current_line - 1 + ctx->viewer.wlines + cursor_pos_y) *
           ctx->viewer.bytes) +
              CURSOR_POSX) {
        current_line += ctx->viewer.wlines;
      } else {
        int n;
        n = fdstat.st_size / ctx->viewer.bytes; /* numer of full lines */
        if (fdstat.st_size % ctx->viewer.bytes) {
          n++; /* plus 1 not fully used line */
        }
        if (current_line != n) {
          current_line = n;
          cursor_pos_y = 0;
          for (cursor_pos_x = 0;
               (CURSOR_POSX + 1) < (fdstat.st_size % ctx->viewer.bytes);
               cursor_pos_x++)
            ;
        }
      }
      update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines);
      wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      wnoutrefresh(ctx->viewer.view);
      break;
    case KEY_HOME:
      if (CURSOR_POSX > 0) {
        cursor_pos_x = 0;
        wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      }
      wnoutrefresh(ctx->viewer.view);
      break;
    case KEY_END:
      fstat(fd, &fdstat);
      if (((cursor_pos_y + current_line) * ctx->viewer.bytes) >
          fdstat.st_size) {
        cursor_pos_x = CANTX(fdstat.st_size % ctx->viewer.bytes) - 1;
      } else {
        cursor_pos_x = CANTX(ctx->viewer.bytes) - 1;
      }
      wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      wnoutrefresh(ctx->viewer.view);
      break;
    case '\t':
      /* move cursor to the the other part of the window*/
      if (ctx->viewer.inhex) {
        ctx->viewer.inhex = FALSE;
        cursor_pos_x = cursor_pos_x / 2;
      } else {
        ctx->viewer.inhex = TRUE;
        cursor_pos_x = cursor_pos_x * 2;
      }
      wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      wnoutrefresh(ctx->viewer.view);
      break;
    case 'L' & 0x1f:
      clearok(stdscr, TRUE);
      RefreshWindow(stdscr);
      break;

    case 'q':
    case 'Q':
      if (ctx->viewer.inhex) {
        QUIT = TRUE;
        break;
      }
      /* fallthrough */
    default:
      if (ch != ERR) {
        change_char(ctx, ch);
        wmove(ctx->viewer.view, cursor_pos_y, 0);
        update_line(ctx, ctx->viewer.view, current_line + cursor_pos_y);
        move_right(ctx, ctx->viewer.view);
      }
      wmove(ctx->viewer.view, cursor_pos_y, CURSOR_POS_X);
      wnoutrefresh(ctx->viewer.view);
      break;
    }
  }
  curs_set(0);
  close(fd);
  fd = fd2;
  ctx->viewer.inedit = FALSE;
  return;
}

int InternalView(ViewContext *ctx, char *file_path) {
  ViewerGeometry frame;
  ViewerGeometry *geometry = &frame;
  int ch;
  BOOL QUIT = FALSE;
  int result = VIEW_EXIT;

  ctx->viewer.hexoffset =
      (!strcmp((GetProfileValue)(ctx, "HEXEDITOFFSET"), "HEX")) ? TRUE : FALSE;

  fd = open(file_path, O_RDONLY);
  if (fd == -1)
    return -1;
  if (fstat(fd, &fdstat) != 0) {
    close(fd);
    return -1;
  }
  if (!(S_ISREG(fdstat.st_mode)) || S_ISBLK(fdstat.st_mode)) {
    close(fd);
    return -1;
  }
  if (!SetupViewWindow(ctx, file_path, geometry)) {
    close(fd);
    return -1;
  }
  current_line = 1;
  update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines - 1);

  while (!QUIT) {

    ch = (ctx->resize_request) ? -1 : WGetch(ctx, ctx->viewer.view);

    ch = NormalizeViKey(ctx, ch);

    if (ctx->resize_request) {
      if (!DoResize(ctx, file_path, geometry))
        break;
      (void)AppStateClearResizeRequest(ctx);
      continue;
    }

    switch (ch) {

#ifdef KEY_RESIZE
    case KEY_RESIZE:
      (void)AppStateMarkResizeRequest(ctx);
      break;
#endif

    case ESC:
    case 'q':
    case 'Q':
      QUIT = TRUE;
      result = VIEW_EXIT;
      break;
    case ' ':
    case 'n':
      QUIT = TRUE;
      result = VIEW_NEXT;
      break;
    case 'p':
      QUIT = TRUE;
      result = VIEW_PREV;
      break;
    case 'e':
    case 'E':
      Change2Edit(ctx, geometry, file_path);
      hex_edit(ctx, file_path, geometry);
      if (ctx->resize_request)
        continue;
      update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines - 1);
      Change2View(ctx, geometry, file_path);
      break;
    case KEY_DOWN: /*ScrollDown();*/
      fstat(fd, &fdstat);
      if (fdstat.st_size > (current_line * ctx->viewer.bytes)) {
        current_line++;
        scroll_down(ctx, ctx->viewer.view);
      }
      break;
    case KEY_UP: /*ScroollUp();*/
      if (current_line > 1) {
        current_line--;
        scroll_up(ctx, ctx->viewer.view);
      }
      break;
    case KEY_LEFT:
    case KEY_PPAGE: /*ScrollPageDown();*/
      if (current_line > ctx->viewer.wlines)
        current_line -= ctx->viewer.wlines;
      else if (current_line > 1)
        current_line = 1;
      update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines);
      break;
    case KEY_RIGHT:
    case KEY_NPAGE: /*ScroollPageUp();*/
      fstat(fd, &fdstat);
      if (fdstat.st_size >
          ((current_line - 1 + ctx->viewer.wlines) * ctx->viewer.bytes)) {
        current_line += ctx->viewer.wlines;
      } else {
        int n;
        n = fdstat.st_size / ctx->viewer.bytes; /* numer of full lines */
        if (fdstat.st_size % ctx->viewer.bytes) {
          n++; /* plus 1 not fully used line */
        }
        current_line = n;
      }
      update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines);
      break;
    case KEY_HOME: /*ScrollHome();*/
      if (current_line > 1) {
        current_line = 1;
        update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines - 1);
      }
      break;
    case KEY_END: /*ScrollEnd();*/
      fstat(fd, &fdstat);
      if (fdstat.st_size >= ctx->viewer.bytes * 2) {
        current_line = (fdstat.st_size - ctx->viewer.bytes) / ctx->viewer.bytes;
      }
      update_all_lines(ctx, ctx->viewer.view, ctx->viewer.wlines);
      break;
    case 'L' & 0x1f:
      clearok(stdscr, TRUE);
      RefreshWindow(stdscr);
      break;
    default:
      break;
    }
  }
  UI_CloseViewerFrame(ctx);
  touchwin(stdscr);
  wnoutrefresh(stdscr);
  close(fd);
  (void)AppStateCommitResizeRequest(ctx, ctx->viewer.resize_done);
  ctx->viewer.resize_done = FALSE;
  return result;
}
