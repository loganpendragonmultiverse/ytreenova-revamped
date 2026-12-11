#include "ytnova_appstate_render.h"
#include "ytnova_compare.h"
#include "ytnova_cmd.h"
#include "ytnova_runtime_launch.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <wchar.h>
#include <wctype.h>

#define COMPARE_INPUT_COUNT 2
#define COMPARE_OUTPUT_MAX (5U * 1024U * 1024U)
#define COMPARE_LINES_MAX 32768U
#define COMPARE_ROWS_MAX (2U * COMPARE_LINES_MAX)
#define COMPARE_WIDTH_MAX 4096
#define COMPARE_PANE_CHROME 3
#define COMPARE_PANE_GAP 3
#define COMPARE_PANE_MIN_WIDTH 24
#define COMPARE_PANE_MIN_HEIGHT 4
#define COMPARE_SCROLL_STEP 8
#define COMPARE_PROVIDER_SECONDS 10.0
#define COMPARE_PROVIDER_POLL_MS 20
#define COMPARE_EXEC_FAILURE 127
#define COMPARE_SETUP_FAILURE 126
#define COMPARE_HEADER_COMPLETE 3
#define COMPARE_MULTIBYTE_INVALID ((size_t)-1)
#define COMPARE_MULTIBYTE_INCOMPLETE ((size_t)-2)

typedef struct {
  int row;
  int column;
  int height;
  int width;
} ComparePaneGeometry;

typedef struct {
  char *text;
  char **text_lines;
  size_t count;
  size_t length;
  BOOL missing_newline;
  char snapshot[PATH_LENGTH + 1];
} CompareInput;

typedef struct {
  const char *left;
  const char *right;
  char marker;
  BOOL hunk_start;
} CompareRow;

typedef struct {
  CompareInput inputs[COMPARE_INPUT_COUNT];
  CompareRow *rows;
  size_t count;
  size_t differences;
} CompareDocument;

static void FreeDocument(CompareDocument *doc) {
  for (int i = 0; i < COMPARE_INPUT_COUNT; ++i) {
    free(doc->inputs[i].text_lines);
    free(doc->inputs[i].text);
    if (doc->inputs[i].snapshot[0])
      unlink(doc->inputs[i].snapshot);
  }
  free(doc->rows);
}

static const char *ReadInput(const char *path, CompareInput *input) {
  struct stat st;
  int fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
  int snapshot_fd;
  char absolute_snapshot[PATH_LENGTH + 1];
  size_t length = 0;
  ssize_t got;
  const char *error = N_("Comparison file is unreadable");

  if (fd < 0)
    return error;
  if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode)) {
    close(fd);
    return N_("Comparison requires regular files");
  }
  if (st.st_size < 0 || st.st_size > COMPARE_INPUT_MAX) {
    close(fd);
    return N_("Comparison input limit (1 MiB per file)");
  }
  input->text = malloc(COMPARE_INPUT_MAX + 1U);
  input->text_lines = calloc(COMPARE_LINES_MAX, sizeof(*input->text_lines));
  if (!input->text || !input->text_lines) {
    close(fd);
    return N_("Comparison memory allocation failed");
  }
  while (length <= COMPARE_INPUT_MAX) {
    got = read(fd, input->text + length, COMPARE_INPUT_MAX + 1U - length);
    if (got < 0 && errno == EINTR)
      continue;
    if (got < 0) {
      close(fd);
      return error;
    }
    if (got == 0)
      break;
    length += (size_t)got;
  }
  close(fd);
  if (length > COMPARE_INPUT_MAX)
    return N_("Comparison input limit (1 MiB per file)");
  if (memchr(input->text, '\0', length))
    return N_("Non-text file");
  input->length = length;
  input->missing_newline = length && input->text[length - 1] != '\n';
  if (!Path_CreateTempFile(input->snapshot, sizeof(input->snapshot),
                           "ytnova_diff_", FALSE, &snapshot_fd))
    return N_("Cannot create comparison snapshot");
  NormPath(input->snapshot, absolute_snapshot);
  if (absolute_snapshot[0] != FILE_SEPARATOR_CHAR) {
    close(snapshot_fd);
    return N_("Cannot create comparison snapshot");
  }
  snprintf(input->snapshot, sizeof(input->snapshot), "%s", absolute_snapshot);
  for (size_t written = 0; written < length;) {
    got = write(snapshot_fd, input->text + written, length - written);
    if (got < 0 && errno == EINTR)
      continue;
    if (got <= 0) {
      close(snapshot_fd);
      return N_("Cannot write comparison snapshot");
    }
    written += (size_t)got;
  }
  if (close(snapshot_fd) != 0)
    return N_("Cannot close comparison snapshot");
  input->text[length] = '\0';
  for (size_t i = 0; i < length; ++i) {
    if (i == 0 || input->text[i - 1] == '\0') {
      if (input->count == COMPARE_LINES_MAX)
        return N_("Comparison line limit (32768 per file)");
      input->text_lines[input->count++] = input->text + i;
    }
    if (input->text[i] == '\n')
      input->text[i] = '\0';
  }
  return NULL;
}

static double MonotonicSeconds(void) {
  struct timespec ts;
  if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0)
    return -1;
  return (double)ts.tv_sec + (double)ts.tv_nsec / 1000000000.0;
}

/* The child only sees immutable snapshots. Capture is bounded even when the
 * provider fails or stalls; every exit path reaps the direct child. */
static const char *RunProvider(ViewContext *ctx, const CompareDocument *doc,
                                char **output, int *exit_code) {
  char capture[PATH_LENGTH + 1] = "";
  int fd;
  int status = 0;
  int input_delay = wgetdelay(stdscr);
  pid_t child;
  pid_t waited = 0;
  struct stat st;
  double started = MonotonicSeconds();
  const char *error = NULL;

  if (started < 0)
    return N_("Comparison clock unavailable");
  if (!Path_CreateTempFile(capture, sizeof(capture), "ytnova_diff_output_",
                           FALSE, &fd))
    return N_("Cannot capture comparison provider");
  child = fork();
  if (child == 0) {
    struct rlimit capture_limit = {COMPARE_OUTPUT_MAX + 1U, COMPARE_OUTPUT_MAX + 1U};
    if (setrlimit(RLIMIT_FSIZE, &capture_limit) != 0)
      _exit(COMPARE_SETUP_FAILURE);
    /* POSIX exec accepts mutable argv pointers but does not modify strings. */
    char *const argv[] = {"diff", "-U", "32768", (char *)doc->inputs[0].snapshot,
                          (char *)doc->inputs[1].snapshot, NULL};
    setenv("LC_ALL", "C", 1);
    (void)RuntimeLaunchExecArgvChild(NULL, argv, -1, fd, fd, FALSE);
    _exit(COMPARE_EXEC_FAILURE);
  }
  if (child < 0) {
    error = N_("Cannot start comparison provider");
    goto cleanup;
  }
  nodelay(stdscr, TRUE);
  for (;;) {
    waited = waitpid(child, &status, WNOHANG);
    if (waited < 0 && errno == EINTR)
      continue;
    if (waited != 0)
      break;
    int key = WGetch(ctx, stdscr);
    double now = MonotonicSeconds();
    if (key == ESC || key == 'q' || key == 'Q') {
      error = N_("Comparison cancelled");
      break;
    }
    if (now < 0 || now - started > COMPARE_PROVIDER_SECONDS) {
      error = N_("Comparison provider time limit");
      break;
    }
    if (fstat(fd, &st) != 0 || st.st_size > COMPARE_OUTPUT_MAX) {
      error = N_("Comparison output limit (5 MiB)");
      break;
    }
    (void)poll(NULL, 0, COMPARE_PROVIDER_POLL_MS);
  }
  wtimeout(stdscr, input_delay);
  if (waited < 0 && errno != EINTR)
    error = N_("Cannot wait for comparison provider");
  if (waited != child) {
    kill(child, SIGKILL);
    while (waitpid(child, &status, 0) < 0 && errno == EINTR) {}
  }
  if (error)
    goto cleanup;
  if (fstat(fd, &st) != 0 || st.st_size > COMPARE_OUTPUT_MAX) {
    error = N_("Comparison output limit (5 MiB)");
    goto cleanup;
  }
  if (!WIFEXITED(status)) {
    error = N_("Comparison provider terminated by signal");
    goto cleanup;
  }
  *exit_code = WEXITSTATUS(status);
  if (*exit_code == COMPARE_EXEC_FAILURE) {
    error = N_("Comparison provider unavailable (diff)");
    goto cleanup;
  }
  if (*exit_code > 1) {
    error = N_("Comparison provider failed");
    goto cleanup;
  }
  if (fstat(fd, &st) != 0 || st.st_size < 0 ||
      st.st_size > COMPARE_OUTPUT_MAX) {
    error = N_("Comparison output limit (5 MiB)");
    goto cleanup;
  }
  *output = malloc((size_t)st.st_size + 1);
  if (!*output || lseek(fd, 0, SEEK_SET) < 0) {
    error = N_("Cannot read comparison provider output");
    goto cleanup;
  }
  for (size_t offset = 0; offset < (size_t)st.st_size;) {
    ssize_t got = read(fd, *output + offset, (size_t)st.st_size - offset);
    if (got < 0 && errno == EINTR)
      continue;
    if (got <= 0) {
      error = N_("Cannot read comparison provider output");
      goto cleanup;
    }
    offset += (size_t)got;
  }
  if (memchr(*output, '\0', (size_t)st.st_size)) {
    error = N_("Unsupported comparison provider metadata");
    goto cleanup;
  }
  (*output)[st.st_size] = '\0';
cleanup:
  close(fd);
  unlink(capture);
  return error;
}

static BOOL ParseRange(char **cursor, size_t count) {
  char *end;
  unsigned long start;
  unsigned long length = 1;
  errno = 0;
  start = strtoul(*cursor, &end, 10);
  if (end == *cursor || errno)
    return FALSE;
  if (*end == ',') {
    const char *number = end + 1;
    length = strtoul(number, &end, 10);
    if (number == end || errno)
      return FALSE;
  }
  *cursor = end;
  return length == count && (count ? start == 1U : start <= 1U);
}

static void AppendRows(CompareDocument *doc, size_t left_start,
                       size_t right_start, size_t removed, size_t added) {
  size_t rows = removed > added ? removed : added;
  for (size_t i = 0; i < rows; ++i) {
    CompareRow *row = &doc->rows[doc->count++];
    row->left = i < removed ? doc->inputs[0].text_lines[left_start + i] : "";
    row->right = i < added ? doc->inputs[1].text_lines[right_start + i] : "";
    row->marker = i >= removed ? '+' : i >= added ? '-' : '!';
    row->hunk_start = i == 0;
  }
  if (rows)
    ++doc->differences;
}

/* Native diff diagnostics may precede or follow buffered unified output.
 * Only complete lines naming a snapshot with a missing newline are removable. */
static void NormalizeSnapshotWarnings(const CompareDocument *doc, char *output) {
  static const char prefix[] = "Warning: missing newline at end of file ";
  const size_t prefix_length = sizeof(prefix) - 1;
  size_t path_lengths[COMPARE_INPUT_COUNT];
  BOOL warned[COMPARE_INPUT_COUNT] = {FALSE};
  char *cursor = output;

  for (int side = 0; side < COMPARE_INPUT_COUNT; ++side)
    path_lengths[side] = strlen(doc->inputs[side].snapshot);
  while ((cursor = strstr(cursor, prefix)) != NULL) {
    char *end;
    BOOL matched = FALSE;
    if (cursor != output && cursor[-1] != '\n') {
      cursor += prefix_length;
      continue;
    }
    end = strchr(cursor, '\n');
    if (!end)
      break;
    for (int side = 0; side < COMPARE_INPUT_COUNT; ++side) {
      const CompareInput *input = &doc->inputs[side];
      if (!warned[side] && input->missing_newline &&
          (size_t)(end - cursor) == prefix_length + path_lengths[side] &&
          memcmp(cursor + prefix_length, input->snapshot, path_lengths[side]) == 0) {
        memmove(cursor, end + 1, strlen(end + 1) + 1);
        warned[side] = TRUE;
        matched = TRUE;
        break;
      }
    }
    if (!matched)
      cursor = end + 1;
  }
}

static const char *ParseProvider(CompareDocument *doc, char *output,
                                 int exit_code) {
  const char *invalid = N_("Unsupported comparison provider metadata");
  size_t left = 0, right = 0, removed = 0, added = 0;
  int header = 0;
  char *cursor = output;
  char *line;
  NormalizeSnapshotWarnings(doc, output);
  doc->rows = calloc(COMPARE_ROWS_MAX, sizeof(*doc->rows));
  if (!doc->rows)
    return N_("Comparison memory allocation failed");
  if (exit_code == 0) {
    /* Raw NUL input is rejected, so LF-to-NUL splitting is injective over
     * the stored byte length, including a significant final newline. */
    if ((*output && strcmp(output, "No differences encountered\n")) ||
        doc->inputs[0].length != doc->inputs[1].length ||
        memcmp(doc->inputs[0].text, doc->inputs[1].text, doc->inputs[0].length))
      return invalid;
    for (size_t i = 0; i < doc->inputs[0].count; ++i) {
      if (strcmp(doc->inputs[0].text_lines[i], doc->inputs[1].text_lines[i]))
        return invalid;
      doc->rows[doc->count++] = (CompareRow){doc->inputs[0].text_lines[i],
                                          doc->inputs[1].text_lines[i], '=', FALSE};
    }
    return NULL;
  }
  while ((line = strsep(&cursor, "\n")) != NULL) {
    if (!*line && !cursor)
      break;
    if (header < 2) {
      if (strncmp(line, header == 0 ? "--- " : "+++ ", sizeof("--- ") - 1) != 0)
        return invalid;
      ++header;
      continue;
    }
    if (header == 2) {
      char *range;
      if (strncmp(line, "@@ -", sizeof("@@ -") - 1))
        return invalid;
      range = line + sizeof("@@ -") - 1;
      if (!ParseRange(&range, doc->inputs[0].count) ||
          strncmp(range, " +", 2))
        return invalid;
      range += 2;
      if (!ParseRange(&range, doc->inputs[1].count) || strcmp(range, " @@"))
        return invalid;
      ++header;
      continue;
    }
    if (strcmp(line, "\\ No newline at end of file") == 0)
      continue;
    if (*line == ' ' || (*line == '-' && added)) {
      AppendRows(doc, left - removed, right - added, removed, added);
      removed = added = 0;
    }
    if (*line == ' ' || *line == '-') {
      if (left >= doc->inputs[0].count ||
          strcmp(line + 1, doc->inputs[0].text_lines[left]))
        return invalid;
      ++left;
    }
    if (*line == ' ' || *line == '+') {
      if (right >= doc->inputs[1].count ||
          strcmp(line + 1, doc->inputs[1].text_lines[right]))
        return invalid;
      ++right;
    }
    if (*line == '-')
      ++removed;
    else if (*line == '+')
      ++added;
    else if (*line == ' ')
      doc->rows[doc->count++] = (CompareRow){doc->inputs[0].text_lines[left - 1],
                                           doc->inputs[1].text_lines[right - 1],
                                           '=', FALSE};
    else
      return invalid;
  }
  AppendRows(doc, left - removed, right - added, removed, added);
  return header == COMPARE_HEADER_COMPLETE && left == doc->inputs[0].count &&
                 right == doc->inputs[1].count && doc->differences ? NULL : invalid;
}

static void DrawText(WINDOW *window, int row, int column, int width,
                      const char *text, size_t offset) {
  mbstate_t state = {0};
  size_t position = 0;
  wmove(window, row, column);
  while (*text && width > 0) {
    wchar_t ch;
    size_t consumed = mbrtowc(&ch, text, MB_CUR_MAX, &state);
    int glyph_width;
    if (consumed == COMPARE_MULTIBYTE_INVALID || consumed == COMPARE_MULTIBYTE_INCOMPLETE) {
      memset(&state, 0, sizeof(state));
      consumed = 1;
      ch = L'.';
    }
    if (iswcntrl(ch))
      ch = ch == L'\t' ? L' ' : L'.';
    glyph_width = wcwidth(ch);
    if (glyph_width < 0) {
      ch = L'.';
      glyph_width = 1;
    }
    text += consumed;
    position += (size_t)glyph_width;
    if (position <= offset)
      continue;
    if (glyph_width > width)
      break;
    waddnwstr(window, &ch, 1);
    width -= glyph_width;
  }
}

static void SetRole(const ViewContext *ctx, WINDOW *window, int role, int attributes) {
#ifdef COLOR_SUPPORT
  if (ctx->color_enabled) {
    wattrset(window, COLOR_PAIR(role) | attributes);
    return;
  }
#endif
  if (role == UI_ROLE_SELECTION)
    attributes |= A_REVERSE;
  wattrset(window, attributes);
}

static void DrawPane(const ViewContext *ctx, const CompareDocument *doc, int side,
                      const ComparePaneGeometry *geometry, size_t top, size_t horizontal,
                      const char *identity) {
  int height = geometry->height;
  int width = geometry->width;
  WINDOW *pane = newwin(height, width, geometry->row, geometry->column);
  if (!pane)
    return;
#ifdef COLOR_SUPPORT
  WbkgdSet(ctx, pane, COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT));
#endif
  werase(pane);
  SetRole(ctx, pane, UI_ROLE_BOX_LINES, A_NORMAL);
  box(pane, 0, 0);
  SetRole(ctx, pane, UI_ROLE_STATIC_TEXT, A_NORMAL);
  DrawText(pane, 0, 2, width - 4, Path_LeafName(identity), 0);
  SetRole(ctx, pane, UI_ROLE_DYNAMIC_TEXT, A_NORMAL);
  DrawText(pane, 1, 1, width - 2, identity, horizontal);
  for (int line = 0; line < height - COMPARE_PANE_CHROME && top + (size_t)line < doc->count; ++line) {
    const CompareRow *row = &doc->rows[top + (size_t)line];
    SetRole(ctx, pane, line == 0 ? UI_ROLE_SELECTION : UI_ROLE_DYNAMIC_TEXT,
            row->marker == '=' ? A_NORMAL : A_BOLD);
    mvwaddch(pane, line + 2, 1, row->marker);
    DrawText(pane, line + 2, 3, width - 4,
             side == 0 ? row->left : row->right, horizontal);
    SetRole(ctx, pane, UI_ROLE_DYNAMIC_TEXT, A_NORMAL);
  }
  wnoutrefresh(pane);
  delwin(pane);
}

static void DrawCompareFooter(const ViewContext *ctx) {
  char footer[COMPARE_WIDTH_MAX + 1];
  static const CompareBindingAction actions[] = {
      COMPARE_BINDING_NEXT, COMPARE_BINDING_PREVIOUS, COMPARE_BINDING_LAYOUT,
      COMPARE_BINDING_HELP, COMPARE_BINDING_QUIT};
  size_t written = 0;

  if (!HasCompareViewBindings(ctx)) {
    mvaddnstr(LINES - 1, 0, _("n/p diff  o layout  F1 help  q quit"), COLS - 1);
    return;
  }
  footer[0] = '\0';
  for (size_t i = 0; i < sizeof(actions) / sizeof(actions[0]); ++i) {
    int count = snprintf(footer + written, sizeof(footer) - written, "%s%s %s",
                         i ? "  " : "", CompareViewBindingToken(ctx, actions[i]),
                         _(CompareViewBindingLabel(ctx, actions[i])));
    if (count < 0 || (size_t)count >= sizeof(footer) - written)
      break;
    written += (size_t)count;
  }
  mvaddnstr(LINES - 1, 0, footer, COLS - 1);
}

static void DrawCompareHelp(const ViewContext *ctx) {
  char line[COMPARE_WIDTH_MAX + 1];
  BOOL customized = HasCompareViewBindings(ctx);

  mvaddstr(2, 0, _("COMPARISON HELP"));
  if (customized) {
    (void)I18n_Format(line, sizeof(line),
                      "%s/%s: next/previous difference. %s: change orientation.",
                      CompareViewBindingToken(ctx, COMPARE_BINDING_NEXT),
                      CompareViewBindingToken(ctx, COMPARE_BINDING_PREVIOUS),
                      CompareViewBindingToken(ctx, COMPARE_BINDING_LAYOUT));
    mvaddnstr(4, 0, line, COLS - 1);
  } else {
    mvaddnstr(4, 0, _("n/p: next/previous difference. o: change orientation."), COLS - 1);
  }
  mvaddnstr(5, 0, _("Up/Down: line. PgUp/PgDn: page. Home/End: first/last."), COLS - 1);
  mvaddnstr(6, 0, _("Left/Right: horizontal scroll (also file identities)."), COLS - 1);
  mvaddnstr(7, 0, _("= equal, ! changed, - removed, + added. Files are read-only."), COLS - 1);
  if (customized) {
    (void)I18n_Format(line, sizeof(line),
                      "%s or Esc: return to comparison. %s: quit comparison.",
                      CompareViewBindingToken(ctx, COMPARE_BINDING_HELP),
                      CompareViewBindingToken(ctx, COMPARE_BINDING_QUIT));
    mvaddnstr(8, 0, line, COLS - 1);
  } else {
    mvaddnstr(8, 0, _("F1 or Esc: return to comparison. q: quit comparison."), COLS - 1);
  }
}

static void ShowDocument(ViewContext *ctx, const CompareDocument *doc,
                          const char *left, const char *right) {
  size_t top = 0, horizontal = 0;
  chtype original_background = getbkgd(stdscr);
  int original_attributes = getattrs(stdscr);
  BOOL stacked = FALSE, help = FALSE, quit = FALSE;
  while (!quit) {
    int height = LINES - 3;
    int pane_height = stacked ? height / 2 : height;
    int pane_width = stacked ? COLS : (COLS - COMPARE_PANE_GAP) / 2;
    int page = pane_height > 2 ? pane_height - COMPARE_PANE_CHROME : 1;
    int key;
    char heading[COMPARE_WIDTH_MAX + 1];
#ifdef COLOR_SUPPORT
    WbkgdSet(ctx, stdscr, COLOR_PAIR(help ? UI_ROLE_HELP : UI_ROLE_DYNAMIC_TEXT));
#endif
    erase();
    SetRole(ctx, stdscr, UI_ROLE_STATIC_TEXT, A_NORMAL);
    (void)I18n_Format(heading, sizeof(heading),
                      "COMPARISON %s | differences: %zu | row %zu/%zu",
                      stacked ? _("stacked") : _("side-by-side"),
                      doc->differences, doc->count ? top + 1 : 0, doc->count);
    mvaddnstr(0, 0, heading, COLS - 1);
    if (!doc->differences)
      addstr(_(" | identical"));
    if (help) {
      SetRole(ctx, stdscr, UI_ROLE_HELP, A_NORMAL);
      DrawCompareHelp(ctx);
    } else if (pane_width < COMPARE_PANE_MIN_WIDTH || pane_width > COMPARE_WIDTH_MAX || pane_height < COMPARE_PANE_MIN_HEIGHT) {
      const char *message = HasCompareViewBindings(ctx)
                                ? _("Terminal too small for comparison. See footer keys.")
                                : _("Terminal too small for comparison; o orientation, q quit.");
      mvaddnstr(2, 0, message, COLS - 1);
    }
    SetRole(ctx, stdscr, UI_ROLE_FOOTER, A_NORMAL);
    DrawCompareFooter(ctx);
    SetRole(ctx, stdscr, UI_ROLE_BOX_LINES, A_NORMAL);
    if (!stacked && !help && pane_width >= COMPARE_PANE_MIN_WIDTH && pane_width <= COMPARE_WIDTH_MAX && pane_height >= COMPARE_PANE_MIN_HEIGHT)
      for (int i = 0; i < pane_height - COMPARE_PANE_CHROME && top + (size_t)i < doc->count; ++i)
        mvaddch(i + COMPARE_PANE_CHROME, pane_width + 1, doc->rows[top + (size_t)i].marker);
    wnoutrefresh(stdscr);
    if (!help && pane_width >= COMPARE_PANE_MIN_WIDTH && pane_width <= COMPARE_WIDTH_MAX && pane_height >= COMPARE_PANE_MIN_HEIGHT) {
      ComparePaneGeometry first = {1, 0, pane_height, pane_width};
      ComparePaneGeometry second = {stacked ? pane_height + 1 : 1,
          stacked ? 0 : pane_width + COMPARE_PANE_GAP, pane_height, pane_width};
      DrawPane(ctx, doc, 0, &first, top, horizontal, left);
      DrawPane(ctx, doc, 1, &second, top, horizontal, right);
    }
    doupdate();
    key = NormalizeViKey(ctx, ResolveCompareViewKey(ctx, Getch(ctx)));
    if (ctx->resize_request || key == KEY_RESIZE) {
      (void)AppStateClearResizeRequest(ctx);
      clearok(stdscr, TRUE);
      continue;
    }
    if (key == 'q' || key == 'Q')
      quit = TRUE;
    else if (key == KEY_F(1) || (help && key == ESC))
      help = !help;
    else if (key == ESC)
      quit = TRUE;
    else if (!help) {
      switch (key) {
      case 'o': case 'O': stacked = !stacked; break;
      case KEY_DOWN: if (top + 1 < doc->count) ++top; break;
      case KEY_UP: if (top) --top; break;
      case KEY_NPAGE: top += (size_t)page; break;
      case KEY_PPAGE: top = top > (size_t)page ? top - (size_t)page : 0; break;
      case KEY_HOME: top = 0; horizontal = 0; break;
      case KEY_END: top = doc->count ? doc->count - 1 : 0; break;
      case KEY_LEFT: horizontal = horizontal > COMPARE_SCROLL_STEP ? horizontal - COMPARE_SCROLL_STEP : 0; break;
      case KEY_RIGHT: if (horizontal < COMPARE_INPUT_MAX) horizontal += COMPARE_SCROLL_STEP; break;
      case 'n': case 'N':
        for (size_t i = top + 1; i < doc->count; ++i)
          if (doc->rows[i].hunk_start) { top = i; break; }
        break;
      case 'p': case 'P':
        for (size_t i = top; i > 0; --i)
          if (doc->rows[i - 1].hunk_start) { top = i - 1; break; }
        break;
      default: break;
      }
      if (doc->count && top >= doc->count)
        top = doc->count - 1;
    }
  }
  wbkgdset(stdscr, original_background);
  wattrset(stdscr, original_attributes);
  clearok(stdscr, TRUE);
  RefreshView(ctx, ctx->active->file_dir_entry);
}

void CompareView_Open(ViewContext *ctx, const char *source, const char *target,
                       const char *source_identity, const char *target_identity) {
  CompareDocument doc = {0};
  char *output = NULL;
  int exit_code = 0;
  const char *error = ReadInput(source, &doc.inputs[0]);
  if (!error)
    error = ReadInput(target, &doc.inputs[1]);
  if (!error)
    error = RunProvider(ctx, &doc, &output, &exit_code);
  if (!error)
    error = ParseProvider(&doc, output, exit_code);
  if (!error)
    ShowDocument(ctx, &doc, source_identity, target_identity);
  free(output);
  FreeDocument(&doc);
  if (error)
    UI_Message(ctx, "%s*Configure FILEDIFF for an external comparison helper.", _(error));
}
