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

typedef struct {
  struct archive *reader;
  int descriptor;
} ArchiveProbe;

static int OpenArchiveProbe(const char *path, ArchiveProbe *probe) {
  struct stat container;
  int flags = O_RDONLY | O_NONBLOCK;

#ifdef O_CLOEXEC
  flags |= O_CLOEXEC;
#endif
  probe->descriptor = open(path, flags);
  if (probe->descriptor < 0 ||
      fstat(probe->descriptor, &container) != 0 || !S_ISREG(container.st_mode))
    return -1;
  probe->reader = archive_read_new();
  if (!probe->reader)
    return -1;
  archive_read_support_filter_all(probe->reader);
  archive_read_support_format_all(probe->reader);
  return archive_read_open_fd(probe->reader, probe->descriptor, PROBE_READ_BLOCK_SIZE)
      == ARCHIVE_OK ? 0 : -1;
}

static void CloseArchiveProbe(ArchiveProbe *probe) {
  if (probe->reader)
    archive_read_free(probe->reader);
  if (probe->descriptor >= 0)
    close(probe->descriptor);
}

int Archive_VisitMembers(const char *archive_path, ArchiveMemberVisitor visit,
                         void *data, ArchiveProgressCallback cb, void *user_data) {
  ArchiveProbe probe = {NULL, -1};
  struct archive_entry *entry;
  int result = -1, read_status;

  if (OpenArchiveProbe(archive_path, &probe) != 0)
    goto finished;
  while ((read_status = archive_read_next_header(probe.reader, &entry)) == ARCHIVE_OK) {
    const char *name = archive_entry_pathname(entry);

    if (cb && cb(ARCHIVE_STATUS_PROGRESS, NULL, 0, 1, user_data) == ARCHIVE_CB_ABORT)
      goto finished;
    if (name)
      visit(name, data);
    if (archive_read_data_skip(probe.reader) != ARCHIVE_OK)
      goto finished;
  }
  if (read_status == ARCHIVE_EOF)
    result = 0;
finished:
  CloseArchiveProbe(&probe);
  return result;
}

ArchiveEntryStatus Archive_ProbeEntry(
    const char *archive_path, const char *member_path, struct stat *metadata,
    ArchiveProgressCallback cb, void *user_data) {
  ArchiveProbe probe = {NULL, -1};
  struct archive_entry *entry;
  struct stat found_metadata;
  char canonical[PATH_LENGTH + 1];
  ArchiveEntryStatus result = ARCHIVE_ENTRY_ERROR;
  BOOL found = FALSE;
  BOOL directory = FALSE;
  BOOL exact = FALSE;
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

  if (OpenArchiveProbe(archive_path, &probe) != 0)
    goto finished;

  while ((read_status = archive_read_next_header(probe.reader, &entry)) == ARCHIVE_OK) {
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
    if (archive_read_data_skip(probe.reader) != ARCHIVE_OK)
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
  CloseArchiveProbe(&probe);
  return result;
}
#endif
