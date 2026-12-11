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

/* The backend path is canonical; the root retains the requested logical spelling. */
typedef struct {
  char log_path[PATH_LENGTH + 1];
  char root_path[PATH_LENGTH + 1];
  char member_directory[PATH_LENGTH + 1];
  unsigned int capabilities;
} TransferArchiveDestination;

typedef enum {
  TRANSFER_DESTINATION_ERROR = -1,
  TRANSFER_DESTINATION_FILESYSTEM,
  TRANSFER_DESTINATION_ARCHIVE
} TransferDestinationStatus;

TransferDestinationStatus TransferResolveArchiveDestination(
    const char *directory, const Statistic *logged_owner,
    TransferArchiveDestination *destination);

typedef struct {
  TransferEndpoint source;
  TransferEndpoint destination;
  /* Optional PATH_LENGTH + 1 byte output for an alternate basename. */
  char *alternate_name;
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
