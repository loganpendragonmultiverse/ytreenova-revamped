#ifndef YTNOVA_COMPARE_H
#define YTNOVA_COMPARE_H

#include "ytnova_defs.h"
#include "ytnova_transfer.h"

#define COMPARE_INPUT_MAX (1024U * 1024U)
extern void CompareView_Open(ViewContext *ctx, const char *source,
                              const char *target, const char *source_identity,
                              const char *target_identity);
extern void FileCompare_RunPair(ViewContext *ctx, const TransferEndpoint *source,
                                 const TransferEndpoint *target,
                                 BOOL immutable_disk_inputs);

#endif
