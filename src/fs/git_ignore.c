#include "ytnova_fs.h"
#include "ytnova_git_ignore.h"
#include "ytnova_runtime_capture.h"

#include <stdlib.h>
#include <string.h>
#include <time.h>

enum {
  GIT_IGNORE_CACHE_SLOTS = 4,
  GIT_IGNORE_MAX_PATHS = 32768,
  GIT_IGNORE_TIMEOUT_MS = 500,
  GIT_IGNORE_CACHE_SECONDS = 2
};

typedef struct {
  char root[PATH_LENGTH + 1];
  time_t expires;
  char *output;
  char **paths;
  size_t count;
  BOOL unavailable;
} GitIgnoreCache;

static GitIgnoreCache cache[GIT_IGNORE_CACHE_SLOTS];
static unsigned int replacement;
static BOOL cleanup_registered;

static void ClearSnapshot(GitIgnoreCache *snapshot) {
  free(snapshot->paths);
  free(snapshot->output);
  memset(snapshot, 0, sizeof(*snapshot));
}

static void ClearSnapshots(void) {
  for (size_t index = 0; index < GIT_IGNORE_CACHE_SLOTS; ++index)
    ClearSnapshot(&cache[index]);
}

void GitIgnoreInvalidate(const char *root) {
  if (!root)
    return;
  for (size_t index = 0; index < GIT_IGNORE_CACHE_SLOTS; ++index)
    if (strcmp(cache[index].root, root) == 0)
      ClearSnapshot(&cache[index]);
}

static int ComparePaths(const void *left, const void *right) {
  const char *const *a = left;
  const char *const *b = right;
  return strcmp(*a, *b);
}

static BOOL SetSnapshotPaths(GitIgnoreCache *snapshot, char *output,
                             size_t length) {
  size_t count = 0;
  size_t index = 0;

  if (length == 0)
    return TRUE;
  if (output[length - 1] != '\0')
    return FALSE;
  for (size_t position = 0; position < length; ++position)
    if (output[position] == '\0' && ++count > GIT_IGNORE_MAX_PATHS)
      return FALSE;

  snapshot->paths = calloc(count, sizeof(*snapshot->paths));
  if (!snapshot->paths)
    return FALSE;
  for (size_t position = 0; position < length;
       position += strlen(output + position) + 1)
    snapshot->paths[index++] = output + position;
  qsort(snapshot->paths, count, sizeof(*snapshot->paths), ComparePaths);
  snapshot->count = count;
  snapshot->output = output;
  return TRUE;
}

static void ReadSnapshot(GitIgnoreCache *snapshot) {
  char *probe[] = {"git", "rev-parse", "--is-inside-work-tree", NULL};
  char *list[] = {"git", "-c", "core.fsmonitor=false", "ls-files", "--others",
                  "--ignored", "--exclude-standard", "-z", "--", ".", NULL};
  RuntimeCaptureRequest request = {
      probe, snapshot->root, RUNTIME_CAPTURE_METADATA_BYTES,
      GIT_IGNORE_TIMEOUT_MS, NULL, NULL};
  RuntimeCaptureResult result;
  struct stat info;
  BOOL worktree;

  if (stat(snapshot->root, &info) != 0 || !S_ISDIR(info.st_mode))
    return;
  result = RuntimeCaptureRun(&request);
  worktree = result.status == RUNTIME_CAPTURE_OK && result.output &&
             strcmp(result.output, "true\n") == 0;
  free(result.output);
  if (!worktree)
    return;

  request.argv = list;
  result = RuntimeCaptureRun(&request);
  if (result.status == RUNTIME_CAPTURE_OK && result.length > 0 &&
      SetSnapshotPaths(snapshot, result.output, result.length))
    return;

  snapshot->unavailable = result.status != RUNTIME_CAPTURE_OK || result.length > 0;
  free(result.output);
}

static const GitIgnoreCache *SnapshotForRoot(const char *root) {
  struct timespec now = {0};
  GitIgnoreCache *snapshot = NULL;

  (void)clock_gettime(CLOCK_MONOTONIC, &now);
  for (size_t index = 0; index < GIT_IGNORE_CACHE_SLOTS; ++index) {
    if (strcmp(cache[index].root, root) == 0) {
      if (cache[index].expires > now.tv_sec)
        return &cache[index];
      snapshot = &cache[index];
      break;
    }
    if (!cache[index].root[0] && !snapshot)
      snapshot = &cache[index];
  }
  if (!snapshot) {
    snapshot = &cache[replacement];
    replacement = (replacement + 1) % GIT_IGNORE_CACHE_SLOTS;
  }
  if (!cleanup_registered) {
    if (atexit(ClearSnapshots) != 0)
      return NULL;
    cleanup_registered = TRUE;
  }
  ClearSnapshot(snapshot);
  snprintf(snapshot->root, sizeof(snapshot->root), "%s", root);
  snapshot->expires = now.tv_sec + GIT_IGNORE_CACHE_SECONDS;
  ReadSnapshot(snapshot);
  return snapshot;
}

BOOL GitIgnoreFileExcluded(const FileEntry *file) {
  const DirEntry *root;
  const GitIgnoreCache *snapshot;
  char directory[PATH_LENGTH + 1];
  char path[PATH_LENGTH + 1];
  size_t root_length;
  const char *relative;

  if (!file || !file->dir_entry)
    return FALSE;
  root = file->dir_entry;
  while (root->up_tree)
    root = root->up_tree;
  if (root->name[0] != FILE_SEPARATOR_CHAR)
    return FALSE;

  snapshot = SnapshotForRoot(root->name);
  if (!snapshot || snapshot->unavailable)
    return TRUE;
  if (snapshot->count == 0)
    return FALSE;

  if (Path_Join(path, sizeof(path), GetPath(file->dir_entry, directory),
                file->name) != 0)
    return TRUE;
  root_length = strlen(snapshot->root);
  if (strncmp(path, snapshot->root, root_length) != 0)
    return TRUE;
  relative = path + root_length;
  if (*relative == FILE_SEPARATOR_CHAR)
    ++relative;
  return bsearch(&relative, snapshot->paths, snapshot->count,
                 sizeof(*snapshot->paths), ComparePaths) != NULL;
}
