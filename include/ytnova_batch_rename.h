#ifndef YTNOVA_BATCH_RENAME_H
#define YTNOVA_BATCH_RENAME_H

#include "ytnova_defs.h"

int RenameFileNoReplace(ViewContext *ctx, FileEntry *file, const char *new_name,
                        FileEntry **renamed);
BOOL UI_BatchRenameTagged(ViewContext *ctx, DirEntry *directory);

#endif
