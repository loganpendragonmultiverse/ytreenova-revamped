/***************************************************************************
 *
 * src/ui/view_preview.c
 * F7 Preview Renderer implementation
 *
 ***************************************************************************/

#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include <errno.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

static char last_preview_archive[PATH_LENGTH] = "";
static char last_preview_internal[PATH_LENGTH] = "";
static char preview_cache_file[PATH_LENGTH] = "";
static int preview_cache_cleanup_registered = 0;

static void CleanupPreviewTempFile(void) {
  if (preview_cache_file[0] != '\0') {
    unlink(preview_cache_file);
    preview_cache_file[0] = '\0';
  }
}

static void InvalidatePreviewCache(void) {
  CleanupPreviewTempFile();
  last_preview_archive[0] = '\0';
  last_preview_internal[0] = '\0';
}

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

static BOOL ReadPreviewLine(FILE *file, char *buffer, int size) {
  if (!fgets(buffer, size, file))
    return FALSE;
  size_t len = strlen(buffer);
  if (len > 0 && buffer[len - 1] == '\n') {
    buffer[len - 1] = '\0';
  } else {
    int byte;
    do {
      byte = fgetc(file);
    } while (byte != '\n' && byte != EOF);
  }
  return TRUE;
}

static long ClampTextPreview(FILE *file, long requested, int page_height) {
  char line[4096];
  long skipped = 0;
  int visible = 0;
  fpos_t page_start;

  while (skipped < requested && ReadPreviewLine(file, line, sizeof(line)))
    skipped++;
  if (fgetpos(file, &page_start) != 0)
    return skipped;

  while (visible < page_height && ReadPreviewLine(file, line, sizeof(line)))
    visible++;
  if (visible == page_height) {
    (void)fsetpos(file, &page_start);
    return skipped;
  }

  long top = MAXIMUM(0, skipped - (page_height - visible));
  rewind(file);
  for (long i = 0; i < top && ReadPreviewLine(file, line, sizeof(line)); i++)
    ;
  return top;
}

static void RenderPreviewHex(WINDOW *win, int fd, int max_y, off_t file_size,
                             long *line_offset_ptr) {
  off_t rows = file_size / 16 + (file_size % 16 != 0);
  off_t max_offset = rows > max_y ? rows - max_y : 0;
  long line_offset = *line_offset_ptr;

  if (line_offset > max_offset) {
    line_offset = max_offset;
    *line_offset_ptr = line_offset;
  }

  /* Hex Mode */
  unsigned char hexbuf[16];
  long current_offset = line_offset * 16;
  int row = 0;

  if (lseek(fd, current_offset, SEEK_SET) == -1) {
    mvwprintw(win, 0, 0, "Seek error");
    return;
  }

  while (row < max_y) {
    ssize_t nread = read(fd, hexbuf, sizeof(hexbuf));
    if (nread <= 0)
      break;

    char hex_part[64] = "";
    char asc_part[17] = "";
    int hex_overflow = 0;

    /* Build Hex and ASCII Parts */
    for (int index = 0; index < 16; index++) {
      if (index < nread) {
        char tmp[4];
        if (snprintf(tmp, sizeof(tmp), "%02X ", hexbuf[index]) < 0) {
          hex_overflow = 1;
        }
        if (!hex_overflow &&
            append_bounded(hex_part, sizeof(hex_part), tmp) != 0) {
          hex_overflow = 1;
        }
        if (isprint(hexbuf[index]))
          asc_part[index] = hexbuf[index];
        else
          asc_part[index] = '.';
      } else {
        if (!hex_overflow &&
            append_bounded(hex_part, sizeof(hex_part), "   ") != 0) {
          hex_overflow = 1;
        }
        asc_part[index] = ' ';
      }
    }
    asc_part[16] = '\0';

    /* Format: Offset (8) + 2 spaces + Hex (48) + 1 space + ASCII (16) */
    mvwprintw(win, row, 0, "%08lX  %s %s", current_offset, hex_part,
              asc_part);

    current_offset += 16;
    row++;
  }
}

static void RenderPreviewText(ViewContext *ctx, WINDOW *win, int fd,
                              int max_y, int max_x, long *line_offset_ptr,
                              int col_offset) {
  long line_offset = *line_offset_ptr;

  FILE *fp = fdopen(fd, "r");
  if (!fp) {
    close(fd);
    return;
  }

  if (line_offset > 0)
    *line_offset_ptr = ClampTextPreview(fp, line_offset, max_y);

  char line_buf[4096];
  int row = 0;
  while (row < max_y && ReadPreviewLine(fp, line_buf, sizeof(line_buf))) {
    /* Handle col_offset */
    char *disp_ptr = line_buf;
    if ((int)strlen(line_buf) > col_offset) {
      disp_ptr += col_offset;
    } else {
      disp_ptr = "";
    }

    wmove(win, row, 0);
    int remaining_width = max_x;

    if (ctx->global_search_term[0] != '\0') {
      char *ptr = disp_ptr;
      char *match;
      size_t search_len = strlen(ctx->global_search_term);

      /* Simple highlighting logic */
      while (remaining_width > 0 && *ptr) {
        match = strcasestr(ptr, ctx->global_search_term);
        if (match) {
          /* Print text before match */
          int pre_len = match - ptr;
          if (pre_len > remaining_width)
            pre_len = remaining_width;

          if (pre_len > 0) {
            waddnstr(win, ptr, pre_len);
            remaining_width -= pre_len;
          }

          if (remaining_width <= 0)
            break;

          /* Print Match */
          int match_len = (int)search_len;
          if (match_len > remaining_width)
            match_len = remaining_width;

  #ifdef COLOR_SUPPORT
          if (ctx->color_enabled) {
            wattrset(win, COLOR_PAIR(UI_ROLE_SEARCH_HIT));
            waddnstr(win, match, match_len);
            wattrset(win, COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT));
          } else
  #endif
          {
            wattron(win, A_REVERSE);
            waddnstr(win, match, match_len);
            wattroff(win, A_REVERSE);
          }

          remaining_width -= match_len;
          ptr = match + match_len;
        } else {
          /* No more matches, print rest */
          waddnstr(win, ptr, remaining_width);
          break;
        }
      }
    } else {
      waddnstr(win, disp_ptr, remaining_width);
    }

    row++;
  }
  fclose(fp); /* Closes fd */
}

void RenderFilePreview(ViewContext *ctx, WINDOW *win, char *filename,
                       long *line_offset_ptr, int col_offset) {
  int fd;
  char buf[1024];
  ssize_t nread;
  int max_y, max_x;
  struct stat file_stat;

  if (!win || !filename)
    return;

  getmaxyx(win, max_y, max_x);
#ifdef COLOR_SUPPORT
  WbkgdSet(ctx, win, COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT));
  wattrset(win, COLOR_PAIR(UI_ROLE_DYNAMIC_TEXT));
#else
  wattrset(win, A_NORMAL);
#endif
  werase(win);

  fd = open(filename, O_RDONLY | O_NONBLOCK);
  if (fd == -1) {
    mvwprintw(win, 0, 0, "Error opening file:");
    mvwprintw(win, 1, 0, "%.*s", max_x, strerror(errno));
    wnoutrefresh(win);
    return;
  }

  if (fstat(fd, &file_stat) != 0 || !S_ISREG(file_stat.st_mode)) {
    close(fd);
    mvwaddstr(win, 0, 0, "Preview requires a regular file.");
    wnoutrefresh(win);
    return;
  }

  nread = read(fd, buf, sizeof(buf));
  lseek(fd, 0, SEEK_SET);
  if (nread > 0 && memchr(buf, '\0', (size_t)nread)) {
    RenderPreviewHex(win, fd, max_y, file_stat.st_size, line_offset_ptr);
    close(fd);
  } else {
    RenderPreviewText(ctx, win, fd, max_y, max_x, line_offset_ptr, col_offset);
  }
  wnoutrefresh(win);
}

void RenderArchivePreview(ViewContext *ctx, WINDOW *win,
                          const char *archive_path, const char *internal_path,
                          long *line_offset_ptr) {
  char canonical_internal_path[PATH_LENGTH];
  BOOL needs_extract;

  if (!ctx || !win || !archive_path || !internal_path) {
    return;
  }

  if (Archive_ValidateInternalPath(internal_path, canonical_internal_path,
                                   sizeof(canonical_internal_path)) != 0) {
    InvalidatePreviewCache();
    wclear(win);
    mvwprintw(win, 0, 0, "Preview blocked: unsafe archive path.");
    wnoutrefresh(win);
    return;
  }

  needs_extract = (preview_cache_file[0] == '\0' ||
                   strcmp(archive_path, last_preview_archive) != 0 ||
                   strcmp(canonical_internal_path, last_preview_internal) != 0 ||
                   access(preview_cache_file, F_OK) != 0);

  if (needs_extract) {
    int fd = -1;
    int extract_result;
    BOOL owns_progress;

    InvalidatePreviewCache();
    if (!Path_CreateTempFile(preview_cache_file, sizeof(preview_cache_file),
                             "ytnova_preview_", FALSE, &fd)) {
      wclear(win);
      mvwprintw(win, 0, 0, "Preview extraction failed.");
      wnoutrefresh(win);
      return;
    }

    if (!preview_cache_cleanup_registered &&
        atexit(CleanupPreviewTempFile) == 0) {
      preview_cache_cleanup_registered = 1;
    }

    owns_progress = !ctx->progress.active;
    if (owns_progress)
      Progress_Start(ctx, "ARCHIVE PREVIEW", canonical_internal_path, "", 0, 0);
    extract_result = ExtractArchiveEntry(
        archive_path, canonical_internal_path, fd, UI_ArchiveCallback, ctx);
    if (owns_progress)
      Progress_Finish(ctx);
    if (extract_result != 0) {
      goto extract_failed;
    }

    close(fd);
    fd = -1;

    strncpy(last_preview_archive, archive_path, PATH_LENGTH - 1);
    last_preview_archive[PATH_LENGTH - 1] = '\0';
    strncpy(last_preview_internal, canonical_internal_path, PATH_LENGTH - 1);
    last_preview_internal[PATH_LENGTH - 1] = '\0';
    goto extract_done;

  extract_failed:
    if (fd != -1) {
      close(fd);
    }
    InvalidatePreviewCache();
    wclear(win);
    mvwprintw(win, 0, 0, "Preview extraction failed.");
    wnoutrefresh(win);
    return;

  extract_done:
    ;
  }

  RenderFilePreview(ctx, win, preview_cache_file, line_offset_ptr, 0);
}
