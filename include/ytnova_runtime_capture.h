/***************************************************************************
 * Bounded, synchronous capture for short-lived metadata/preview providers.
 ***************************************************************************/
#ifndef YTNOVA_RUNTIME_CAPTURE_H
#define YTNOVA_RUNTIME_CAPTURE_H

#include <stddef.h>

/* Metadata helpers are small, opportunistic queries, never user applications. */
#define RUNTIME_CAPTURE_METADATA_BYTES (1024U * 1024U)
#define RUNTIME_CAPTURE_METADATA_MS 2000

typedef enum {
  RUNTIME_CAPTURE_OK,
  RUNTIME_CAPTURE_EXIT_ERROR,
  RUNTIME_CAPTURE_SIGNALLED,
  RUNTIME_CAPTURE_TIMEOUT,
  RUNTIME_CAPTURE_CANCELLED,
  RUNTIME_CAPTURE_OUTPUT_LIMIT,
  RUNTIME_CAPTURE_ERROR
} RuntimeCaptureStatus;

typedef struct {
  char *const *argv;
  const char *working_directory;
  size_t output_limit;
  int timeout_ms;
  /* Called between nonblocking reads; must return promptly. Nonzero cancels. */
  int (*cancelled)(void *data);
  void *cancel_data;
} RuntimeCaptureRequest;

typedef struct {
  RuntimeCaptureStatus status;
  /* Always caller-owned (free), including partial output on failure. NULL if
   * allocation/setup failed. length includes embedded NULs; output[length]=0. */
  char *output;
  size_t length;
  int wait_status;
  int error_number;
} RuntimeCaptureResult;

/* Arguments and working directory are borrowed for this call. Standard input
 * and error use the null device. Standard output is captured. Other inherited
 * descriptors are closed before exec. The provider
 * and descendants remaining in its private process group are killed on exit;
 * the direct child is reaped. Providers must not daemonize or leave the group.
 * This API is never appropriate for detached or interactive applications. */
extern RuntimeCaptureResult RuntimeCaptureRun(const RuntimeCaptureRequest *request);

#endif
