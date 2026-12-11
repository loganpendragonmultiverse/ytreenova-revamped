#ifndef YTNOVA_PRINT_CATALOG_H
#define YTNOVA_PRINT_CATALOG_H

#include "ytnova_defs.h"

int PrintCatalogTree(FILE *out, const DirEntry *root, BOOL hide_dot_files);
int PrintCatalogRecord(FILE *out, const char *path, BOOL directory);

#endif
