#include "ytnova_ui.h"
#include "ytnova_i18n.h"
#include <locale.h>
#include <assert.h>

const char *I18n_PGettext(const char *context, const char *text) {
  (void)context;
  return text;
}

static void ReadRow(WINDOW *window, char *text, size_t capacity) {
  int bytes = mvwinnstr(window, 0, 0, text, (int)capacity - 1);
  assert(bytes >= 0);
  while (bytes > 0 && text[bytes - 1] == ' ')
    --bytes;
  text[bytes] = '\0';
}

static int WholePrefix(const char *text, const char *prefix) {
  size_t used = strlen(prefix);
  if (strncmp(text, prefix, used) != 0)
    return 0;
  if (used > 0 && text[used] != '\0') {
    mbstate_t state = {0};
    wchar_t next;
    size_t count = mbrtowc(&next, text + used, strlen(text + used), &state);
    if (count == (size_t)-1 || count == (size_t)-2 || wcwidth(next) == 0)
      return 0;
  }
  return 1;
}

static UICommandStripLayout ParseLayout(const char *name) {
  static const struct {
    const char *name;
    UICommandStripLayout layout;
  } layouts[] = {
    {"mnemonic", UI_COMMAND_LAYOUT_MNEMONIC},
    {"prefix", UI_COMMAND_LAYOUT_KEY_PREFIX},
    {"alternate", UI_COMMAND_LAYOUT_ALT_MNEMONIC},
    {"control", UI_COMMAND_LAYOUT_CTRL_MNEMONIC},
    {"label-first", UI_COMMAND_LAYOUT_LABEL_FIRST}
  };
  for (size_t index = 0; index < sizeof(layouts) / sizeof(layouts[0]); ++index)
    if (strcmp(layouts[index].name, name) == 0)
      return layouts[index].layout;
  assert(0);
  return UI_COMMAND_LAYOUT_MNEMONIC;
}

int main(int argc, char **argv) {
  char text[256], rendered[256], short_text[4], attributes[256];
  FILE *input = tmpfile(), *output = tmpfile();
  assert(argc == 5 && input && output);
  assert(setlocale(LC_ALL, "C.UTF-8"));
  SCREEN *screen = newterm("xterm", output, input);
  assert(screen);
  WINDOW *window = newwin(2, 128, 0, 0);
  assert(window);
  UICommandStripCommand command = {
    ParseLayout(argv[1]), argv[2], argv[3],
    strcmp(argv[4], "-") == 0 ? NULL : argv[4], NULL
  };
  char zero_capacity[] = "xyz";
  int empty_result = UI_FormatCommandStripEntryText(&command, zero_capacity, 0);
  if (empty_result != 0 || strcmp(zero_capacity, "xyz") != 0) {
    fprintf(stderr, "zero-capacity result=%d\n", empty_result);
    return 42;
  }
  char one[1] = {'x'};
  assert(UI_FormatCommandStripEntryText(&command, one, sizeof(one)) == 0);
  assert(one[0] == '\0');
  assert(UI_FormatCommandStripEntryText(&command, NULL, 0) == 0);
  assert(UI_FormatCommandStripEntryText(NULL, text, sizeof(text)) == 0);
  UI_FormatCommandStripEntryText(&command, text, sizeof(text));
  UI_FormatCommandStripEntryText(&command, short_text, sizeof(short_text));
  for (size_t capacity = 1; capacity <= strlen(text) + 1; ++capacity) {
    char bounded[256];
    memset(bounded, '?', sizeof(bounded));
    UI_FormatCommandStripEntryText(&command, bounded, capacity);
    assert(memchr(bounded, '\0', capacity));
    assert(bounded[capacity] == '?');
    assert(WholePrefix(text, bounded));
    mbstate_t state = {0};
    const char *cursor = bounded;
    while (*cursor) {
      wchar_t character;
      size_t count = mbrtowc(&character, cursor, strlen(cursor), &state);
      if (count == (size_t)-1 || count == (size_t)-2) {
        fprintf(stderr, "partial multibyte output: capacity=%zu\n", capacity);
        return 44;
      }
      assert(count > 0);
      cursor += count;
    }
  }
  int measured = UI_CommandStripVisualLength(&command, 1);
  int end = UI_RenderCommandStripEntry(window, 0, 0, &command, 0, 0);
  ReadRow(window, rendered, sizeof(rendered));
  for (int column = 0; column < measured; ++column)
    attributes[column] = (mvwinch(window, 0, column) & A_BOLD) ? '1' : '0';
  attributes[measured] = '\0';
  for (int available_cells = 1; available_cells <= measured; ++available_cells) {
    char clipped[256];
    assert(wresize(window, 2, available_cells) != ERR);
    werase(window);
    int clipped_end = UI_RenderCommandStripEntry(window, 0, 0, &command, 0, 0);
    assert(clipped_end <= available_cells);
    ReadRow(window, clipped, sizeof(clipped));
    if (!WholePrefix(text, clipped)) {
      fprintf(stderr, "clipped result is not a prefix: cols=%d text=%s result=%s\n",
              available_cells, text, clipped);
      return 43;
    }
    if (available_cells == measured)
      assert(strcmp(text, clipped) == 0 && clipped_end == measured);
    assert((mvwinch(window, 1, 0) & A_CHARTEXT) == ' ');
  }
  printf("%s\n%s\n%d %d\n%s\n%s\n", text, rendered, measured, end,
         short_text, attributes);
  delwin(window);
  endwin();
  delscreen(screen);
  fclose(input);
  fclose(output);
  return 0;
}
