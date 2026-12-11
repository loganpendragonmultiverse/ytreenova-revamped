/***************************************************************************
 *
 * src/fs/filter_core.c
 * Core filter matching/application for filesystem consumers
 *
 ***************************************************************************/

#include "ytnova_appstate_volume.h"
#include "ytnova_fs.h"
#include "ytnova_git_ignore.h"
#include <ctype.h>
#include <fnmatch.h>
#include <string.h>

BOOL FsMatchFilespec(const FileEntry *fe, const char *filespec) {
  char temp_spec[FILE_SPEC_LENGTH + 1];
  char *pattern;
  char *saveptr;
  BOOL has_positive = FALSE;

  if (!fe || !filespec)
    return FALSE;

  if (strncmp(filespec, "git:", sizeof("git:") - 1) == 0) {
    if (GitIgnoreFileExcluded(fe))
      return FALSE;
    filespec += sizeof("git:") - 1;
  }

  if (!filespec[0] || strcmp(filespec, DEFAULT_FILE_SPEC) == 0)
    return TRUE; /* Default to match all */

  /* Work on a copy because strtok modifies the string. */
  strncpy(temp_spec, filespec, sizeof(temp_spec) - 1);
  temp_spec[sizeof(temp_spec) - 1] = '\0';

  /* First pass: check for negative patterns (exclusions). */
  pattern = strtok_r(temp_spec, ",", &saveptr);
  while (pattern) {
    while (*pattern && isspace((unsigned char)*pattern))
      pattern++;

    if (*pattern == '-') {
      char *actual_pattern = pattern + 1;
      if (fnmatch(actual_pattern, fe->name, 0) == 0)
        return FALSE; /* File matches negative pattern, exclude it. */
    } else if (*pattern) {
      has_positive = TRUE;
    }
    pattern = strtok_r(NULL, ",", &saveptr);
  }

  /* Second pass: check for positive patterns (inclusions). */
  if (has_positive) {
    strncpy(temp_spec, filespec, sizeof(temp_spec) - 1);
    temp_spec[sizeof(temp_spec) - 1] = '\0';
    pattern = strtok_r(temp_spec, ",", &saveptr);
    while (pattern) {
      while (*pattern && isspace((unsigned char)*pattern))
        pattern++;

      if (*pattern && *pattern != '-') {
        char *end = pattern + strlen(pattern) - 1;
        while (end > pattern && isspace((unsigned char)*end)) {
          *end = '\0';
          end--;
        }

        if (fnmatch(pattern, fe->name, 0) == 0)
          return TRUE; /* File matches positive pattern, include it. */
      }
      pattern = strtok_r(NULL, ",", &saveptr);
    }
    return FALSE; /* No positive pattern matched. */
  }

  /* No positive patterns, only negative: include by default if not excluded. */
  return TRUE;
}

BOOL FsMatchFilter(const FileEntry *fe, const Statistic *s) {
  return s && FsMatchFilespec(fe, s->file_spec);
}

void FsApplyFilespec(DirEntry *dir_entry, const char *filespec) {
  FileEntry *fe;
  unsigned int matching_files;
  long long matching_bytes;

  if (!dir_entry || !filespec)
    return;

  matching_files = 0;
  matching_bytes = 0;

  for (fe = dir_entry->file; fe; fe = fe->next) {
    fe->matching = FsMatchFilespec(fe, filespec);
    if (fe->matching) {
      matching_files++;
      matching_bytes += fe->stat_struct.st_size;
    }
  }
  (void)AppStateCommitDirEntryMatchingPayload(dir_entry, matching_files,
                                              matching_bytes);
}

void FsApplyFilter(DirEntry *dir_entry, const Statistic *s) {
  if (s)
    FsApplyFilespec(dir_entry, s->file_spec);
}
