#include "ytnova_transfer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
  TransferArchiveDestination destination = {0};
  Statistic owner = {0};
  DirEntry *tree = NULL;
  char before[PATH_LENGTH + 1];
  char after[PATH_LENGTH + 1];
  int result;

  if (argc != 2 && argc != 4)
    return 2;
  if (!getcwd(before, sizeof(before)))
    return 2;
  if (argc == 4) {
    size_t capacity = strlen(argv[2]) + 1;
    tree = calloc(1, sizeof(*tree) + capacity);
    if (!tree)
      return 2;
    snprintf(tree->name, capacity, "%s", argv[2]);
    owner.tree = tree;
    owner.log_mode = ARCHIVE_MODE;
    snprintf(owner.log_path, sizeof(owner.log_path), "%s", argv[3]);
  }
  result = TransferResolveArchiveDestination(argv[1], tree ? &owner : NULL,
                                              &destination);
  if (!getcwd(after, sizeof(after)))
    return 2;
  printf("%d %u %d\n%s\n%s\n%s\n", result, destination.capabilities,
         strcmp(before, after) == 0, destination.log_path,
         destination.root_path, destination.member_directory);
  free(tree);
  return 0;
}
