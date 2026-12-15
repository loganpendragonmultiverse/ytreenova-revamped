#include "ytnova_provider.h"
#include "ytnova_i18n.h"
#include <errno.h>
#include <stdlib.h>

typedef struct {
  ProviderKind kind;
  int timeout_ms;
  size_t output_limit;
} ProviderPolicy;

static const ProviderPolicy policies[] = {
    {PROVIDER_APP, 30000, 64U * 1024U},
    {PROVIDER_PREVIEW, 650, 64U * 1024U},
};

static int PlainText(const RuntimeCaptureResult *capture) {
  if (!capture->length)
    return 0;
  for (size_t i = 0; i < capture->length; ++i) {
    unsigned char byte = (unsigned char)capture->output[i];
    if ((byte < ' ' && byte != '\r' && byte != '\n' && byte != '\t') ||
        byte == 0x7f)
      return 0;
  }
  return 1;
}

RuntimeCaptureResult ProviderRun(ProviderKind kind, char *const *argv,
                                 const char *directory, int (*cancelled)(void *),
                                 void *control) {
  RuntimeCaptureResult result = {RUNTIME_CAPTURE_ERROR, NULL, 0, 0, EINVAL};
  if (!argv || !argv[0] || !*argv[0])
    return result;
  if (kind == PROVIDER_PREVIEW &&
      (argv[0][0] != '/' || !argv[1] || !*argv[1] || argv[2]))
    return result;
  for (size_t i = 0; i < sizeof(policies) / sizeof(policies[0]); ++i) {
    const ProviderPolicy *policy = &policies[i];
    if (policy->kind != kind)
      continue;
    const RuntimeCaptureRequest request = {
        argv, directory, policy->output_limit, policy->timeout_ms, cancelled, control};
    result = RuntimeCaptureRun(&request);
    if (kind == PROVIDER_PREVIEW && result.status == RUNTIME_CAPTURE_OK &&
        !PlainText(&result)) {
      result.status = RUNTIME_CAPTURE_ERROR;
      result.error_number = EINVAL;
    }
    /* Never publish partial output or retain the output of a tracked app. */
    if (kind != PROVIDER_PREVIEW || result.status != RUNTIME_CAPTURE_OK) {
      free(result.output);
      result.output = NULL;
      result.length = 0;
    }
    return result;
  }
  return result;
}

const char *ProviderStatus(RuntimeCaptureStatus status) {
  switch (status) {
  case RUNTIME_CAPTURE_OK:
    return _("Completed");
  case RUNTIME_CAPTURE_EXIT_ERROR:
    return _("Command exited with an error");
  case RUNTIME_CAPTURE_TIMEOUT:
    return _("Time limit reached");
  case RUNTIME_CAPTURE_OUTPUT_LIMIT:
    return _("Output limit reached");
  case RUNTIME_CAPTURE_CANCELLED:
    return _("Cancelled");
  case RUNTIME_CAPTURE_SIGNALLED:
    return _("Stopped by a signal");
  default:
    return _("Could not run command");
  }
}
