#include "command_prompt.h"
#include "ytnova_cmd.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef NCURSES_VERSION
enum { COMMAND_END_KEY = 12, PASTE_BEGIN = KEY_MAX + 1, PASTE_END = KEY_MAX + 2 };
static const char paste_begin[] = "\033[200~";
static const char paste_end[] = "\033[201~";

static BOOL BindPasteBoundary(const char *sequence, int key) {
  char *existing = keybound(key, 0);
  if (existing) {
    free(existing);
    return FALSE;
  }
  return key_defined(sequence) == 0 && define_key(sequence, key) != ERR;
}
#endif

void CommandPromptBegin(const ViewContext *ctx, CommandPromptInput *input) {
#ifdef NCURSES_VERSION
  const char *setting = GetProfileValue(ctx, "COMMAND_TERMINATOR");
  if (!setting || strcmp(setting, "F12") || key_defined("\033[24~") != KEY_F(COMMAND_END_KEY))
    return;
  if (ProfileCommandKeyInUse(ctx, KEY_F(COMMAND_END_KEY)))
    return;
  if (!BindPasteBoundary(paste_begin, PASTE_BEGIN))
    return;
  if (!BindPasteBoundary(paste_end, PASTE_END)) {
    (void)define_key(paste_begin, 0);
    return;
  }
  input->enabled = TRUE;
  if (fputs("\033[?2004h", stdout) == EOF || fflush(stdout) == EOF)
    CommandPromptEnd(input);
#else
  (void)ctx;
  (void)input;
#endif
}

void CommandPromptEnd(CommandPromptInput *input) {
#ifdef NCURSES_VERSION
  if (input->enabled) {
    (void)fputs("\033[?2004l", stdout);
    (void)fflush(stdout);
    (void)define_key(paste_begin, 0);
    (void)define_key(paste_end, 0);
    input->enabled = FALSE;
  }
#else
  (void)input;
#endif
}

BOOL CommandPromptFilter(CommandPromptInput *input, int *key, const char *line) {
#ifdef NCURSES_VERSION
  if (!input->enabled)
    return FALSE;
  if (*key == PASTE_BEGIN || *key == PASTE_END) {
    input->pasting = *key == PASTE_BEGIN;
    return TRUE;
  }
  if (input->pasting) {
    if (*key == '\n' || *key == '\r' || *key == '\t')
      *key = ' ';
    /* Never process editing shortcuts, action keys or submission during paste. */
    return *key != ERR && (*key < ' ' || *key > '~');
  }
  if (*key == KEY_F(COMMAND_END_KEY)) {
    if (!line[strspn(line, " \t")])
      return TRUE;
    *key = CR;
  }
#else
  (void)input;
  (void)key;
  (void)line;
#endif
  return FALSE;
}
