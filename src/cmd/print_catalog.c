#include "ytnova_print_catalog.h"

#include <stdlib.h>
#include <string.h>

typedef struct {
  const char *name;
  const DirEntry *directory;
} CatalogEntry;

int PrintCatalogRecord(FILE *out, const char *path, BOOL directory) {
  for (const unsigned char *ch = (const unsigned char *)path; *ch; ++ch) {
    if (*ch < ' ' || *ch == '\177' || *ch == '\\') {
      if (fprintf(out, "\\x%02X", (unsigned int)*ch) < 0)
        return -1;
    } else if (fputc(*ch, out) == EOF) {
      return -1;
    }
  }
  if (directory && fputc('/', out) == EOF)
    return -1;
  return fputc('\n', out) == EOF ? -1 : 0;
}

static int CompareCatalogEntries(const void *left, const void *right) {
  const CatalogEntry *a = left;
  const CatalogEntry *b = right;
  int order = strcmp(a->name, b->name);

  if (order == 0)
    order = (a->directory == NULL) - (b->directory == NULL);
  return order;
}

static size_t CountCatalogEntries(const DirEntry *root) {
  size_t count = 0;

  for (const DirEntry *dir = root->sub_tree; dir; dir = dir->next)
    count++;
  for (const FileEntry *file = root->file; file; file = file->next)
    count++;
  return count;
}

static size_t CollectCatalogEntries(const DirEntry *root, CatalogEntry *entries,
                                    BOOL hide_dot_files) {
  size_t index = 0;

  for (const DirEntry *dir = root->sub_tree; dir; dir = dir->next) {
    if (!hide_dot_files || dir->name[0] != '.')
      entries[index++] = (CatalogEntry){dir->name, dir};
  }
  for (const FileEntry *file = root->file; file; file = file->next) {
    if (!hide_dot_files || file->name[0] != '.')
      entries[index++] = (CatalogEntry){file->name, NULL};
  }
  return index;
}

static int PrintCatalogChildren(FILE *out, const DirEntry *root, char *path,
                                size_t prefix_len, BOOL hide_dot_files) {
  CatalogEntry *entries;
  size_t capacity;
  size_t count;
  int result = 0;

  if (root->unlogged_flag || root->not_scanned)
    return 0;

  capacity = CountCatalogEntries(root);
  if (capacity == 0)
    return 0;
  entries = calloc(capacity, sizeof(*entries));
  if (!entries)
    return -1;

  count = CollectCatalogEntries(root, entries, hide_dot_files);
  qsort(entries, count, sizeof(*entries), CompareCatalogEntries);

  for (size_t index = 0; index < count; index++) {
    const CatalogEntry *entry = &entries[index];
    size_t remaining = PATH_LENGTH + 1 - prefix_len;
    int written = snprintf(path + prefix_len, remaining, "%s%s",
                           prefix_len ? "/" : "", entry->name);
    if (written < 0 || (size_t)written >= remaining ||
        PrintCatalogRecord(out, path, entry->directory != NULL) != 0 ||
        (entry->directory &&
         PrintCatalogChildren(out, entry->directory, path,
                              prefix_len + (size_t)written, hide_dot_files) != 0)) {
      result = -1;
      break;
    }
  }

  free(entries);
  return result;
}

int PrintCatalogTree(FILE *out, const DirEntry *root, BOOL hide_dot_files) {
  char path[PATH_LENGTH + 1];
  return PrintCatalogChildren(out, root, path, 0, hide_dot_files);
}
