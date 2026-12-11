/***************************************************************************
 *
 * watcher.h
 * File System Watcher Interface
 *
 * Provides a platform-independent abstraction for file system monitoring.
 * Currently implements Linux inotify backend.
 *
 ***************************************************************************/

#ifndef WATCHER_H
#define WATCHER_H

#include "ytnova_defs.h"

void Watcher_Init(ViewContext *ctx);
/* An empty path removes the current watch. */
void Watcher_SetDir(ViewContext *ctx, const char *path);
int Watcher_GetFD(const ViewContext *ctx);
BOOL Watcher_ProcessEvents(ViewContext *ctx);
BOOL Watcher_AfterMkdir(ViewContext *ctx, const char *parent, const char *name);
void Watcher_Close(ViewContext *ctx);

#endif /* WATCHER_H */
