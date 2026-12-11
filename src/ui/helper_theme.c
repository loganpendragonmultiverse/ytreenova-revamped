#include "ytnova_helper_theme.h"
#include "ytnova_ui.h"

#ifdef COLOR_SUPPORT
static const char *SimpleHelperName(const char *command) {
  const char *slash;
  const char valid[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                       "abcdefghijklmnopqrstuvwxyz0123456789/_.-";

  if (command[0] == '\0' || command[strspn(command, valid)] != '\0')
    return NULL;
  slash = strrchr(command, '/');
  return slash ? slash + 1 : command;
}

static BOOL PaletteBackgroundIsLight(short background) {
  enum { BRIGHT_ANSI_FIRST = 8, INDEXED_COLOR_FIRST = 16,
         GRAYSCALE_FIRST = 232, GRAYSCALE_MIDDLE = 244, CUBE_AXIS = 6,
         CUBE_PLANE = 36, LIGHT_CUBE_THRESHOLD = 9 };
  if (background < BRIGHT_ANSI_FIRST)
    return background == COLOR_WHITE || background == COLOR_YELLOW ||
           background == COLOR_CYAN;
  if (background < INDEXED_COLOR_FIRST)
    return background != BRIGHT_ANSI_FIRST &&
           background != COLOR_BLUE + BRIGHT_ANSI_FIRST;
  if (background >= GRAYSCALE_FIRST)
    return background >= GRAYSCALE_MIDDLE;

  int cube = background - INDEXED_COLOR_FIRST;
  int red = cube / CUBE_PLANE;
  int green = (cube / CUBE_AXIS) % CUBE_AXIS;
  int blue = cube % CUBE_AXIS;
  return red + green + blue >= LIGHT_CUBE_THRESHOLD;
}
#endif

const char *ThemedTerminalHelper(const ViewContext *ctx, const char *command,
                                TerminalHelperKind kind, char *buffer,
                                size_t capacity) {
#ifdef COLOR_SUPPORT
  const char *name;
  short foreground, background;
  int written;

  if (!ctx || !ctx->color_enabled || !command || !buffer || capacity == 0 ||
      strcmp(GetProfileValue(ctx, "HELPER_THEME"), "1") != 0)
    return command;
  name = SimpleHelperName(command);
  if (!name)
    return command;
  if (kind == TERMINAL_HELPER_EDITOR &&
      (strcmp(name, "vim") == 0 || strcmp(name, "nvim") == 0)) {
    if (pair_content(UI_ROLE_STATIC_TEXT, &foreground, &background) == ERR ||
        background < 0)
      return command;
    written = snprintf(buffer, capacity, "%s -c 'set background=%s'", command,
                       PaletteBackgroundIsLight(background) ? "light" : "dark");
  } else if (kind == TERMINAL_HELPER_PAGER && strcmp(name, "less") == 0) {
    if (pair_content(UI_ROLE_SEARCH_HIT, &foreground, &background) == ERR ||
        foreground < 0 || background < 0)
      return command;
    written = snprintf(buffer, capacity,
                       "LESS_TERMCAP_so='\033[38;5;%d;48;5;%dm' "
                       "LESS_TERMCAP_se='\033[0m' %s", foreground, background,
                       command);
  } else {
    return command;
  }
  if (written >= 0 && (size_t)written < capacity)
    return buffer;
#else
  (void)ctx;
  (void)kind;
  (void)buffer;
  (void)capacity;
#endif
  return command;
}
