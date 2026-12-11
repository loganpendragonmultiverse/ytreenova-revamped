#include "ytnova_compare.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { COMPARE_SETUP_FAILURE = 126, COMPARE_EXEC_FAILURE = 127 };

typedef struct {
  ViewContext *ctx;
  size_t bytes;
  BOOL bounded;
  BOOL exceeded;
} CompareArchiveProgress;

typedef struct {
  const char *path;
  char temporary[PATH_LENGTH + 1];
} PreparedCompareInput;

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

static int SnapshotDiskInput(const char *path, int output) {
  char buffer[8192];
  size_t total = 0;
  struct stat metadata;
  int input = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
  int result = -1;

  if (input < 0)
    return -1;
  if (fstat(input, &metadata) != 0 || !S_ISREG(metadata.st_mode) ||
      metadata.st_size < 0 || metadata.st_size > COMPARE_INPUT_MAX)
    goto finished;
  for (;;) {
    ssize_t count = read(input, buffer, sizeof(buffer));
    size_t offset = 0;

    if (count < 0 && errno == EINTR)
      continue;
    if (count < 0 || (size_t)count > COMPARE_INPUT_MAX - total)
      goto finished;
    if (!count)
      break;
    while (offset < (size_t)count) {
      ssize_t written = write(output, buffer + offset, (size_t)count - offset);
      if (written < 0 && errno == EINTR)
        continue;
      if (written <= 0)
        goto finished;
      offset += (size_t)written;
    }
    total += (size_t)count;
  }
  result = 0;
finished:
  close(input);
  return result;
}

static int MaterializeArchive(ViewContext *ctx, const TransferEndpoint *endpoint,
                                int output, BOOL bounded) {
  CompareArchiveProgress progress = {ctx, 0, bounded, FALSE};
  struct stat metadata;
  int result = -1;

  Progress_Start(ctx, "ARCHIVE COMPARE", endpoint->identity, "", 0, 0);
  if (endpoint->metadata_known) {
    metadata = endpoint->metadata;
  } else if (Archive_ProbeEntry(endpoint->archive_path, endpoint->member_path,
                                 &metadata, CompareArchiveCallback, &progress) !=
             ARCHIVE_ENTRY_PRESENT) {
    goto finished;
  }
  if (S_ISREG(metadata.st_mode))
    result = ExtractArchiveEntry(endpoint->archive_path, endpoint->member_path,
                                  output, CompareArchiveCallback, &progress);
finished:
  Progress_Finish(ctx);
  if (result != 0) {
    if (progress.exceeded)
      UI_Message(ctx, "Comparison input limit (1 MiB per file)");
    else
      UI_Message(ctx, "Could not extract compare file:*\"%s\"", endpoint->identity);
  }
  return result;
}

static int PrepareCompareInput(ViewContext *ctx,
                                 const TransferEndpoint *endpoint,
                                 PreparedCompareInput *input, BOOL immutable,
                                 BOOL bounded) {
  int output;
  int result;
  char absolute_temporary[PATH_LENGTH + 1];

  if (endpoint->kind == TRANSFER_ENDPOINT_DISK && !immutable) {
    input->path = endpoint->disk_path;
    return 0;
  }
  if (!Path_CreateTempFile(input->temporary, sizeof(input->temporary),
                           "ytnova_compare_", FALSE, &output)) {
    UI_Message(ctx, "Could not create temporary file for comparison.");
    return -1;
  }
  if (!realpath(input->temporary, absolute_temporary)) {
    close(output);
    UI_Message(ctx, "Could not resolve comparison snapshot:*%s", strerror(errno));
    return -1;
  }
  (void)snprintf(input->temporary, sizeof(input->temporary), "%s", absolute_temporary);
  if (endpoint->kind == TRANSFER_ENDPOINT_ARCHIVE) {
    result = MaterializeArchive(ctx, endpoint, output, bounded);
  } else if (endpoint->kind == TRANSFER_ENDPOINT_DISK) {
    result = SnapshotDiskInput(endpoint->disk_path, output);
    if (result != 0)
      UI_Message(ctx, "Comparison file is unreadable or exceeds input limit (1 MiB)");
  } else {
    result = -1;
  }
  if (close(output) != 0) {
    UI_Message(ctx, "Could not finish comparison snapshot:*%s", strerror(errno));
    result = -1;
  }
  if (result == 0)
    input->path = input->temporary;
  return result;
}

static void ReleasePreparedInputs(PreparedCompareInput inputs[2]) {
  for (int index = 0; index < 2; index++) {
    if (inputs[index].temporary[0])
      unlink(inputs[index].temporary);
  }
}

static void DrainPendingInput(ViewContext *ctx) {
  int key;

  nodelay(stdscr, TRUE);
  do {
    key = WGetch(ctx, stdscr);
  } while (key != ERR);
  nodelay(stdscr, FALSE);
}

static void RunExternalPair(ViewContext *ctx, const char *helper,
                             const TransferEndpoint *source,
                             const PreparedCompareInput inputs[2]) {
  char source_copy[PATH_LENGTH + 1];
  char source_dir[PATH_LENGTH + 1];
  char source_name[PATH_LENGTH + 1];
  char command_line[COMMAND_LINE_LENGTH + 1];
  const char *original = source->kind == TRANSFER_ENDPOINT_ARCHIVE
                             ? source->archive_path : source->disk_path;
  int start_dir_fd;
  int result;

  if (Path_BuildCompareCommandLine(helper, inputs[0].path, inputs[1].path,
                                   command_line, sizeof(command_line)) != 0) {
    UI_Message(ctx, "FILEDIFF command is invalid or too long.*Check FILEDIFF in the main config.");
    return;
  }
  (void)snprintf(source_copy, sizeof(source_copy), "%s", original);
  Fnsplit(source_copy, source_dir, source_name);
  start_dir_fd = open(".", O_RDONLY | O_CLOEXEC);
  if (start_dir_fd < 0) {
    UI_Message(ctx, "Error preparing compare launch:*%s", strerror(errno));
    return;
  }
  if (chdir(source_dir) != 0) {
    UI_Message(ctx, "Can't change directory to*\"%s\"*%s", source_dir, strerror(errno));
    close(start_dir_fd);
    return;
  }
  DrainPendingInput(ctx);
  result = QuerySystemCall(ctx, command_line, &ctx->active->vol->vol_stats);
  if (fchdir(start_dir_fd) != 0)
    UI_Message(ctx, "Error restoring directory*%s", strerror(errno));
  close(start_dir_fd);
  if (result == -1) {
    UI_Message(ctx, "Failed to launch FILEDIFF helper.*Install/configure FILEDIFF in the main config.");
  } else if (WIFEXITED(result) &&
             (WEXITSTATUS(result) == COMPARE_SETUP_FAILURE ||
              WEXITSTATUS(result) == COMPARE_EXEC_FAILURE)) {
    char command_name[PATH_LENGTH + 1];
    String_GetCommandDisplayName(helper, command_name, sizeof(command_name));
    UI_Message(ctx, "FILEDIFF helper not available:*\"%s\"*Install it or update FILEDIFF in the main config.",
                 command_name[0] ? command_name : helper);
  }
}

void FileCompare_RunPair(ViewContext *ctx, const TransferEndpoint *source,
                          const TransferEndpoint *target,
                          BOOL immutable_disk_inputs) {
  PreparedCompareInput inputs[2] = {{0}};
  const char *helper = UI_GetCompareHelperCommand(ctx, COMPARE_FLOW_FILE);
  BOOL internal = helper && strcmp(helper, "internal") == 0;
  BOOL bounded = internal || immutable_disk_inputs;

  if (!ctx || !source || !target)
    return;
  if (!String_HasNonWhitespace(helper)) {
    UI_Message(ctx, "FILEDIFF helper is not configured.*Set FILEDIFF in the main config.");
    return;
  }
  if (PrepareCompareInput(ctx, source, &inputs[0], immutable_disk_inputs, bounded) != 0 ||
      PrepareCompareInput(ctx, target, &inputs[1], immutable_disk_inputs, bounded) != 0)
    goto cleanup;
  if (internal)
    CompareView_Open(ctx, inputs[0].path, inputs[1].path, source->identity, target->identity);
  else
    RunExternalPair(ctx, helper, source, inputs);
cleanup:
  ReleasePreparedInputs(inputs);
}
