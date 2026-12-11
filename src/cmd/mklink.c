#include "ytnova_appstate_volume.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"

#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <unistd.h>

static void CacheNewLink(DirEntry *dir, const char *name, const char *path) {
  char target[PATH_LENGTH + 1] = {0};
  struct stat metadata;
  FileEntry *existing;
  size_t name_size = strlen(name) + 1;
  size_t target_size = 0;
  FileEntry *entry;

  if (GetFileEntry(dir, name, &existing) == 0 || lstat(path, &metadata) != 0 ||
      S_ISDIR(metadata.st_mode))
    return;

  if (S_ISLNK(metadata.st_mode)) {
    ssize_t length = readlink(path, target, sizeof(target));
    if (length < 0 || (size_t)length >= sizeof(target))
      return;
    target[length] = '\0';
    target_size = (size_t)length + 1;
  }
  entry = xcalloc(1, sizeof(*entry) + name_size + target_size);
  memcpy(entry->name, name, name_size);
  if (target_size)
    memcpy(entry->name + name_size, target, target_size);
  entry->dir_entry = dir;
  entry->stat_struct = metadata;
  entry->next = dir->file;
  if (!AppStateCommitDirEntryFileList(dir, entry)) {
    free(entry);
    return;
  }
  if (entry->next)
    entry->next->prev = entry;
  (void)AppStateCommitDirEntryTotalPayload(dir, dir->total_files + 1,
                                          dir->total_bytes + metadata.st_size);
}

static BOOL LinkDirectoryPath(DirEntry *dir, char *path) {
  DirEntry *entry = dir;
  size_t length = 0;

  for (; entry->up_tree; entry = entry->up_tree)
    length += strlen(entry->name) + 1;
  if (length && strcmp(entry->name, "/") == 0)
    --length;
  length += strlen(entry->name);

  /* GetPath can return a partial path when it exhausts its workspace. */
  return length <= PATH_LENGTH && GetPath(dir, path)[0] == '/' &&
         strlen(path) == length;
}

int MakeLink(DirEntry *dir, const char *target, const char *name, BOOL hard) {
  char directory[PATH_LENGTH + 1];
  char destination[PATH_LENGTH + 1];
  char source[PATH_LENGTH + 1];
  int result;

  if (!dir || !target[0] || !name[0] || strchr(name, '/') ||
      strcmp(name, ".") == 0 || strcmp(name, "..") == 0)
    return EINVAL;
  if (!LinkDirectoryPath(dir, directory) ||
      Path_Join(destination, sizeof(destination), directory, name) != 0)
    return ENAMETOOLONG;

  if (hard) {
    if (target[0] != '/') {
      if (Path_Join(source, sizeof(source), directory, target) != 0)
        return ENAMETOOLONG;
      target = source;
    }
    result = linkat(AT_FDCWD, target, AT_FDCWD, destination, AT_SYMLINK_FOLLOW);
  } else {
    result = symlink(target, destination);
  }
  if (result != 0)
    return errno;

  CacheNewLink(dir, name, destination);
  return 0;
}
