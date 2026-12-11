#include "ytnova_fs.h"
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
  int result;
  int fd;

  if (argc != 5)
    return 2;
  if (strcmp(argv[1], "node") == 0) {
    result = ExtractArchiveNode(argv[2], argv[3], argv[4], NULL, NULL);
  } else if (strcmp(argv[1], "tree") == 0) {
    result = ExtractArchiveTree(argv[2], argv[3], argv[4], NULL, NULL);
  } else if (strcmp(argv[1], "entry") == 0) {
    fd = open(argv[4], O_CREAT | O_WRONLY | O_TRUNC, 0600);
    if (fd < 0)
      return 2;
    result = ExtractArchiveEntry(argv[2], argv[3], fd, NULL, NULL);
    close(fd);
  } else {
    return 2;
  }
  printf("%d\n", result);
  return 0;
}
