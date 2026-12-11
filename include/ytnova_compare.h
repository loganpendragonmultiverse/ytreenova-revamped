#ifndef YTNOVA_COMPARE_H
#define YTNOVA_COMPARE_H

#include "ytnova_defs.h"

#define COMPARE_INPUT_MAX (1024U * 1024U)
extern void CompareView_Open(ViewContext *ctx, const char *source,
                              const char *target, const char *target_identity);

#endif
