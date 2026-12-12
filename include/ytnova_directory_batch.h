#ifndef YTNOVA_DIRECTORY_BATCH_H
#define YTNOVA_DIRECTORY_BATCH_H

#include "ytnova_defs.h"

DirEntry *UI_DirectoryBatch(ViewContext *ctx, DirEntry *selected);
BOOL DirectoryHasExcludedBranches(const DirEntry *root);
int UI_CopyLoggedDirectory(ViewContext *ctx, const DirEntry *root,
                           const char *source,
                           const char *destination, const char *name);

#endif
