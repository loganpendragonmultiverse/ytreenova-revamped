#include "ytnova_fs.h"
#include <stdio.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>

int UI_Message(ViewContext *ctx, const char *format, ...) {
  (void)ctx;
  fprintf(stderr, "Unexpected cache-driver UI error: %s\n", format);
  exit(2);
}

int main(int argc, char **argv) {
  Statistic stats = {0};
  ViewContext context = {0};
  YtreeNovaPanel left = {0}, right = {0};
  FileEntryList left_files[1], right_files[1];
  PanelGitStatusEntry git_entries[1];
  struct stat info = {0};
  DirEntry *root = xcalloc(1, sizeof(DirEntry) + 32);
  FileEntry *original;
  char encoded_path[] = "entry.txt\0old-link-target\0";
  int result;

  if (argc != 2)
    return 2;
  snprintf(root->name, 32, "/archive");
  stats.tree = root;
  stats.log_mode = strcmp(argv[1], "reject-disk") == 0 ? DISK_MODE : ARCHIVE_MODE;
  snprintf(stats.file_spec, sizeof(stats.file_spec), "%s",
           strcmp(argv[1], "filtered") == 0 ? "*.bin" : "*");
  info.st_mode = strcmp(argv[1], "old-link") == 0 ? S_IFLNK | 0777 : S_IFREG | 0600;
  info.st_size = 7;
  if (InsertArchiveFileEntry(NULL, root, encoded_path, &info, &stats) != 0)
    return 2;
  original = root->file;
  original->matching = strcmp(argv[1], "filtered") != 0;
  original->tagged = TRUE;
  original->archive_packed_size_known = TRUE;
  root->matching_files = original->matching ? 1 : 0;
  root->matching_bytes = original->matching ? 7 : 0;
  root->tagged_files = 1;
  root->tagged_bytes = 7;
  stats.disk_matching_files = root->matching_files;
  stats.disk_matching_bytes = root->matching_bytes;
  stats.disk_tagged_files = 1;
  stats.disk_tagged_bytes = 7;
  stats.archive_member_count = 1;
  context.left = &left;
  context.right = &right;
  left_files[0].file = right_files[0].file = original;
  left.file_entry_list = left_files;
  right.file_entry_list = right_files;
  left.file_count = right.file_count = 1;
  git_entries[0].file = original;
  left.git_status_entries = git_entries;
  left.git_status_entry_count = 1;
  left.git_status_first_file = left.git_status_last_file = original;
  info.st_mode = strcmp(argv[1], "reject-link") == 0 ? S_IFLNK | 0777 : S_IFREG | 0644;
  info.st_size = strcmp(argv[1], "empty") == 0 ? 0 :
                 strcmp(argv[1], "shrink") == 0 ? 2 : 41;
  result = ArchiveUpsertFileEntry(&context, root, "entry.txt", &info, &stats);
  printf("%d %d %u %lld %u %lld %u %lld %lld %lld %lld %u %d %d %d %lld %u\n",
         result, root->file == original && !original->next &&
         left_files[0].file == original && right_files[0].file == original &&
         git_entries[0].file == original && left.git_status_first_file == original &&
         left.git_status_last_file == original,
         root->total_files, root->total_bytes, root->matching_files,
         root->matching_bytes, root->tagged_files, root->tagged_bytes,
         stats.disk_total_bytes, stats.disk_matching_bytes, stats.disk_tagged_bytes,
         stats.archive_member_count, original->tagged,
         original->archive_packed_size_known,
         S_ISREG(original->stat_struct.st_mode),
         (long long)original->stat_struct.st_size,
         (unsigned int)(original->stat_struct.st_mode & 0777));
  if (result == 0) {
    info.st_mode = S_IFREG | 0644;
    info.st_size = 4;
    if (strcmp(argv[1], "new-dir-full") == 0 ||
        strcmp(argv[1], "existing-dir-full") == 0)
      stats.disk_total_directories = UINT_MAX;
    if (strcmp(argv[1], "new-dir-short") == 0 ||
        strcmp(argv[1], "new-dir-last") == 0)
      stats.disk_total_directories = UINT_MAX - 1;
    if (strcmp(argv[1], "existing-dir-full") == 0) {
      struct stat directory_info = {0};
      directory_info.st_mode = S_IFDIR | 0755;
      stats.disk_total_directories--;
      if (TryInsertArchiveDirEntry(NULL, root, "nested", &directory_info, &stats) != 0)
        return 2;
    }
    result = ArchiveUpsertFileEntry(
        &context, root,
        strcmp(argv[1], "new-dir-short") == 0 ? "nested/deeper/new.bin" : "nested/new.bin",
        &info, &stats);
    printf("%d %lld %lld %lld %lld %u %u %u %lld\n", result,
           stats.disk_total_files, stats.disk_total_bytes, stats.disk_matching_files,
           stats.disk_matching_bytes, stats.archive_member_count,
           stats.disk_total_directories,
           root->sub_tree ? root->sub_tree->total_files : 0,
           root->sub_tree ? root->sub_tree->total_bytes : 0);
  }
  DeleteTree(root);
  return 0;
}
