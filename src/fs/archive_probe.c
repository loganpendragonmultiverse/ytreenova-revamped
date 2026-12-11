/***************************************************************************
 * src/fs/archive_probe.c
 * Read-only archive member inspection before a replacement decision.
 ***************************************************************************/
#include "ytnova_fs.h"
#include <fcntl.h>
#include <string.h>
#include <unistd.h>

#ifdef HAVE_LIBARCHIVE
enum {
  PROBE_NO_MATCH,
  PROBE_EXACT_MATCH,
  PROBE_DIRECTORY_MATCH,
  PROBE_READ_BLOCK_SIZE = 10240
};

static int ProbeMemberRelation(const char *stored, const char *requested) {
  size_t length = strlen(requested);

  if (!stored)
    return PROBE_NO_MATCH;
  /* The rewrite owner also recognizes this spelling as a collision. */
  if (strncmp(stored, "./", 2) == 0)
    stored += 2;
  if (strcmp(stored, requested) == 0)
    return PROBE_EXACT_MATCH;
  if (strncmp(stored, requested, length) == 0 && stored[length] == '/')
    return PROBE_DIRECTORY_MATCH;
  return PROBE_NO_MATCH;
}

ArchiveEntryStatus Archive_ProbeEntry(
    const char *archive_path, const char *member_path, struct stat *metadata,
    ArchiveProgressCallback cb, void *user_data) {
  struct archive *reader = NULL;
  struct archive_entry *entry;
  struct stat container;
  struct stat found_metadata;
  char canonical[PATH_LENGTH + 1];
  ArchiveEntryStatus result = ARCHIVE_ENTRY_ERROR;
  BOOL found = FALSE;
  BOOL directory = FALSE;
  BOOL exact = FALSE;
  int descriptor;
  int flags = O_RDONLY | O_NONBLOCK;
  int read_status;
  size_t length;

  if (!metadata)
    return ARCHIVE_ENTRY_ERROR;
  memset(metadata, 0, sizeof(*metadata));
  memset(&found_metadata, 0, sizeof(found_metadata));
  if (!archive_path || Archive_ValidateInternalPath(
          member_path, canonical, sizeof(canonical)) != 0)
    return ARCHIVE_ENTRY_ERROR;
  length = strlen(canonical);
  if (length > 0 && canonical[length - 1] == '/')
    canonical[length - 1] = '\0';

#ifdef O_CLOEXEC
  flags |= O_CLOEXEC;
#endif
  descriptor = open(archive_path, flags);
  if (descriptor < 0)
    return ARCHIVE_ENTRY_ERROR;
  if (fstat(descriptor, &container) != 0 || !S_ISREG(container.st_mode))
    goto finished;
  reader = archive_read_new();
  if (!reader)
    goto finished;
  archive_read_support_filter_all(reader);
  archive_read_support_format_all(reader);
  if (archive_read_open_fd(reader, descriptor, PROBE_READ_BLOCK_SIZE) != ARCHIVE_OK)
    goto finished;

  while ((read_status = archive_read_next_header(reader, &entry)) == ARCHIVE_OK) {
    int relation;

    if (cb && cb(ARCHIVE_STATUS_PROGRESS, NULL, 0, 1, user_data) ==
                  ARCHIVE_CB_ABORT) {
      result = ARCHIVE_ENTRY_CANCELLED;
      goto finished;
    }
    relation = ProbeMemberRelation(archive_entry_pathname(entry), canonical);
    if (relation != PROBE_NO_MATCH) {
      const struct stat *info = archive_entry_stat(entry);

      found = TRUE;
      if (relation == PROBE_EXACT_MATCH) {
        if (exact || !info)
          goto finished;
        exact = TRUE;
        found_metadata = *info;
      }
      if (relation == PROBE_DIRECTORY_MATCH || archive_entry_filetype(entry) == AE_IFDIR)
        directory = TRUE;
    }
    if (archive_read_data_skip(reader) != ARCHIVE_OK)
      goto finished;
  }
  if (read_status != ARCHIVE_EOF)
    goto finished;
  if (found) {
    if (directory)
      found_metadata.st_mode = (found_metadata.st_mode & ~S_IFMT) | S_IFDIR;
    *metadata = found_metadata;
    result = ARCHIVE_ENTRY_PRESENT;
  } else {
    result = ARCHIVE_ENTRY_ABSENT;
  }

finished:
  if (reader)
    archive_read_free(reader);
  close(descriptor);
  return result;
}
#endif
