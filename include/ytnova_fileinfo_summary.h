#ifndef YTNOVA_FILEINFO_SUMMARY_H
#define YTNOVA_FILEINFO_SUMMARY_H

#include "ytnova_defs.h"
#include "ytnova_runtime_capture.h"

/* Internal event, intercepted before key/action dispatch. */
#define FILEINFO_SUMMARY_EVENT (-2)

typedef struct {
  BOOL published_changed;
  RuntimeCaptureStatus outcome;
} FileInfoSummaryResult;

extern BOOL FileInfoSummaryPending(const ViewContext *ctx);
extern FileInfoSummaryResult FileInfoSummaryPrepare(ViewContext *ctx);
extern BOOL FileInfoSummaryDescribe(const ViewContext *ctx,
                                    const YtreeNovaPanel *panel,
                                    const FileEntry *file, char *text,
                                    size_t capacity);
extern void FileInfoSummaryInvalidate(YtreeNovaPanel *panel);
extern void FileInfoSummaryCleanup(ViewContext *ctx);

#endif
