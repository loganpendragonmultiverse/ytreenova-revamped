#include "terminal_input.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

WINDOW *stdscr;
static int assigned_key;
static int definition_calls;
static int fail_definition;

int key_defined(const char *definition) {
  return strcmp(definition, "\033[19;2~") == 0 ? assigned_key : 0;
}

int define_key(const char *definition, int key) {
  ++definition_calls;
  if (fail_definition || strcmp(definition, "\033[19;2~") != 0)
    return ERR;
  assigned_key = key;
  return OK;
}

int wgetch(WINDOW *window) {
  (void)window;
  return assigned_key > 0 ? assigned_key : ESC;
}

int wgetdelay(const WINDOW *window) {
  (void)window;
  return -1;
}

void wtimeout(WINDOW *window, int delay) {
  (void)window;
  (void)delay;
}

int ungetch(int key) { return key == ERR ? ERR : OK; }

int main(int argc, char **argv) {
  ViewContext ctx;
  int result;
  int key = ERR;

  if (argc != 2)
    return 64;
  memset(&ctx, 0, sizeof(ctx));
  /* Mocked curses calls treat these handles as identity, never storage. */
  ctx.curses_screen = (SCREEN *)&ctx;
  stdscr = (WINDOW *)&ctx;
  if (strcmp(argv[1], "existing") == 0)
    assigned_key = KEY_F(8);
  else if (strcmp(argv[1], "same") == 0)
    assigned_key = KEY_F(20);
  else if (strcmp(argv[1], "prefix") == 0)
    assigned_key = -1;
  else if (strcmp(argv[1], "failure") == 0)
    fail_definition = 1;
  else if (strcmp(argv[1], "no-screen") == 0)
    ctx.curses_screen = NULL;
  else if (strcmp(argv[1], "missing") != 0)
    return 64;

  result = TerminalInputStart(&ctx);
  if (result == 0 && ctx.curses_screen != NULL)
    key = TerminalInputReadKey(&ctx, stdscr);
  printf("RESULT=%d CALLS=%d SWAP=%d F8=%d ESC=%d SESSION=%d\n", result,
         definition_calls, key == KEY_F(20), key == KEY_F(8), key == ESC,
         ctx.terminal_input_session_active != FALSE);
  return 0;
}
