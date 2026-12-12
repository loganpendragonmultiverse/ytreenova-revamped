#include "ytnova_dialog.h"

#include <assert.h>

static void verify(int top, int left, int height, int width, UITier tier) {
  WINDOW *window = newwin(height, width, top, left);
  assert(window);
  wbkgdset(window, '+');
  werase(window);
  UI_Dialog_Init();
  assert(UI_Dialog_Push(window, tier) == 0);
  UI_Dialog_RefreshAll(NULL);
  for (int y = 0; y < LINES; ++y) {
    for (int x = 0; x < COLS; ++x) {
      chtype cell = mvwinch(newscr, y, x);
      int inside = y >= top && y < top + height && x >= left && x < left + width;
      int shifted = y > top && y <= top + height &&
                    x >= left + 2 && x < left + width + 2;
      if (inside)
        assert((cell & A_CHARTEXT) == '+');
      else if (shifted && tier == UI_TIER_MODAL)
        assert(cell & A_DIM);
      else
        assert((cell & A_CHARTEXT) == '.');
    }
  }
  UI_Dialog_CloseNoRefresh(window);
  UI_Dialog_RefreshAll(NULL);
  for (int y = 0; y < LINES; ++y)
    for (int x = 0; x < COLS; ++x)
      assert((mvwinch(newscr, y, x) & A_CHARTEXT) == '.');
}

int main(void) {
  FILE *out = tmpfile();
  FILE *in = tmpfile();
  assert(out && in);
  SCREEN *screen = newterm("xterm", out, in);
  assert(screen);
  wbkgdset(stdscr, '.');
  werase(stdscr);
  verify(1, 2, 6, 20, UI_TIER_MODAL);
  verify(LINES - 5, COLS - 18, 5, 17, UI_TIER_MODAL);
  verify(0, 0, LINES, COLS, UI_TIER_MODAL);
  verify(1, 2, 6, 20, UI_TIER_FOOTER);
  endwin();
  delscreen(screen);
  fclose(in);
  fclose(out);
  return 0;
}
