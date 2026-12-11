/***************************************************************************
 *
 * src/ui/file_compare.c
 * File Compare Execution
 *
 ***************************************************************************/

#include "ytnova_cmd.h"
#include "ytnova_compare.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

typedef struct {
  ViewContext *ctx;
  size_t bytes;
  BOOL bounded;
  BOOL exceeded;
} CompareArchiveProgress;

static int CompareArchiveCallback(int status, const char *message,
                                   long long delta, unsigned int items,
                                   void *data) {
  CompareArchiveProgress *progress = data;
  if (progress->bounded && delta > 0 &&
      (status == ARCHIVE_STATUS_TOTAL || status == ARCHIVE_STATUS_PROGRESS)) {
    size_t remaining = status == ARCHIVE_STATUS_TOTAL
                           ? COMPARE_INPUT_MAX
                           : COMPARE_INPUT_MAX - progress->bytes;
    if ((unsigned long long)delta > remaining)
      progress->exceeded = TRUE;
    else if (status == ARCHIVE_STATUS_PROGRESS)
      progress->bytes += (size_t)delta;
  }
  if (progress->exceeded)
    return ARCHIVE_CB_ABORT;
  return UI_ArchiveCallback(status, message, delta, items, progress->ctx);
}

static int ResolveFileCompareTargetPath(const char *source_path,
                                        const char *target_input,
                                        char *resolved_target_path) {
  char source_dir[PATH_LENGTH + 1];
  char source_name[PATH_LENGTH + 1];
  char source_copy[PATH_LENGTH + 1];
  char raw_target_path[(PATH_LENGTH * 2) + 2];
  const char *home = NULL;
  int written;

  if (!source_path || !target_input || !resolved_target_path) {
    return -1;
  }

  if (!String_HasNonWhitespace(target_input))
    return -1;

  strncpy(source_copy, source_path, PATH_LENGTH);
  source_copy[PATH_LENGTH] = '\0';
  Fnsplit(source_copy, source_dir, source_name);
  source_dir[PATH_LENGTH] = '\0';
  source_name[PATH_LENGTH] = '\0';
  if (source_dir[0] == '\0')
    return -1;
  if (source_name[0] == '\0')
    return -1;

  if (target_input[0] == FILE_SEPARATOR_CHAR) {
    written =
        snprintf(raw_target_path, sizeof(raw_target_path), "%s", target_input);
  } else if (target_input[0] == '~' &&
             (target_input[1] == '\0' ||
              target_input[1] == FILE_SEPARATOR_CHAR) &&
             (home = getenv("HOME")) != NULL) {
    written = snprintf(raw_target_path, sizeof(raw_target_path), "%s%s", home,
                       target_input + 1);
  } else {
    if (Path_Join(raw_target_path, sizeof(raw_target_path), source_dir,
                  target_input) != 0)
      return -1;
    written = (int)strlen(raw_target_path);
  }

  if (written < 0 || (size_t)written >= sizeof(raw_target_path))
    return -1;

  NormPath(raw_target_path, resolved_target_path);
  resolved_target_path[PATH_LENGTH] = '\0';
  return 0;
}

static void DrainPendingInput(ViewContext *ctx) {
  int ch;

  if (!ctx)
    return;

  nodelay(stdscr, TRUE);
  do {
    ch = WGetch(ctx, stdscr);
  } while (ch != ERR);
  nodelay(stdscr, FALSE);
}

static const char *FindLoggedArchiveTarget(ViewContext *ctx,
                                           const char *target_path,
                                           const char **member_path) {
  struct Volume *volume;
  struct Volume *next;
  const char *archive_path = NULL;
  size_t longest_root = 0;

  HASH_ITER(hh, ctx->volumes_head, volume, next) {
    char root[PATH_LENGTH + 1];
    size_t root_len;

    if (volume->vol_stats.log_mode != ARCHIVE_MODE || !volume->vol_stats.tree)
      continue;
    GetPath(volume->vol_stats.tree, root);
    root_len = strlen(root);
    if (root_len > longest_root &&
        strncmp(target_path, root, root_len) == 0 &&
        target_path[root_len] == FILE_SEPARATOR_CHAR && target_path[root_len + 1]) {
      longest_root = root_len;
      archive_path = volume->vol_stats.log_path;
    }
  }

  if (archive_path)
    *member_path = target_path + longest_root + 1;
  return archive_path;
}

void FileCompare_LaunchExternal(ViewContext *ctx, FileEntry *source_file) {
  CompareRequest request;
  struct stat source_stat;
  struct stat target_stat;
  char source_path[PATH_LENGTH + 1];
  char target_path[PATH_LENGTH + 1];
  char source_path_copy[PATH_LENGTH + 1];
  char source_dir[PATH_LENGTH + 1];
  char source_name[PATH_LENGTH + 1];
  char command_line[COMMAND_LINE_LENGTH + 1];
  char member_temp[PATH_LENGTH + 1] = "";
  const char *compare_target = target_path;
  const char *filediff = NULL;
  int start_dir_fd = -1;
  int result = -1;

  if (!ctx || !source_file)
    return;

  if (ctx->view_mode != DISK_MODE && ctx->view_mode != USER_MODE) {
    UI_Message(ctx, "File compare is not supported in this view mode.*"
                    "Use disk/user mode.");
    return;
  }
  if (!source_file->dir_entry || source_file->dir_entry->global_flag) {
    UI_Message(ctx, "File compare is not supported in this file context.*"
                    "Use a normal file list entry.");
    return;
  }

  if (UI_BuildFileCompareRequest(ctx, source_file, &request) != 0)
    return;

  filediff = UI_GetCompareHelperCommand(ctx, COMPARE_FLOW_FILE);
  if (!String_HasNonWhitespace(filediff)) {
    UI_Message(ctx,
               "FILEDIFF helper is not configured.*Set FILEDIFF in the main "
               "config.");
    return;
  }

  strncpy(source_path, request.source_path, PATH_LENGTH);
  source_path[PATH_LENGTH] = '\0';
  if (ResolveFileCompareTargetPath(source_path, request.target_path,
                                   target_path) != 0) {
    UI_Message(ctx,
               "Compare target is empty or invalid.*Choose a file target.");
    return;
  }
  strncpy(source_path_copy, source_path, PATH_LENGTH);
  source_path_copy[PATH_LENGTH] = '\0';
  Fnsplit(source_path_copy, source_dir, source_name);
  source_dir[PATH_LENGTH] = '\0';
  source_name[PATH_LENGTH] = '\0';
  if (source_dir[0] == '\0') {
    UI_Message(ctx, "Compare source path is invalid.*Select a file again.");
    return;
  }
  if (source_name[0] == '\0') {
    UI_Message(ctx, "Compare source path is invalid.*Select a file again.");
    return;
  }

  if (stat(source_path, &source_stat) != 0) {
    UI_Message(ctx, "Compare source is not accessible:*\"%s\"*%s", source_path,
               strerror(errno));
    return;
  }
  if (S_ISDIR(source_stat.st_mode)) {
    UI_Message(
        ctx,
        "File compare requires two files.*Directory targets are unsupported.");
    return;
  }
  if (stat(target_path, &target_stat) == 0) {
    if (S_ISDIR(target_stat.st_mode)) {
      UI_Message(ctx, "File compare requires two files.*"
                      "Directory targets are unsupported.");
      return;
    }
    if (source_stat.st_dev == target_stat.st_dev &&
        source_stat.st_ino == target_stat.st_ino) {
      UI_Message(ctx, "Can't compare: source and target are the same file.");
      return;
    }
  } else {
    const char *member_path = NULL;
    const char *archive_path =
        FindLoggedArchiveTarget(ctx, target_path, &member_path);
    int member_fd;
    int extracted;
    CompareArchiveProgress progress = {ctx, 0, strcmp(filediff, "internal") == 0, FALSE};

    if (!archive_path) {
      UI_Message(ctx, "Compare target does not exist:*\"%s\"*Select a valid file.",
                 target_path);
      return;
    }
    if (!Path_CreateTempFile(member_temp, sizeof(member_temp), "ytnova_compare_",
                             FALSE, &member_fd)) {
      UI_Message(ctx, "Could not create temporary file for comparison.");
      return;
    }
    Progress_Start(ctx, "ARCHIVE COMPARE", member_path, "", 0, 0);
    extracted = ExtractArchiveEntry(archive_path, member_path, member_fd,
                                     CompareArchiveCallback, &progress);
    close(member_fd);
    Progress_Finish(ctx);
    if (extracted != 0) {
      if (progress.exceeded)
        UI_Message(ctx, "Comparison input limit (1 MiB per file)");
      else
        UI_Message(ctx, "Could not extract compare target:*\"%s\"", target_path);
      goto cleanup;
    }
    compare_target = member_temp;
  }

  if (strcmp(filediff, "internal") == 0) {
    CompareView_Open(ctx, source_path, compare_target, target_path);
    goto cleanup;
  }

  if (Path_BuildCompareCommandLine(filediff, source_path, compare_target,
                                   command_line, sizeof(command_line)) != 0) {
    UI_Message(ctx, "FILEDIFF command is invalid or too long.*Check FILEDIFF "
                    "in the main config.");
    goto cleanup;
  }

  start_dir_fd = open(".", O_RDONLY);
  if (start_dir_fd == -1) {
    UI_Message(ctx, "Error preparing compare launch:*%s", strerror(errno));
    goto cleanup;
  }
  if (chdir(source_dir) != 0) {
    UI_Message(ctx, "Can't change directory to*\"%s\"*%s", source_dir,
               strerror(errno));
    close(start_dir_fd);
    goto cleanup;
  }

  DrainPendingInput(ctx);
  result = QuerySystemCall(ctx, command_line, &ctx->active->vol->vol_stats);

  if (fchdir(start_dir_fd) == -1) {
    UI_Message(ctx, "Error restoring directory*%s", strerror(errno));
  }
  close(start_dir_fd);

  if (result == -1) {
    UI_Message(
        ctx, "Failed to launch FILEDIFF helper.*Install/configure FILEDIFF in "
             "the main config.");
    goto cleanup;
  }

  if (WIFEXITED(result)) {
    int exit_status = WEXITSTATUS(result);
    if (exit_status == 126 || exit_status == 127) {
      char command_name[PATH_LENGTH + 1];
      String_GetCommandDisplayName(filediff, command_name,
                                   sizeof(command_name));
      UI_Message(ctx,
                 "FILEDIFF helper not available:*\"%s\"*"
                 "Install it or update FILEDIFF in the main config.",
                 command_name[0] ? command_name : filediff);
    }
  }

cleanup:
  if (member_temp[0])
    unlink(member_temp);
}
