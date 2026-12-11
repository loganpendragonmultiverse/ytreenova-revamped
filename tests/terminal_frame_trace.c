#define _GNU_SOURCE
#include <curses.h>
#include <dlfcn.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define FRAME_TOKEN_MAX 64
#define FRAME_MARKER_CAPACITY 128

/* Public wrefresh may call public doupdate on some curses implementations. */
static unsigned int flush_depth;

static void EmitFrameMarker(void) {
  const char *token = getenv("YTNOVA_TEST_FRAME_TOKEN");
  char marker[FRAME_MARKER_CAPACITY];
  size_t length;
  size_t offset = 0;
  int written;
  int original_errno = errno;

  if (!token)
    return;
  length = strnlen(token, FRAME_TOKEN_MAX + 1U);
  if (length == 0 || length > FRAME_TOKEN_MAX)
    return;
  for (size_t i = 0; i < length; ++i) {
    char ch = token[i];
    if (!((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') ||
          (ch >= '0' && ch <= '9') || ch == '_' || ch == '-'))
      return;
  }
  written = snprintf(marker, sizeof(marker), "\033]777;ytnova-frame=%s\007", token);
  if (written < 0 || (size_t)written >= sizeof(marker))
    return;
  while (offset < (size_t)written) {
    ssize_t count = write(STDOUT_FILENO, marker + offset, (size_t)written - offset);
    if (count < 0 && errno == EINTR)
      continue;
    if (count <= 0)
      break;
    offset += (size_t)count;
  }
  errno = original_errno;
}

int doupdate(void) {
  static int (*real_update)(void);
  int result;

  if (!real_update)
    real_update = dlsym(RTLD_NEXT, "doupdate");
  if (!real_update) {
    errno = ENOSYS;
    return ERR;
  }
  ++flush_depth;
  result = real_update();
  --flush_depth;
  if (flush_depth == 0 && result != ERR)
    EmitFrameMarker();
  return result;
}

int wrefresh(WINDOW *window) {
  static int (*real_refresh)(WINDOW *);
  int result;

  if (!real_refresh)
    real_refresh = dlsym(RTLD_NEXT, "wrefresh");
  if (!real_refresh) {
    errno = ENOSYS;
    return ERR;
  }
  ++flush_depth;
  result = real_refresh(window);
  --flush_depth;
  if (flush_depth == 0 && result != ERR)
    EmitFrameMarker();
  return result;
}
