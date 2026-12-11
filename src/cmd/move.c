/***************************************************************************
 *
 * src/cmd/move.c
 * Move files
 *
 ***************************************************************************/

#include "ytnova_cmd.h"
#include "ytnova_appstate_volume.h"
#include "ytnova_fs.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

#define FILE_SEPARATOR_CHAR '/'
#define FILE_SEPARATOR_STRING "/"

#define ESCAPE goto FNC_XIT

static int Move(ViewContext *ctx, char *to_path, char *from_path);

static int MoveCopyThenDelete(ViewContext *ctx, Statistic *source_stats,
                              FileEntry *source, const CopyRequest *request,
                              FileEntry **new_fe_ptr, BOOL *source_removed) {
  CopyOutcome outcome = CopyFileDetailed(ctx, source_stats, source, request);
  int force_delete = 1;

  if (outcome == COPY_SKIPPED)
    return 0;
  if (outcome != COPY_APPLIED)
    return -1;
  if (DeleteFile(ctx, source, &force_delete, source_stats,
                 request->choice_cb) != 0)
    return -1;

  *new_fe_ptr = NULL;
  *source_removed = TRUE;
  return 0;
}

static int MoveLogDestination(ViewContext *ctx, const char *to_path,
                               const char *to_file, DirEntry *dest_dir_entry,
                               Statistic *target_stats_ptr,
                               const Statistic *source_stats,
                               FileEntry **new_fe_ptr) {
  long long file_size;
  FileEntry *fen_ptr;
  struct stat stat_struct;

  if (STAT_(to_path, &stat_struct)) {
    /* ERROR_MSG( "Stat Failed*ABORT" ); */
    exit(1);
  }

  file_size = stat_struct.st_size;

  /* Update Total Stats for TARGET volume */
  if (!AppStateCommitDirEntryTotalPayload(
          dest_dir_entry, dest_dir_entry->total_files + 1,
          dest_dir_entry->total_bytes + file_size)) {
    return -1;
  }

  if (target_stats_ptr) {
    target_stats_ptr->disk_total_bytes += file_size;
    target_stats_ptr->disk_total_files++;
  }

  /* Create File Entry manually */
  /* FIX: Added +1 to allocation for null terminator */
  fen_ptr = (FileEntry *)xmalloc(sizeof(FileEntry) + strlen(to_file) + 1);

  {
    size_t name_capacity = strlen(to_file) + 1;
    int written_name = snprintf(fen_ptr->name, name_capacity, "%s", to_file);
    if (written_name < 0 || (size_t)written_name >= name_capacity) {
      free(fen_ptr);
      return -1;
    }
  }

  (void)memcpy(&fen_ptr->stat_struct, &stat_struct, sizeof(stat_struct));

  fen_ptr->dir_entry = dest_dir_entry;
  fen_ptr->tagged = FALSE;
  fen_ptr->matching =
      Match(fen_ptr, target_stats_ptr ? target_stats_ptr : source_stats);

  /* Update Matching Stats for TARGET volume */
  if (fen_ptr->matching) {
    if (!AppStateCommitDirEntryMatchingPayload(
            dest_dir_entry, dest_dir_entry->matching_files + 1,
            dest_dir_entry->matching_bytes + file_size)) {
      free(fen_ptr);
      return -1;
    }
    if (target_stats_ptr) {
      target_stats_ptr->disk_matching_bytes += file_size;
      target_stats_ptr->disk_matching_files++;
    }
  }

  /* Link into list (Head) */
  fen_ptr->next = dest_dir_entry->file;
  fen_ptr->prev = NULL;
  if (dest_dir_entry->file)
    dest_dir_entry->file->prev = fen_ptr;
  dest_dir_entry->file = fen_ptr;
  *new_fe_ptr = fen_ptr;

  /* Force refresh if we modified the tree structure or contents */
  /* refresh_dirwindow = TRUE; */
  return 0;
}

static int MoveResolveConflict(ViewContext *ctx, const Statistic *stats,
                                const FileEntry *source, const char *destination,
                                int *mode_flags, ConflictCallback callback) {
  TransferConflictRequest request;

  if (TransferEndpoint_FromFile(&request.source, stats, source) != 0 ||
      TransferEndpoint_FromDisk(&request.destination, destination) != 0) {
    MESSAGE(ctx, "Cannot resolve transfer conflict endpoints");
    return CONFLICT_ABORT;
  }
  return callback(ctx, &request, mode_flags);
}

static Statistic *MoveResolveTargetStats(ViewContext *ctx, const char *path,
                                          Statistic *source_stats) {
  struct Volume *volume = Volume_GetByPath(ctx, path);

  if (volume)
    return &volume->vol_stats;
  if (source_stats->tree &&
      strncmp(source_stats->tree->name, path, strlen(source_stats->tree->name)) == 0)
    return source_stats;
  return NULL;
}

static int MoveFileDetailed(ViewContext *ctx, FileEntry *fe_ptr,
                            const CopyRequest *request,
                            FileEntry **new_fe_ptr, BOOL *source_removed) {
  const char *to_file = request->to_file;
  DirEntry *dest_dir_entry = request->dest_dir_entry;
  const char *to_dir_path = request->to_dir_path;
  int *dir_create_mode = request->dir_create_mode;
  int *overwrite_mode = request->overwrite_mode;
  ConflictCallback cb = request->conflict_cb;
  ChoiceCallback choice_cb = request->choice_cb;
  DirEntry *de_ptr;
  char from_path[PATH_LENGTH + 1];
  char to_path[PATH_LENGTH + 1];
  FileEntry *dest_file_entry;
  int result;
  char abs_path[PATH_LENGTH + 1];
  char from_dir[PATH_LENGTH + 1];
  int force = 1; /* Force delete for overwrite */
  int conflict_res;
  int written;

  /* Context-Aware Variables */
  DirEntry *target_tree = NULL;
  Statistic *target_stats_ptr = NULL;
  Statistic *s = &ctx->active->vol->vol_stats;

  result = -1;
  *new_fe_ptr = fe_ptr;
  *source_removed = FALSE;
  de_ptr = fe_ptr->dir_entry;

  (void)GetPath(de_ptr, from_dir); /* Get clean source directory path */
  if (Path_Join(from_path, sizeof(from_path), from_dir, fe_ptr->name) != 0) {
    return -1;
  }

  /* Construct base destination path */
  if (Path_Join(to_path, sizeof(to_path), to_dir_path, "") != 0) {
    return -1;
  }

  /* Handle relative path: make absolute based on source directory */
  if (*to_path != FILE_SEPARATOR_CHAR) {
    if (Path_Join(abs_path, sizeof(abs_path), from_dir, to_path) != 0) {
      return -1;
    }
    written = snprintf(to_path, sizeof(to_path), "%s", abs_path);
    if (written < 0 || (size_t)written >= sizeof(to_path)) {
      return -1;
    }
  }

  target_stats_ptr = MoveResolveTargetStats(ctx, to_path, s);
  target_tree = target_stats_ptr ? target_stats_ptr->tree : NULL;

  TransferArchiveDestination archive_target;
  int archive_destination = TransferResolveArchiveDestination(
      to_path, target_stats_ptr, &archive_target);
  if (archive_destination < 0) {
    MESSAGE(ctx, "Cannot inspect archive destination");
    return -1;
  }
  if ((s->log_mode != DISK_MODE && s->log_mode != USER_MODE) ||
      archive_destination == TRANSFER_DESTINATION_ARCHIVE) {
    int copy_dir_create_mode = dir_create_mode ? *dir_create_mode : 0;
    int copy_overwrite_mode = overwrite_mode ? *overwrite_mode : 0;
    CopyRequest copy_request = {to_file, dest_dir_entry, to_dir_path, FALSE,
                           &copy_dir_create_mode, &copy_overwrite_mode, cb,
                           choice_cb};

    result = MoveCopyThenDelete(ctx, s, fe_ptr, &copy_request,
                                new_fe_ptr, source_removed);
    if (dir_create_mode)
      *dir_create_mode = copy_dir_create_mode;
    if (overwrite_mode)
      *overwrite_mode = copy_overwrite_mode;
    return result;
  }

  /* Ensure the destination directory exists */
  {
    BOOL created = FALSE;
    /* FIX: Pass &dest_dir_entry to update the pointer */
    if (EnsureDirectoryExists(ctx, to_path, target_tree, &created,
                              &dest_dir_entry, dir_create_mode,
                              choice_cb) == -1) {
      return -1;
    }
    /* if (created) refresh_dirwindow = TRUE; */
  }

  {
    if (Path_Join(abs_path, sizeof(abs_path), to_path, to_file) != 0) {
      return -1;
    }
    written = snprintf(to_path, sizeof(to_path), "%s", abs_path);
    if (written < 0 || (size_t)written >= sizeof(to_path)) {
      return -1;
    }
  }

  if (!strcmp(to_path, from_path)) {
    /* MESSAGE( "Can't move file into itself" ); */
    ESCAPE;
  }

  if (access(from_path, W_OK)) {
    /* MESSAGE( "Unmoveable file*\"%s\"*%s", from_path, strerror(errno) ); */
    ESCAPE;
  }

  if (dest_dir_entry) {
    /* destination is in sub-tree */
    /*----------------------------*/

    (void)GetFileEntry(dest_dir_entry, to_file, &dest_file_entry);

    if (dest_file_entry) {
      /* file exists */
      /*-------------*/
      if (!(overwrite_mode && *overwrite_mode == CONFLICT_ALL) && cb) {
        conflict_res = MoveResolveConflict(ctx, s, fe_ptr, to_path,
                                            overwrite_mode, cb);
        if (conflict_res == CONFLICT_ABORT) {
          result = -1;
          ESCAPE;
        }
        if (conflict_res == CONFLICT_SKIP) {
          result = 0; /* Success code, but skipped */
          ESCAPE;
        }
      }

      (void)DeleteFile(
          ctx, dest_file_entry,
          (overwrite_mode && (*overwrite_mode == 1 || *overwrite_mode == 2))
              ? &force
              : NULL,
          target_stats_ptr ? target_stats_ptr : s, choice_cb);
    }
  } else {
    int existing_fd = open(to_path, O_RDONLY);
    if (existing_fd >= 0) {
      close(existing_fd);

      if (!(overwrite_mode && *overwrite_mode == CONFLICT_ALL) && cb) {
        conflict_res = MoveResolveConflict(ctx, s, fe_ptr, to_path,
                                            overwrite_mode, cb);
        if (conflict_res == CONFLICT_ABORT) {
          result = -1;
          ESCAPE;
        }
        if (conflict_res == CONFLICT_SKIP) {
          result = 0; /* Success code, but skipped */
          ESCAPE;
        }
      }

      if (unlink(to_path)) {
        /* MESSAGE( "Can't unlink*\"%s\"*%s", to_path, strerror(errno) ); */
        ESCAPE;
      }
    } else if (errno != ENOENT) {
      ESCAPE;
    }
  }

  if (!Move(ctx, to_path, from_path)) {
    /* File moved */
    /*-----------*/

    /* Remove original from tree */
    /*---------------------------*/

    (void)RemoveFile(ctx, fe_ptr, s);
    *new_fe_ptr = NULL;
    *source_removed = TRUE;

    if (dest_dir_entry &&
        MoveLogDestination(ctx, to_path, to_file, dest_dir_entry,
                            target_stats_ptr, s, new_fe_ptr) != 0)
      ESCAPE;

    (void)GetAvailBytes(&s->disk_space, s);

    result = 0;
  }

FNC_XIT:

  return (result);
}

int MoveFile(ViewContext *ctx, FileEntry *fe_ptr, const char *to_file,
             DirEntry *dest_dir_entry, const char *to_dir_path,
             FileEntry **new_fe_ptr, int *dir_create_mode, int *overwrite_mode,
             ConflictCallback cb, ChoiceCallback choice_cb) {
  CopyRequest request = {to_file, dest_dir_entry, to_dir_path, FALSE,
                         dir_create_mode, overwrite_mode, cb, choice_cb};
  BOOL source_removed;

  return MoveFileDetailed(ctx, fe_ptr, &request, new_fe_ptr, &source_removed);
}

static int Move(ViewContext *ctx, char *to_path, char *from_path) {
  const Statistic *s = &ctx->active->vol->vol_stats;

  if (!strcmp(to_path, from_path)) {
    /* MESSAGE( "Can't move file into itself" ); */
    return (-1);
  }

  /* Try atomic rename first */
  if (rename(from_path, to_path) == 0) {
    return 0;
  }

  /* Handle Cross-Device link error by copying and deleting */
  if (errno == EXDEV) {
    if (CopyFileContent(ctx, to_path, from_path, s) == 0) {
      if (unlink(from_path) == 0) {
        return 0;
      } else {
        /* MESSAGE( "Move failed during unlink*\"%s\"*%s", from_path,
         * strerror(errno) ); */
        return -1;
      }
    } else {
      /* Copy failed, error message already shown by CopyFileContent */
      return -1;
    }
  }

  /* Fallback for other errors (e.g. permission denied) */
  /* MESSAGE( "Can't move (rename) \"%s\"*to \"%s\"*%s", from_path, to_path,
   * strerror(errno) ); */
  return (-1);
}

int MoveTaggedFiles(ViewContext *ctx, FileEntry *fe_ptr,
                    WalkingPackage *walking_package) {
  int result = -1;
  char new_name[PATH_LENGTH + 1];

  walking_package->new_fe_ptr = fe_ptr;

  if (BuildFilename(fe_ptr->name, walking_package->function_data.mv.to_file,
                    new_name) == 0)

  {
    if (*new_name == '\0') {
      /* MESSAGE( "Can't move file to*empty name" ); */
    } else {
      const char *to_path = walking_package->function_data.mv.to_path;
      DirEntry *dest_dir_entry =
          walking_package->function_data.mv.dest_dir_entry;
      FileEntry *new_fe_ptr;
      int *dir_create_mode = &walking_package->function_data.mv.dir_create_mode;
      int *overwrite_mode = &walking_package->function_data.mv.overwrite_mode;
      ChoiceCallback choice_cb =
          (ChoiceCallback)walking_package->function_data.mv.choice_cb;

      /* Since we decoupled, we assume the conflict callback is set in
       * walking_package. */
      ConflictCallback cb =
          (ConflictCallback)walking_package->function_data.mv.conflict_cb;

      CopyRequest request = {new_name, dest_dir_entry, to_path, FALSE,
                             dir_create_mode, overwrite_mode, cb, choice_cb};
      BOOL source_removed;

      result = MoveFileDetailed(ctx, fe_ptr, &request, &new_fe_ptr,
                                &source_removed);
      /* Destination entries belong to their directory, not the source view. */
      if (source_removed)
        walking_package->new_fe_ptr = NULL;
    }
  }

  return (result);
}
