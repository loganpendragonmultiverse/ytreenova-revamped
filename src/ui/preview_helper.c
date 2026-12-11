#include "ytnova_preview.h"
#include "ytnova_appstate_modal.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_runtime_capture.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define PREVIEW_HELPER_LIMIT (64U * 1024U)
#define PREVIEW_HELPER_TIMEOUT_MS 650

void PreviewHelper_Clear(PanelPreviewState *state) {
  if (state->helper_cache[0])
    unlink(state->helper_cache);
  state->helper[0] = state->helper_cache[0] = '\0';
  memset(&state->helper_stat, 0, sizeof(state->helper_stat));
}

static BOOL SamePreviewFile(const struct stat *left, const struct stat *right) {
  return left->st_dev == right->st_dev && left->st_ino == right->st_ino &&
         left->st_size == right->st_size &&
         left->st_mtim.tv_sec == right->st_mtim.tv_sec &&
         left->st_mtim.tv_nsec == right->st_mtim.tv_nsec &&
         left->st_ctim.tv_sec == right->st_ctim.tv_sec &&
         left->st_ctim.tv_nsec == right->st_ctim.tv_nsec;
}

static BOOL IsPlainPreview(const RuntimeCaptureResult *output) {
  if (output->status != RUNTIME_CAPTURE_OK || output->length == 0)
    return FALSE;
  for (size_t index = 0; index < output->length; ++index) {
    unsigned char byte = (unsigned char)output->output[index];
    if ((byte < ' ' && byte != '\r' && byte != '\n' && byte != '\t') ||
        byte == 0x7f)
      return FALSE;
  }
  return TRUE;
}

static void SaveHelperPreview(PanelPreviewState *state,
                              const RuntimeCaptureResult *output) {
  FILE *stream;
  BOOL written;
  int fd;

  if (!Path_CreateTempFile(state->helper_cache, sizeof(state->helper_cache),
                           "ytnova_render_", FALSE, &fd))
    return;
  stream = fdopen(fd, "wb");
  if (!stream) {
    close(fd);
    written = FALSE;
  } else {
    written = fwrite(output->output, 1, output->length, stream) == output->length;
    if (fclose(stream) != 0)
      written = FALSE;
  }
  if (!written) {
    unlink(state->helper_cache);
    state->helper_cache[0] = '\0';
  }
}

static void CaptureHelperPreview(PanelPreviewState *state, const char *file) {
  char *const argv[] = {state->helper, (char *)file, NULL};
  const RuntimeCaptureRequest request = {
      argv, NULL, PREVIEW_HELPER_LIMIT, PREVIEW_HELPER_TIMEOUT_MS, NULL, NULL};
  RuntimeCaptureResult output = RuntimeCaptureRun(&request);
  struct stat captured;

  if (IsPlainPreview(&output) && lstat(file, &captured) == 0 &&
      S_ISREG(captured.st_mode) && SamePreviewFile(&captured, &state->helper_stat))
    SaveHelperPreview(state, &output);
  free(output.output);
}

const char *PreviewHelper_Path(const ViewContext *ctx, YtreeNovaPanel *panel,
                               const char *file) {
  const char *program = GetProfileValue(ctx, "PREVIEW_HELPER");
  PanelPreviewState state;
  struct stat current;

  if (program[0] != FILE_SEPARATOR_CHAR || strlen(program) >= sizeof(state.helper) ||
      lstat(file, &current) != 0 || !S_ISREG(current.st_mode))
    return file;
  if (strcmp(program, panel->preview.helper) == 0 &&
      SamePreviewFile(&current, &panel->preview.helper_stat) &&
      (!panel->preview.helper_cache[0] || access(panel->preview.helper_cache, R_OK) == 0))
    return panel->preview.helper_cache[0] ? panel->preview.helper_cache : file;

  state = panel->preview;
  PreviewHelper_Clear(&state);
  (void)snprintf(state.helper, sizeof(state.helper), "%s", program);
  state.helper_stat = current;
  CaptureHelperPreview(&state, file);
  if (!AppStateCommitPanelPreview(panel, &state)) {
    PreviewHelper_Clear(&state);
    return file;
  }
  return panel->preview.helper_cache[0] ? panel->preview.helper_cache : file;
}
