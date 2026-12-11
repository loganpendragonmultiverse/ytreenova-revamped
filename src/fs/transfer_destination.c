#include "ytnova_transfer.h"
#include "ytnova_fs.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int AssignDestinationPath(char *target, size_t capacity,
                                   const char *source) {
  int written = snprintf(target, capacity, "%s", source);
  return written < 0 || (size_t)written >= capacity ? -1 : 0;
}

static TransferDestinationStatus ResolveArchiveCandidate(
    const char *directory, const char *root, const char *container,
    TransferArchiveDestination *destination) {
  char *canonical;
  const char *relative = directory + strlen(root);
  int result;

  if (*relative == FILE_SEPARATOR_CHAR)
    relative++;
  if (*relative && Archive_ValidateInternalPath(
          relative, destination->member_directory,
          sizeof(destination->member_directory)) != 0)
    return TRANSFER_DESTINATION_ERROR;
  size_t length = strlen(destination->member_directory);
  if (length && destination->member_directory[length - 1] == FILE_SEPARATOR_CHAR)
    destination->member_directory[length - 1] = '\0';
  canonical = realpath(container, NULL);
  if (!canonical)
    return TRANSFER_DESTINATION_ERROR;
  result = AssignDestinationPath(destination->log_path,
                                  sizeof(destination->log_path), canonical);
  free(canonical);
  if (result != 0 || AssignDestinationPath(destination->root_path,
                                            sizeof(destination->root_path), root) != 0)
    return TRANSFER_DESTINATION_ERROR;
  destination->capabilities = Archive_ProbeCapabilities(destination->log_path);
  return (destination->capabilities & ARCHIVE_CAP_BROWSE)
             ? TRANSFER_DESTINATION_ARCHIVE : TRANSFER_DESTINATION_ERROR;
}

static TransferDestinationStatus ResolveLoggedArchiveDestination(
    const char *directory, const Statistic *owner,
    TransferArchiveDestination *destination) {
  char root[PATH_LENGTH + 1];
  struct stat logical_container;
  struct stat physical_container;
  size_t length;

  if (!owner->tree)
    return TRANSFER_DESTINATION_ERROR;
  GetPath(owner->tree, root);
  length = strlen(root);
  if (length > 1 && root[length - 1] == FILE_SEPARATOR_CHAR)
    root[--length] = '\0';
  if (!length || strncmp(directory, root, length) != 0 ||
      (directory[length] && directory[length] != FILE_SEPARATOR_CHAR) ||
      stat(root, &logical_container) != 0 ||
      stat(owner->log_path, &physical_container) != 0 ||
      !S_ISREG(physical_container.st_mode) ||
      logical_container.st_dev != physical_container.st_dev ||
      logical_container.st_ino != physical_container.st_ino)
    return TRANSFER_DESTINATION_ERROR;
  return ResolveArchiveCandidate(directory, root, owner->log_path, destination);
}

TransferDestinationStatus TransferResolveArchiveDestination(
    const char *directory, const Statistic *logged_owner,
    TransferArchiveDestination *destination) {
  char candidate[PATH_LENGTH + 1];
  struct stat metadata;
  size_t length;

  if (!destination)
    return TRANSFER_DESTINATION_ERROR;
  memset(destination, 0, sizeof(*destination));
  if (!directory || directory[0] != FILE_SEPARATOR_CHAR)
    return TRANSFER_DESTINATION_ERROR;
  if (logged_owner && logged_owner->log_mode == ARCHIVE_MODE)
    return ResolveLoggedArchiveDestination(directory, logged_owner, destination);
  if (AssignDestinationPath(candidate, sizeof(candidate), directory) != 0)
    return TRANSFER_DESTINATION_ERROR;
  length = strlen(candidate);
  while (length > 1 && candidate[length - 1] == FILE_SEPARATOR_CHAR)
    candidate[--length] = '\0';
  for (;;) {
    char *separator;

    if (stat(candidate, &metadata) == 0) {
      if (S_ISDIR(metadata.st_mode))
        return TRANSFER_DESTINATION_FILESYSTEM;
      if (!S_ISREG(metadata.st_mode))
        return TRANSFER_DESTINATION_ERROR;
      return ResolveArchiveCandidate(directory, candidate, candidate, destination);
    }
    if (errno != ENOENT && errno != ENOTDIR)
      return TRANSFER_DESTINATION_ERROR;
    if (lstat(candidate, &metadata) == 0 ||
        (errno != ENOENT && errno != ENOTDIR))
      return TRANSFER_DESTINATION_ERROR;
    separator = strrchr(candidate, FILE_SEPARATOR_CHAR);
    if (!separator || !candidate[1])
      return TRANSFER_DESTINATION_ERROR;
    if (separator == candidate)
      candidate[1] = '\0';
    else
      *separator = '\0';
  }
}
