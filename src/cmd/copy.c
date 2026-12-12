/***************************************************************************
 *
 * src/cmd/copy.c
 * Copy files and directories
 *
 ***************************************************************************/

#include "ytnova_cmd.h"
#include "ytnova_appstate_volume.h"
#include "ytnova_fs.h"
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

#define FILE_SEPARATOR_CHAR '/'
#define FILE_SEPARATOR_STRING "/"
#define ESCAPE goto FNC_XIT

#define DISK_MODE 0
#define ARCHIVE_MODE 2
#define USER_MODE 3

#define COPY_CONFLICT_ABORTED (-2)

static int CopyArchiveFile(ViewContext *ctx, char *to_path,
                           const char *from_path,
                           const Statistic *s);
typedef struct CopyTargetContext {
  DirEntry *dest_dir_entry;
  struct Volume *target_vol;
  DirEntry *target_tree;
  Statistic *target_stats;
} CopyTargetContext;
typedef struct CopyOperation {
  ViewContext *ctx;
  Statistic *source_stats;
  FileEntry *source_file;
  CopyTargetContext target;
  const char *to_file;
  int *dir_create_mode;
  int *overwrite_mode;
  ConflictCallback conflict_cb;
  ChoiceCallback choice_cb;
  BOOL path_copy;
  char from_path[PATH_LENGTH + 1];
  char from_dir[PATH_LENGTH + 1];
  char to_path[PATH_LENGTH + 1];
  char abs_path[PATH_LENGTH + 1];
  char alternate_name[PATH_LENGTH + 1];
} CopyOperation;

#define COPY_ARCHIVE_SKIPPED 2
#define COPY_GENERATED 3

static int CopyAssignPath(char *dest, size_t dest_size, const char *src) {
  int written = snprintf(dest, dest_size, "%s", src);

  if (written < 0 || (size_t)written >= dest_size) {
    return -1;
  }

  return 0;
}

static void CopyResolveTargetContext(CopyOperation *op, const char *path) {
  op->target.target_vol = Volume_GetByPath(op->ctx, path);
  if (op->target.target_vol) {
    op->target.target_tree = op->target.target_vol->vol_stats.tree;
    op->target.target_stats = &op->target.target_vol->vol_stats;
    return;
  }

  if (op->source_stats->tree &&
      strncmp(op->source_stats->tree->name, path,
              strlen(op->source_stats->tree->name)) ==
          0) {
    op->target.target_tree = op->source_stats->tree;
    op->target.target_stats = op->source_stats;
  } else {
    op->target.target_tree = NULL;
    op->target.target_stats = NULL;
  }
}

static int CopyPrepareArchiveSourceDestination(CopyOperation *op,
                                               const char *to_dir_path) {
  if (op->path_copy) {
    char root_path[PATH_LENGTH + 1];
    char full_dest_path[PATH_LENGTH + 1];
    char *rel_path;

    GetPath(op->source_stats->tree, root_path);
    if (strncmp(op->from_dir, root_path, strlen(root_path)) == 0) {
      rel_path = op->from_dir + strlen(root_path);
      if (!root_path[0] || (*rel_path && *rel_path != FILE_SEPARATOR_CHAR &&
                            strcmp(root_path, FILE_SEPARATOR_STRING)))
        return -1;
      if (*rel_path == FILE_SEPARATOR_CHAR)
        rel_path++;
    } else {
      return -1;
    }

    if (Path_Join(full_dest_path, sizeof(full_dest_path), to_dir_path, rel_path) !=
        0) {
      return -1;
    }

    if (CopyAssignPath(op->to_path, sizeof(op->to_path), full_dest_path) != 0) {
      return -1;
    }
    op->path_copy = FALSE;
    return 0;
  }

  if (CopyAssignPath(op->to_path, sizeof(op->to_path), to_dir_path) != 0) {
    return -1;
  }
  op->path_copy = FALSE;
  return 0;
}

static int CopyPrepareInitialDestination(CopyOperation *op,
                                         const char *to_dir_path) {
  if (op->source_stats->log_mode != DISK_MODE &&
      op->source_stats->log_mode != USER_MODE) {
    return CopyPrepareArchiveSourceDestination(op, to_dir_path);
  }

  *op->to_path = '\0';
  if (strcmp(to_dir_path, FILE_SEPARATOR_STRING) == 0) {
    return 0;
  }

  return CopyAssignPath(op->to_path, sizeof(op->to_path), to_dir_path);
}

static int CopyApplyPathCopy(CopyOperation *op) {
  if (!op->path_copy) {
    return 0;
  }

  {
    char root_path[PATH_LENGTH + 1];
    char src_path[PATH_LENGTH + 1];
    char *rel_path;

    GetPath(op->source_stats->tree, root_path);
    GetPath(op->source_file->dir_entry, src_path);

    if (strncmp(src_path, root_path, strlen(root_path)) == 0) {
      rel_path = src_path + strlen(root_path);
      if (!root_path[0] || (*rel_path && *rel_path != FILE_SEPARATOR_CHAR &&
                            strcmp(root_path, FILE_SEPARATOR_STRING)))
        return -1;
      if (*rel_path == FILE_SEPARATOR_CHAR)
        rel_path++;
    } else {
      return -1;
    }

    if (Path_Join(op->abs_path, sizeof(op->abs_path), op->to_path, rel_path) !=
            0 ||
        Path_Join(op->to_path, sizeof(op->to_path), op->abs_path, "") != 0) {
      return -1;
    }
  }

  if (*op->to_path != FILE_SEPARATOR_CHAR) {
    if (Path_Join(op->abs_path, sizeof(op->abs_path), op->from_dir,
                  op->to_path) != 0 ||
        CopyAssignPath(op->to_path, sizeof(op->to_path), op->abs_path) != 0) {
      return -1;
    }
  }

  return 0;
}

static int CopyNormalizeDestinationPath(CopyOperation *op) {
  if (Path_Join(op->abs_path, sizeof(op->abs_path), op->to_path, "") != 0 ||
      CopyAssignPath(op->to_path, sizeof(op->to_path), op->abs_path) != 0) {
    return -1;
  }

  if (*op->to_path == FILE_SEPARATOR_CHAR) {
    return 0;
  }

  if (Path_Join(op->abs_path, sizeof(op->abs_path), op->from_dir,
                op->to_path) != 0 ||
      CopyAssignPath(op->to_path, sizeof(op->to_path), op->abs_path) != 0) {
    return -1;
  }

  return 0;
}

static int CopyPrepareArchiveSourceFile(CopyOperation *op,
                                        const char **archive_src_path,
                                        char *extracted_path,
                                        size_t extracted_path_size,
                                        BOOL *extracted_from_archive) {
  *archive_src_path = op->from_path;
  *extracted_from_archive = FALSE;
  extracted_path[0] = '\0';

  if (op->source_stats->log_mode == DISK_MODE ||
      op->source_stats->log_mode == USER_MODE) {
    return 0;
  }

#ifdef HAVE_LIBARCHIVE
  {
    int fd_tmp;

    if (!Path_CreateTempFile(extracted_path, extracted_path_size,
                             "ytnova_copy_", FALSE, &fd_tmp)) {
      return -1;
    }
    close(fd_tmp);

    if (ExtractArchiveNode(op->source_stats->log_path, op->from_path,
                           extracted_path,
                           op->ctx ? op->ctx->hook_archive_callback : NULL,
                           op->ctx) != 0) {
      (void)unlink(extracted_path);
      return -1;
    }
  }

  *archive_src_path = extracted_path;
  *extracted_from_archive = TRUE;
  return 0;
#else
  (void)op;
  return -1;
#endif
}

#ifdef HAVE_LIBARCHIVE
static BOOL CopyArchiveIsSameMember(const CopyOperation *op,
                                    const TransferArchiveDestination *target,
                                    const char *member) {
  struct stat source_container;
  struct stat target_container;
  char source_root[PATH_LENGTH + 1];
  const char *source_member;
  size_t root_length;

  if (op->source_stats->log_mode != ARCHIVE_MODE ||
      stat(op->source_stats->log_path, &source_container) != 0 ||
      stat(target->log_path, &target_container) != 0 ||
      source_container.st_dev != target_container.st_dev ||
      source_container.st_ino != target_container.st_ino)
    return FALSE;
  GetPath(op->source_stats->tree, source_root);
  root_length = strlen(source_root);
  if (strncmp(op->from_path, source_root, root_length) != 0 ||
      op->from_path[root_length] != FILE_SEPARATOR_CHAR)
    return FALSE;
  source_member = op->from_path + root_length + 1;
  return strcmp(source_member, member) == 0;
}

static int CopyArchiveConflict(CopyOperation *op,
                                const TransferArchiveDestination *target,
                                const char *member) {
  struct stat metadata;
  ArchiveEntryStatus status;
  TransferEndpoint destination;

  if (CopyArchiveIsSameMember(op, target, member)) {
    MESSAGE(op->ctx, "Cannot copy a file onto itself");
    return -1;
  }
  status = Archive_ProbeEntry(target->log_path, member, &metadata,
                              op->ctx ? op->ctx->hook_archive_callback : NULL,
                              op->ctx);
  if (status == ARCHIVE_ENTRY_CANCELLED)
    return COPY_CONFLICT_ABORTED;
  if (status == ARCHIVE_ENTRY_ERROR) {
    MESSAGE(op->ctx, "Cannot inspect archive destination");
    return -1;
  }
  if (status == ARCHIVE_ENTRY_ABSENT)
    return 0;
  if (S_ISDIR(metadata.st_mode)) {
    MESSAGE(op->ctx, "Cannot replace an archive directory with a file");
    return -1;
  }
  if (!S_ISREG(metadata.st_mode) && !S_ISLNK(metadata.st_mode)) {
    MESSAGE(op->ctx, "Unsupported archive destination type");
    return -1;
  }
  if (TransferEndpoint_FromArchive(&destination, target->log_path, member,
                                    target->root_path, &metadata) != 0)
    return -1;
  if (!op->conflict_cb &&
      !(op->overwrite_mode && *op->overwrite_mode == CONFLICT_ALL))
    return -1;
  if (op->overwrite_mode && *op->overwrite_mode == CONFLICT_ALL)
    return 0;
  TransferConflictRequest request;
  if (TransferEndpoint_FromFile(&request.source, op->source_stats,
                                 op->source_file) != 0) {
    MESSAGE(op->ctx, "Cannot resolve transfer conflict endpoints");
    return -1;
  }
  request.destination = destination;
  op->alternate_name[0] = '\0';
  request.alternate_name =
      request.source.metadata_known && S_ISREG(request.source.metadata.st_mode) &&
              S_ISREG(metadata.st_mode)
          ? op->alternate_name : NULL;
  int decision = op->conflict_cb(op->ctx, &request, op->overwrite_mode);

  if (decision == CONFLICT_ABORT)
    return COPY_CONFLICT_ABORTED;
  if (decision == CONFLICT_GENERATED)
    return request.alternate_name ? COPY_GENERATED : -1;
  return decision == CONFLICT_SKIP ? COPY_ARCHIVE_SKIPPED : 0;
}
#endif

static BOOL CopyArchiveOwnerMatches(const Statistic *owner,
                                     const TransferArchiveDestination *target) {
  struct stat owner_identity;
  struct stat target_identity;
  char *canonical;
  BOOL matches;

  if (!owner || owner->log_mode != ARCHIVE_MODE || !owner->tree ||
      stat(owner->log_path, &owner_identity) != 0 ||
      stat(target->log_path, &target_identity) != 0 ||
      owner_identity.st_dev != target_identity.st_dev ||
      owner_identity.st_ino != target_identity.st_ino)
    return FALSE;
  canonical = realpath(owner->log_path, NULL);
  matches = canonical && strcmp(canonical, target->log_path) == 0;
  free(canonical);
  return matches;
}

static void CopyBindArchiveOwner(CopyOperation *op,
                                  const TransferArchiveDestination *target) {
  struct Volume *volume;
  struct Volume *next;

  if (CopyArchiveOwnerMatches(op->target.target_stats, target))
    return;
  op->target.target_stats = NULL;
  op->target.target_tree = NULL;
  op->target.target_vol = NULL;
  HASH_ITER(hh, op->ctx->volumes_head, volume, next) {
    if (CopyArchiveOwnerMatches(&volume->vol_stats, target)) {
      op->target.target_vol = volume;
      op->target.target_stats = &volume->vol_stats;
      op->target.target_tree = volume->vol_stats.tree;
      return;
    }
  }
}

#ifdef HAVE_LIBARCHIVE
static BOOL CopyStartArchiveProgress(CopyOperation *op, const char *member) {
  if (!op->ctx || op->ctx->progress.active ||
      !op->ctx->hook_progress_start || !op->ctx->hook_progress_finish)
    return FALSE;

  long long progress_total = 0;
  unsigned int progress_items = 0;

  if (op->target.target_stats &&
      op->target.target_stats->disk_total_bytes >= 0 &&
      op->source_file->stat_struct.st_size >= 0) {
    long long source_bytes = op->source_file->stat_struct.st_size;

    progress_total = op->target.target_stats->disk_total_bytes;
    if (source_bytes <= LLONG_MAX - progress_total)
      progress_total += source_bytes;
    else
      progress_total = 0;
    if (progress_total > 0 &&
        op->source_stats->log_mode == ARCHIVE_MODE) {
      if (source_bytes <= LLONG_MAX - progress_total)
        progress_total += source_bytes;
      else
        progress_total = 0;
    }
  }
  if (op->target.target_stats) {
    progress_items = op->target.target_stats->archive_member_count;
    if (progress_items < UINT_MAX)
      progress_items++;
    if (op->source_stats->log_mode == ARCHIVE_MODE &&
        progress_items < UINT_MAX)
      progress_items++;
  }
  op->ctx->hook_progress_start(op->ctx, "ARCHIVE COPY", op->from_path,
                               member, progress_total,
                               progress_items);
  return TRUE;
}

static int CopyWriteArchiveMember(CopyOperation *op,
                                  const TransferArchiveDestination *target,
                                  const char *member, ArchiveAddMode mode) {
  struct stat archive_entry_stat;
  const char *archive_src_path;
  char extracted_path[PATH_LENGTH + 1];
  BOOL extracted_from_archive;
  BOOL owns_progress = CopyStartArchiveProgress(op, member);
  int result = -1;

  if (CopyPrepareArchiveSourceFile(op, &archive_src_path, extracted_path,
                                   sizeof(extracted_path),
                                   &extracted_from_archive) != 0)
    goto finished;
  if (STAT_(archive_src_path, &archive_entry_stat) != 0)
    goto finished;
  if (!S_ISREG(archive_entry_stat.st_mode)) {
    if (op->ctx && op->ctx->hook_archive_callback)
      (void)op->ctx->hook_archive_callback(
          ARCHIVE_STATUS_ERROR, "Error writing new archive entry", 0, 0,
          op->ctx);
    goto finished;
  }

  result = Archive_AddFile(
      target->log_path, archive_src_path, member, mode,
      op->ctx ? op->ctx->hook_archive_callback : NULL, op->ctx);
  if (result != 0) {
    DEBUG_LOG("CopyFile Archive_AddFile failed: archive=%s entry=%s",
              target->log_path, member);
  } else if (op->target.target_stats &&
             op->target.target_stats->log_mode == ARCHIVE_MODE &&
             op->target.target_stats->tree) {
    result = ArchiveUpsertFileEntry(op->ctx, op->target.target_stats->tree,
                                     member, &archive_entry_stat,
                                     op->target.target_stats);
  }
finished:
  if (extracted_from_archive)
    (void)unlink(extracted_path);
  if (owns_progress && op->ctx && op->ctx->hook_progress_finish)
    op->ctx->hook_progress_finish(op->ctx);
  return result;
}

static int CopyArchiveMemberPath(const TransferArchiveDestination *target,
                                  const char *name, char *member) {
  char relative[PATH_LENGTH + 1];

  return Path_Join(relative, sizeof(relative), target->member_directory, name) != 0 ||
         Archive_ValidateInternalPath(relative, member, PATH_LENGTH + 1) != 0
             ? -1 : 0;
}
#endif

static int CopyTryArchiveDestination(CopyOperation *op) {
#ifdef HAVE_LIBARCHIVE
  TransferArchiveDestination target;
  char member[PATH_LENGTH + 1], alternate[PATH_LENGTH + 1];
  int resolved = TransferResolveArchiveDestination(
      op->to_path, op->target.target_stats, &target);

  if (resolved < 0) {
    MESSAGE(op->ctx, "Cannot inspect archive destination");
    return -1;
  }
  if (resolved == TRANSFER_DESTINATION_FILESYSTEM)
    return 0;
  if (!(target.capabilities & ARCHIVE_CAP_ADD)) {
    MESSAGE(op->ctx, "Archive destination does not support adding files");
    return -1;
  }
  CopyBindArchiveOwner(op, &target);
  if (CopyArchiveMemberPath(&target, op->to_file, member) != 0) {
    MESSAGE(op->ctx, "Unsafe archive internal path requested");
    return -1;
  }
  for (;;) {
    int conflict = CopyArchiveConflict(op, &target, member);

    if (conflict <= -1 || conflict == COPY_ARCHIVE_SKIPPED)
      return conflict;
    if (conflict != COPY_GENERATED)
      return CopyWriteArchiveMember(op, &target, member, ARCHIVE_REPLACE_FILE) == 0 ? 1 : -1;
    if (!op->alternate_name[0] || strchr(op->alternate_name, FILE_SEPARATOR_CHAR) ||
        CopyArchiveMemberPath(&target, op->alternate_name, alternate) != 0) {
      MESSAGE(op->ctx, "Unsafe archive internal path requested");
      continue;
    }
    int result = CopyWriteArchiveMember(op, &target, alternate, ARCHIVE_ADD_NEW_FILE);
    if (result == 0)
      return 1;
    if (result != ARCHIVE_MEMBER_EXISTS) {
      if (result == ARCHIVE_DESTINATION_CHANGED)
        MESSAGE(op->ctx, "Archive destination changed before publication");
      return -1;
    }
    MESSAGE(op->ctx, "That filename already exists");
  }
#else
  (void)op;
  return 0;
#endif
}

static int CopyEnsureFilesystemDestination(CopyOperation *op) {
  BOOL created = FALSE;
  DirEntry *tmp_dest_dir_entry = op->target.dest_dir_entry;

  if (EnsureDirectoryExists(op->ctx, op->to_path, op->target.target_tree,
                            &created, &tmp_dest_dir_entry, op->dir_create_mode,
                            op->choice_cb) == -1) {
    return -1;
  }

  op->target.dest_dir_entry = tmp_dest_dir_entry;
  return 0;
}

static int CopyResolveFilesystemConflict(CopyOperation *op) {
  int decision;
  DiskConflictOptions options = {op->to_path, op->alternate_name,
                                 op->overwrite_mode, op->conflict_cb,
                                 GENERATED_COPY};

  if ((op->overwrite_mode && *op->overwrite_mode == CONFLICT_ALL) ||
      !op->conflict_cb)
    return 0;
  decision = ResolveDiskTransferConflict(op->ctx, op->source_stats,
                                         op->source_file, &options);
  if (decision == CONFLICT_ABORT)
    return COPY_CONFLICT_ABORTED;
  if (decision == CONFLICT_SKIP)
    return 1;
  if (decision == CONFLICT_GENERATED) {
    op->to_file = op->alternate_name;
    return COPY_GENERATED;
  }
  return 0;
}

static int CopyReplaceExistingDestination(CopyOperation *op) {
  if (op->target.dest_dir_entry) {
    FileEntry *dest_file_entry;
    int conflict_res;

    (void)GetFileEntry(op->target.dest_dir_entry, (char *)op->to_file,
                       &dest_file_entry);
    if (!dest_file_entry) {
      return 0;
    }

    conflict_res = CopyResolveFilesystemConflict(op);
    if (conflict_res != 0) {
      return conflict_res;
    }

    (void)DeleteFile(op->ctx, dest_file_entry, op->overwrite_mode,
                     op->target.target_tree ? op->target.target_stats
                                            : &op->ctx->active->vol->vol_stats,
                     op->choice_cb);
    return 0;
  }

  {
    int existing_fd = open(op->to_path, O_RDONLY);
    int conflict_res;

    if (existing_fd < 0) {
      if (errno == ENOENT) {
        return 0;
      }
      return -1;
    }
    close(existing_fd);

    conflict_res = CopyResolveFilesystemConflict(op);
    if (conflict_res != 0) {
      return conflict_res;
    }

    if (unlink(op->to_path)) {
      return -1;
    }
  }

  return 0;
}

static void CopyApplyDestinationStats(CopyOperation *op, long long file_size,
                                      BOOL matching) {
  if (op->target.target_stats) {
    op->target.target_stats->disk_total_bytes += file_size;
    op->target.target_stats->disk_total_files++;
  } else {
    op->source_stats->disk_total_bytes += file_size;
    op->source_stats->disk_total_files++;
  }

  if (!matching) {
    return;
  }

  if (op->target.target_stats) {
    op->target.target_stats->disk_matching_bytes += file_size;
    op->target.target_stats->disk_matching_files++;
  } else {
    op->source_stats->disk_matching_bytes += file_size;
    op->source_stats->disk_matching_files++;
  }
}

static FileEntry *CopyCreateDestinationEntry(CopyOperation *op,
                                             const struct stat *stat) {
  FileEntry *fen_ptr;

  if (!op->target.dest_dir_entry) {
    return NULL;
  }

  fen_ptr = (FileEntry *)xmalloc(sizeof(FileEntry) + strlen(op->to_file) + 1);
  {
    size_t name_capacity = strlen(op->to_file) + 1;
    int written = snprintf(fen_ptr->name, name_capacity, "%s", op->to_file);
    if (written < 0 || (size_t)written >= name_capacity) {
      free(fen_ptr);
      return NULL;
    }
  }

  (void)memcpy(&fen_ptr->stat_struct, stat, sizeof(*stat));
  fen_ptr->dir_entry = op->target.dest_dir_entry;
  fen_ptr->tagged = FALSE;
  fen_ptr->matching = Match(fen_ptr, op->source_stats);
  return fen_ptr;
}

static void CopyLinkDestinationEntry(CopyOperation *op, FileEntry *fen_ptr) {
  fen_ptr->next = op->target.dest_dir_entry->file;
  fen_ptr->prev = NULL;
  if (op->target.dest_dir_entry->file)
    op->target.dest_dir_entry->file->prev = fen_ptr;
  op->target.dest_dir_entry->file = fen_ptr;
}

CopyOutcome CopyFileDetailed(ViewContext *ctx, Statistic *statistic_ptr,
                             FileEntry *fe_ptr, const CopyRequest *request) {
  CopyOperation op;
  FileEntry *fen_ptr;
  long long file_size;
  struct stat stat_struct;
  int replace_result;
  CopyOutcome result = COPY_FAILED;

  op.ctx = ctx;
  op.source_stats = statistic_ptr;
  op.source_file = fe_ptr;
  op.target.dest_dir_entry = request->dest_dir_entry;
  op.target.target_vol = NULL;
  op.target.target_tree = NULL;
  op.target.target_stats = NULL;
  op.to_file = request->to_file;
  op.dir_create_mode = request->dir_create_mode;
  op.overwrite_mode = request->overwrite_mode;
  op.conflict_cb = request->conflict_cb;
  op.choice_cb = request->choice_cb;
  op.path_copy = request->path_copy;

  (void)GetFileNamePath(fe_ptr, op.from_path);
  (void)GetPath(fe_ptr->dir_entry, op.from_dir);

  DEBUG_LOG("CopyFile starting: from_path=%s, to_file=%s, to_dir_path=%s",
            op.from_path, request->to_file, request->to_dir_path);

  if (CopyPrepareInitialDestination(&op, request->to_dir_path) != 0) {
    return result;
  }
  CopyResolveTargetContext(&op, op.to_path);

  if (CopyApplyPathCopy(&op) != 0 || CopyNormalizeDestinationPath(&op) != 0) {
    return result;
  }

#ifdef HAVE_LIBARCHIVE
  CopyResolveTargetContext(&op, op.to_path);
  int archive_result = CopyTryArchiveDestination(&op);
  if (archive_result < 0) {
    return archive_result == COPY_CONFLICT_ABORTED ? COPY_ABORTED : COPY_FAILED;
  }
  if (archive_result == COPY_ARCHIVE_SKIPPED)
    return COPY_SKIPPED;
  if (archive_result > 0) {
    return COPY_APPLIED;
  }
#endif

  if (CopyEnsureFilesystemDestination(&op) != 0 ||
      Path_Join(op.abs_path, sizeof(op.abs_path), op.to_path, op.to_file) != 0 ||
      CopyAssignPath(op.to_path, sizeof(op.to_path), op.abs_path) != 0) {
    return result;
  }

  DEBUG_LOG("CopyFile final to_path=%s", op.to_path);

  if (!strcmp(op.to_path, op.from_path)) {
    DEBUG_LOG("CopyFile error: to_path == from_path");
    MESSAGE(ctx, "Cannot copy a file onto itself");
    return (result);
  }

  replace_result = CopyReplaceExistingDestination(&op);
  if (replace_result < 0) {
    if (replace_result == COPY_CONFLICT_ABORTED)
      result = COPY_ABORTED;
    ESCAPE;
  }
  if (replace_result > 0 && replace_result != COPY_GENERATED) {
    result = COPY_SKIPPED;
    ESCAPE;
  }

  if (replace_result == COPY_GENERATED ||
      !CopyFileContent(ctx, op.to_path, op.from_path, statistic_ptr)) {
    /* File copied */
    /*-------------*/

    /* Suppress chmod for symbolic links as it targets the link destination */
    if (replace_result != COPY_GENERATED &&
        !S_ISLNK(fe_ptr->stat_struct.st_mode)) {
      if (chmod(op.to_path, fe_ptr->stat_struct.st_mode) == -1) {
        /* WARNING( "Can't chmod file*\"%s\"*to mode %s*IGNORED", to_path,
         * GetAttributes(fe_ptr->stat_struct.st_mode, buffer) ); */
      }
    }

    if (op.target.dest_dir_entry) {
      if (STAT_(op.to_path, &stat_struct)) {
        /* ERROR_MSG( "Stat Failed*ABORT" ); */
        exit(1);
      }

      file_size = stat_struct.st_size;
      if (!AppStateCommitDirEntryTotalPayload(
              op.target.dest_dir_entry, op.target.dest_dir_entry->total_files + 1,
              op.target.dest_dir_entry->total_bytes + file_size)) {
        ESCAPE;
      }

      fen_ptr = CopyCreateDestinationEntry(&op, &stat_struct);
      if (!fen_ptr) {
        ESCAPE;
      }
      if (fen_ptr->matching &&
          !AppStateCommitDirEntryMatchingPayload(
              op.target.dest_dir_entry,
              op.target.dest_dir_entry->matching_files + 1,
              op.target.dest_dir_entry->matching_bytes + file_size)) {
        free(fen_ptr);
        ESCAPE;
      }

      CopyApplyDestinationStats(&op, file_size, fen_ptr->matching);
      CopyLinkDestinationEntry(&op, fen_ptr);
    }

    if (op.target.target_stats) {
      (void)GetAvailBytes(&op.target.target_stats->disk_space,
                          op.target.target_stats);
    } else {
      (void)GetAvailBytes(&statistic_ptr->disk_space, statistic_ptr);
    }

    result = COPY_APPLIED;
  }

FNC_XIT:

  return (result);
}

int CopyFile(ViewContext *ctx, Statistic *statistic_ptr, FileEntry *fe_ptr,
             char *to_file, DirEntry *dest_dir_entry,
             const char *to_dir_path, /* absolute path */
             BOOL path_copy, int *dir_create_mode, int *overwrite_mode,
             ConflictCallback cb, ChoiceCallback choice_cb) {
  CopyRequest request = {to_file, dest_dir_entry, to_dir_path, path_copy,
                         dir_create_mode, overwrite_mode, cb, choice_cb};
  CopyOutcome outcome = CopyFileDetailed(ctx, statistic_ptr, fe_ptr, &request);

  return outcome == COPY_APPLIED || outcome == COPY_SKIPPED ? 0 : -1;
}


int CopyFileContent(ViewContext *ctx, char *to_path, char *from_path,
                    const Statistic *s) {
  int i, o, n;
  char buffer[2048];
  long long bytes_done = 0;
  long long bytes_total = 0;
  BOOL owns_progress = FALSE;
  int result = -1;
  struct stat source_stat;

  if (s->log_mode != DISK_MODE && s->log_mode != USER_MODE)
    return CopyArchiveFile(ctx, to_path, from_path, s);

  {
    char res_from[PATH_LENGTH + 1];
    char res_to[PATH_LENGTH + 1];

    if (realpath(from_path, res_from) && realpath(to_path, res_to)) {
      if (!strcmp(res_from, res_to))
        return -1;
    } else if (!strcmp(to_path, from_path)) {
      return -1;
    }
  }

  i = open(from_path, O_RDONLY);
  if (i == -1)
    return -1;
  if (fstat(i, &source_stat) == 0 && source_stat.st_size > 0)
    bytes_total = source_stat.st_size;

  o = open(to_path, O_CREAT | O_TRUNC | O_WRONLY,
           S_IRUSR | S_IWUSR | S_IRGRP | S_IROTH);
  if (o == -1) {
    (void)close(i);
    return -1;
  }

  if (ctx && !ctx->progress.active && ctx->hook_progress_start &&
      ctx->hook_progress_finish) {
    owns_progress = TRUE;
    ctx->hook_progress_start(ctx, "COPY", from_path, to_path, bytes_total, 0);
  }

  while ((n = read(i, buffer, sizeof(buffer))) > 0) {
    if (write(o, buffer, n) != n)
      goto failed;
    bytes_done += n;
    if (ctx && ctx->progress.active && ctx->hook_progress_update &&
        !ctx->hook_progress_update(ctx, bytes_done, 0))
      goto failed;
  }
  if (n < 0)
    goto failed;

  result = 0;
  goto finished;

failed:
  (void)unlink(to_path);
finished:
  (void)close(i);
  (void)close(o);
  if (ctx && owns_progress)
    ctx->hook_progress_finish(ctx);
  return result;
}

int CopyTaggedFiles(ViewContext *ctx, FileEntry *fe_ptr,
                    WalkingPackage *walking_package) {
  Statistic *s = walking_package->function_data.copy.statistic_ptr;
  BOOL path_copy = walking_package->function_data.copy.path_copy;
  const char *to_path = walking_package->function_data.copy.to_path;
  DirEntry *dest_dir_entry = walking_package->function_data.copy.dest_dir_entry;
  int *dir_create_mode = &walking_package->function_data.copy.dir_create_mode;
  int *overwrite_mode = &walking_package->function_data.copy.overwrite_mode;
  ChoiceCallback choice_cb =
      (ChoiceCallback)walking_package->function_data.copy.choice_cb;

  /* Here we reuse the UI_AskConflict function conceptually by casting or
     passing via struct. Since we decoupled, we assume the UI set the conflict
     and choice callbacks in walking_package.
  */
  ConflictCallback cb =
      (ConflictCallback)walking_package->function_data.copy.conflict_cb;

  char new_name[PATH_LENGTH + 1];
  int result = -1;

  walking_package->new_fe_ptr = fe_ptr; /* unchanged */

  if (BuildFilename(fe_ptr->name, walking_package->function_data.copy.to_file,
                    new_name) == 0) {
    if (*new_name == '\0') {
      /* MESSAGE( "Can't copy file to*empty name" ); */
    }

    result =
        CopyFile(ctx, s, fe_ptr, new_name, dest_dir_entry, to_path, path_copy,
                 dir_create_mode, overwrite_mode, cb, choice_cb);
  }

  return (result);
}

static int CopyArchiveFile(ViewContext *ctx, char *to_path,
                           const char *from_path,
                           const Statistic *s) {
#ifdef HAVE_LIBARCHIVE
  BOOL owns_progress = FALSE;
  int result;

  if (ctx && !ctx->progress.active && ctx->hook_progress_start &&
      ctx->hook_progress_finish) {
    owns_progress = TRUE;
    ctx->hook_progress_start(ctx, "ARCHIVE COPY", from_path, to_path, 0, 0);
  }
  result = ExtractArchiveNode(s->log_path, from_path, to_path,
                              ctx ? ctx->hook_archive_callback : NULL, ctx);
  if (ctx && owns_progress)
    ctx->hook_progress_finish(ctx);
  if (result != 0)
    unlink(to_path);
  return result;
#else
  (void)ctx;
  (void)to_path;
  (void)from_path;
  (void)s;
  return -1;
#endif
}
