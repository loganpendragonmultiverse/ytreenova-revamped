#include "ytnova_transfer.h"
#include "ytnova_fs.h"
#include <stdio.h>
#include <string.h>

static int CopyEndpointPath(char *target, size_t capacity, const char *path) {
  int written;

  if (!path || !path[0])
    return -1;
  written = snprintf(target, capacity, "%s", path);
  return written < 0 || (size_t)written >= capacity ? -1 : 0;
}

int TransferEndpoint_FromDisk(TransferEndpoint *endpoint, const char *path) {
  if (!endpoint)
    return -1;
  memset(endpoint, 0, sizeof(*endpoint));
  endpoint->kind = TRANSFER_ENDPOINT_DISK;
  if (CopyEndpointPath(endpoint->disk_path, sizeof(endpoint->disk_path), path) != 0 ||
      CopyEndpointPath(endpoint->identity, sizeof(endpoint->identity), path) != 0)
    return -1;
  endpoint->metadata_known = lstat(path, &endpoint->metadata) == 0;
  return 0;
}

int TransferEndpoint_FromArchive(TransferEndpoint *endpoint,
                                  const char *archive_path,
                                  const char *member_path,
                                  const char *logical_root,
                                  const struct stat *metadata) {
  if (!endpoint)
    return -1;
  memset(endpoint, 0, sizeof(*endpoint));
  endpoint->kind = TRANSFER_ENDPOINT_ARCHIVE;
  if (CopyEndpointPath(endpoint->archive_path, sizeof(endpoint->archive_path),
                        archive_path) != 0 ||
      Archive_ValidateInternalPath(member_path, endpoint->member_path,
                                    sizeof(endpoint->member_path)) != 0 ||
      Path_Join(endpoint->identity, sizeof(endpoint->identity),
                  logical_root && logical_root[0] ? logical_root : archive_path,
                  endpoint->member_path) != 0)
    return -1;
  if (metadata) {
    endpoint->metadata = *metadata;
    endpoint->metadata_known = TRUE;
  }
  return 0;
}

int TransferEndpoint_FromFile(TransferEndpoint *endpoint,
                               const Statistic *stats, const FileEntry *file) {
  char directory[PATH_LENGTH + 1];
  char path[PATH_LENGTH + 1];
  char root[PATH_LENGTH + 1];
  size_t root_length;

  if (!endpoint || !stats || !file || !file->dir_entry || !stats->tree)
    return -1;
  GetPath(file->dir_entry, directory);
  if (Path_Join(path, sizeof(path), directory, file->name) != 0)
    return -1;
  if (stats->log_mode == DISK_MODE || stats->log_mode == USER_MODE)
    return TransferEndpoint_FromDisk(endpoint, path);
  GetPath(stats->tree, root);
  root_length = strlen(root);
  if (root_length && root[root_length - 1] == FILE_SEPARATOR_CHAR)
    root_length--;
  if (strncmp(path, root, root_length) != 0 ||
      path[root_length] != FILE_SEPARATOR_CHAR || !path[root_length + 1])
    return -1;
  return TransferEndpoint_FromArchive(
      endpoint, stats->log_path, path + root_length + 1,
      stats->display_path[0] ? stats->display_path : root, &file->stat_struct);
}
