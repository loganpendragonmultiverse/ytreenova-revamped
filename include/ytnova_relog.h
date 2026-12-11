#ifndef YTNOVA_RELOG_H
#define YTNOVA_RELOG_H
#include "ytnova_defs.h"

typedef struct RelogSnapshot RelogSnapshot;
typedef enum {
  LOG_PATH_CANCELLED,
  LOG_PATH_FAILED,
  LOG_PATH_CHANGED,
  LOG_PATH_RELOGGED
} LogPathOutcome;
LogPathOutcome LogDiskFromPrompt(ViewContext *ctx, YtreeNovaPanel *panel,
                                  char *path);
BOOL Relog_MarkAcceptedFileRequest(YtreeNovaPanel *panel);
BOOL Relog_IsCurrentPath(const YtreeNovaPanel *panel, const char *path);
RelogSnapshot *Relog_Capture(ViewContext *ctx, const struct Volume *volume);
BOOL Relog_Restore(ViewContext *ctx, const RelogSnapshot *snapshot,
                    struct Volume *volume, BOOL topology_changed);
void Relog_Free(RelogSnapshot *snapshot);
#endif
