#ifndef YTNOVA_PROVIDER_H
#define YTNOVA_PROVIDER_H

#include "ytnova_runtime_capture.h"

/* These are tracked providers only. Interactive commands and the detached
 * Applications launcher retain their existing terminal and shell behavior. */
typedef enum { PROVIDER_APP, PROVIDER_PREVIEW } ProviderKind;

RuntimeCaptureResult ProviderRun(ProviderKind kind, char *const *argv,
                                 const char *directory, int (*cancelled)(void *),
                                 void *control);
const char *ProviderStatus(RuntimeCaptureStatus status);

#endif
