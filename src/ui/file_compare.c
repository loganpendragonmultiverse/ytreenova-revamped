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
  TransferEndpoint source;
  TransferEndpoint target;
  struct stat source_stat;
  struct stat target_stat;
  char target_path[PATH_LENGTH + 1];
  const char *filediff;

  if (!ctx || !source_file)
    return;
  if (ctx->view_mode != DISK_MODE && ctx->view_mode != USER_MODE) {
    UI_Message(ctx, "File compare is not supported in this view mode.*Use disk/user mode.");
    return;
  }
  if (!source_file->dir_entry || source_file->dir_entry->global_flag) {
    UI_Message(ctx, "File compare is not supported in this file context.*Use a normal file list entry.");
    return;
  }
  if (UI_BuildFileCompareRequest(ctx, source_file, &request) != 0)
    return;
  filediff = UI_GetCompareHelperCommand(ctx, COMPARE_FLOW_FILE);
  if (!String_HasNonWhitespace(filediff)) {
    UI_Message(ctx, "FILEDIFF helper is not configured.*Set FILEDIFF in the main config.");
    return;
  }
  if (TransferEndpoint_FromDisk(&source, request.source_path) != 0 ||
      ResolveFileCompareTargetPath(request.source_path, request.target_path,
                                    target_path) != 0) {
    UI_Message(ctx, "Compare target is empty or invalid.*Choose a file target.");
    return;
  }
  if (stat(source.disk_path, &source_stat) != 0) {
    UI_Message(ctx, "Compare source is not accessible:*\"%s\"*%s", source.disk_path,
                 strerror(errno));
    return;
  }
  if (S_ISDIR(source_stat.st_mode)) {
    UI_Message(ctx, "File compare requires two files.*Directory targets are unsupported.");
    return;
  }
  if (stat(target_path, &target_stat) == 0) {
    if (S_ISDIR(target_stat.st_mode)) {
      UI_Message(ctx, "File compare requires two files.*Directory targets are unsupported.");
      return;
    }
    if (source_stat.st_dev == target_stat.st_dev && source_stat.st_ino == target_stat.st_ino) {
      UI_Message(ctx, "Can't compare: source and target are the same file.");
      return;
    }
    if (TransferEndpoint_FromDisk(&target, target_path) != 0)
      return;
  } else {
    const char *member = NULL;
    const char *archive = FindLoggedArchiveTarget(ctx, target_path, &member);

    if (!archive) {
      UI_Message(ctx, "Compare target does not exist:*\"%s\"*Select a valid file.", target_path);
      return;
    }
    if (TransferEndpoint_FromArchive(&target, archive, member, NULL, NULL) != 0)
      return;
    (void)snprintf(target.identity, sizeof(target.identity), "%s", target_path);
  }
  FileCompare_RunPair(ctx, &source, &target, FALSE);
}
