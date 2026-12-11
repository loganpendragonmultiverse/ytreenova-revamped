#include "ytnova_cmd.h"
#include "ytnova_fs.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

typedef struct {
  ViewContext *ctx;
  int source_fd;
  struct stat source;
} GeneratedTransfer;

static BOOL SameGeneratedSource(const struct stat *before,
                                const struct stat *current) {
  return S_ISREG(current->st_mode) && before->st_dev == current->st_dev &&
         before->st_ino == current->st_ino && before->st_size == current->st_size &&
         before->st_mtim.tv_sec == current->st_mtim.tv_sec &&
         before->st_mtim.tv_nsec == current->st_mtim.tv_nsec;
}

static int WriteGeneratedTransfer(FILE *output, void *data) {
  GeneratedTransfer *transfer = data;
  ViewContext *ctx = transfer->ctx;
  char buffer[BUFSIZ];
  struct stat current;
  struct timespec times[2] = {transfer->source.st_atim, transfer->source.st_mtim};
  long long done = 0;

  for (;;) {
    ssize_t count = read(transfer->source_fd, buffer, sizeof(buffer));

    if (count == 0)
      break;
    if (count < 0) {
      if (errno == EINTR)
        continue;
      return -1;
    }
    if (fwrite(buffer, 1, (size_t)count, output) != (size_t)count)
      return -1;
    done += count;
    if (ctx->progress.active && ctx->hook_progress_update &&
        !ctx->hook_progress_update(ctx, done, 0)) {
      errno = ECANCELED;
      return -1;
    }
  }
  if (fstat(transfer->source_fd, &current) != 0 ||
      done != transfer->source.st_size ||
      !SameGeneratedSource(&transfer->source, &current)) {
    errno = EIO;
    return -1;
  }
  if (fflush(output) != 0 ||
      fchmod(fileno(output), current.st_mode & (S_IRWXU | S_IRWXG | S_IRWXO)) != 0)
    return -1;
  return futimens(fileno(output), times);
}

static int PublishGeneratedTransfer(ViewContext *ctx,
                                      const TransferEndpoint *source,
                                      const char *destination) {
  GeneratedTransfer transfer;
  int result;
  int failure_errno;
  BOOL owns_progress;

  transfer.ctx = ctx;
  transfer.source_fd = open(source->disk_path, O_RDONLY | O_NONBLOCK | O_NOFOLLOW);
  if (transfer.source_fd < 0)
    return -1;
  if (fstat(transfer.source_fd, &transfer.source) != 0 ||
      !SameGeneratedSource(&source->metadata, &transfer.source)) {
    close(transfer.source_fd);
    errno = EIO;
    return -1;
  }
  owns_progress = !ctx->progress.active && ctx->hook_progress_start &&
                  ctx->hook_progress_finish;
  if (owns_progress)
    ctx->hook_progress_start(ctx, "COPY", source->disk_path, destination,
                             transfer.source.st_size, 0);
  result = AtomicFileWriteNew(destination, WriteGeneratedTransfer, &transfer);
  failure_errno = errno;
  close(transfer.source_fd);
  if (owns_progress)
    ctx->hook_progress_finish(ctx);
  errno = failure_errno;
  return result;
}

typedef struct {
  ViewContext *ctx;
  const TransferEndpoint *source;
} GeneratedArchiveTransfer;

static int WriteGeneratedArchiveTransfer(FILE *output, void *data) {
  GeneratedArchiveTransfer *transfer = data;
  ViewContext *ctx = transfer->ctx;
  const TransferEndpoint *source = transfer->source;

  errno = 0;
  if (ExtractArchiveRegularFile(source->archive_path, source->member_path,
                                fileno(output), ctx->hook_archive_callback,
                                ctx) == 0)
    return 0;
  if (errno != ECANCELED)
    errno = EIO;
  return -1;
}

static int PublishGeneratedArchiveTransfer(ViewContext *ctx,
                                           const TransferEndpoint *source,
                                           const char *destination) {
  GeneratedArchiveTransfer transfer = {ctx, source};
  BOOL owns_progress = !ctx->progress.active && ctx->hook_progress_start &&
                       ctx->hook_progress_finish;

  if (owns_progress)
    ctx->hook_progress_start(ctx, "ARCHIVE COPY", source->identity, destination,
                             source->metadata.st_size, 1);
  int result = AtomicFileWriteNew(destination, WriteGeneratedArchiveTransfer,
                                  &transfer);
  int failure_errno = errno;
  if (owns_progress)
    ctx->hook_progress_finish(ctx);
  errno = failure_errno;
  return result;
}

static int RemoveGeneratedSource(const TransferEndpoint *source) {
  struct stat current;
  int fd = open(source->disk_path, O_RDONLY | O_NONBLOCK | O_NOFOLLOW);
  int result = -1;

  if (fd < 0)
    return -1;
  if (fstat(fd, &current) == 0 && SameGeneratedSource(&source->metadata, &current))
    result = unlink(source->disk_path);
  close(fd);
  return result;
}

int ResolveDiskTransferConflict(ViewContext *ctx, const Statistic *stats,
                               const FileEntry *source,
                               const DiskConflictOptions *options) {
  TransferConflictRequest request;
  char selected[PATH_LENGTH + 1];
  char *destination = options->destination;
  char *alternate_name = options->alternate_name;
  const char *slash = strrchr(destination, FILE_SEPARATOR_CHAR);
  size_t prefix = slash ? (size_t)(slash - destination + 1) : 0;

  if (TransferEndpoint_FromFile(&request.source, stats, source) != 0 ||
      TransferEndpoint_FromDisk(&request.destination, destination) != 0) {
    MESSAGE(ctx, "Cannot resolve transfer conflict endpoints");
    return CONFLICT_ABORT;
  }
  BOOL archive_source = request.source.kind == TRANSFER_ENDPOINT_ARCHIVE;
  request.alternate_name =
      (!archive_source || options->operation == GENERATED_COPY) &&
              request.source.metadata_known && request.destination.metadata_known &&
              S_ISREG(request.source.metadata.st_mode) &&
              S_ISREG(request.destination.metadata.st_mode)
          ? alternate_name : NULL;
  for (;;) {
    int choice;
    int length;

    alternate_name[0] = '\0';
    choice = options->callback(ctx, &request, options->mode_flags);
    if (choice != CONFLICT_GENERATED)
      return choice;
    if (!request.alternate_name || !alternate_name[0] ||
        strchr(alternate_name, FILE_SEPARATOR_CHAR) ||
        !strcmp(alternate_name, ".") || !strcmp(alternate_name, ".."))
      return CONFLICT_ABORT;
    length = snprintf(selected, sizeof(selected), "%.*s%s", (int)prefix,
                      destination, alternate_name);
    if (length < 0 || (size_t)length >= sizeof(selected)) {
      MESSAGE(ctx, "Generated destination is too long");
      continue;
    }
    int result = archive_source
                     ? PublishGeneratedArchiveTransfer(ctx, &request.source, selected)
                     : PublishGeneratedTransfer(ctx, &request.source, selected);
    if (result == 0) {
      if (options->operation == GENERATED_MOVE &&
          RemoveGeneratedSource(&request.source) != 0) {
        MESSAGE(ctx, "Generated copy saved. Could not remove the source");
        return CONFLICT_ABORT;
      }
      memcpy(destination, selected, (size_t)length + 1);
      return CONFLICT_GENERATED;
    }
    if (errno == EEXIST) {
      MESSAGE(ctx, "That filename already exists");
      continue;
    }
    if (errno != ECANCELED)
      MESSAGE(ctx, "Could not publish the generated destination");
    return CONFLICT_ABORT;
  }
}
