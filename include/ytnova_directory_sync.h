#ifndef YTNOVA_DIRECTORY_SYNC_H
#define YTNOVA_DIRECTORY_SYNC_H

#include "ytnova_defs.h"

extern void UI_SyncDirectory(ViewContext *ctx, DirEntry *directory);

void UI_SyncRecover(ViewContext *ctx, const char *source, const char *destination,
                    BOOL restore);

#endif
