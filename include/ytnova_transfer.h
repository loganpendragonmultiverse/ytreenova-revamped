#ifndef YTNOVA_TRANSFER_H
#define YTNOVA_TRANSFER_H

#include "ytnova_defs.h"

typedef enum {
  TRANSFER_ENDPOINT_DISK,
  TRANSFER_ENDPOINT_ARCHIVE
} TransferEndpointKind;

typedef struct {
  TransferEndpointKind kind;
  char disk_path[PATH_LENGTH + 1];
  char archive_path[PATH_LENGTH + 1];
  char member_path[PATH_LENGTH + 1];
  char identity[PATH_LENGTH + 1];
  struct stat metadata;
  BOOL metadata_known;
} TransferEndpoint;

typedef struct {
  TransferEndpoint source;
  TransferEndpoint destination;
} TransferConflictRequest;

int TransferEndpoint_FromDisk(TransferEndpoint *endpoint, const char *path);
int TransferEndpoint_FromArchive(TransferEndpoint *endpoint,
                                  const char *archive_path,
                                  const char *member_path,
                                  const char *logical_root,
                                  const struct stat *metadata);
int TransferEndpoint_FromFile(TransferEndpoint *endpoint,
                               const Statistic *stats, const FileEntry *file);

#endif
