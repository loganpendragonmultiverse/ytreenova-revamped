/***************************************************************************
 *
 * src/cmd/hex.c
 * View hex command processing
 *
 ***************************************************************************/

#include "ytnova_cmd.h"
#include "ytnova_fs.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int ViewHexFile(ViewContext *ctx, char *file_path);
static int ViewHexArchiveFile(ViewContext *ctx, char *file_path);
int ViewHex(ViewContext *ctx, char *file_path) {
  int mode = ctx->active->vol->vol_stats.log_mode;
  switch (mode) {
  case DISK_MODE:
  case USER_MODE:
    return (ViewHexFile(ctx, file_path));
  case ARCHIVE_MODE:
    return (ViewHexArchiveFile(ctx, file_path));
  default:
    return (-1);
  }
}

static int ViewHexFile(ViewContext *ctx, char *file_path) {

  if (access(file_path, R_OK)) {
    MESSAGE(ctx, "HexView not possible!*\"%s\"*%s", file_path, strerror(errno));
    return -1;
  }

  return InternalView(ctx, file_path) < 0 ? -1 : 0;
}

static int ViewHexArchiveFile(ViewContext *ctx, char *file_path) {
  char temp_filename[PATH_LENGTH];
  int fd = -1;
  int result = -1;
  BOOL owns_progress = FALSE;

  temp_filename[0] = '\0';

  if (!Path_CreateTempFile(temp_filename, sizeof(temp_filename), "ytnova_hex_",
                           FALSE, &fd)) {
    UI_Error(ctx, __FILE__, __LINE__,
             "Could not create temporary file for hex view");
    goto cleanup;
  }

  owns_progress = !ctx->progress.active && ctx->hook_progress_start &&
                  ctx->hook_progress_finish;
  if (owns_progress)
    ctx->hook_progress_start(ctx, "ARCHIVE HEX VIEW", file_path, "", 0, 0);
  result = ExtractArchiveEntry(ctx->active->vol->vol_stats.log_path, file_path,
                               fd, ctx->hook_archive_callback, ctx);
  if (owns_progress)
    ctx->hook_progress_finish(ctx);
  if (result != 0) {
    MESSAGE(ctx, "Could not extract entry*'%s'*from archive", file_path);
    goto cleanup;
  }
  close(fd);
  fd = -1;

  result = InternalView(ctx, temp_filename) < 0 ? -1 : 0;

cleanup:
  if (fd != -1) {
    close(fd);
  }
  if (temp_filename[0] != '\0') {
    unlink(temp_filename);
  }
  return result;
}
