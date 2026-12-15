#include "ytnova_directory_sync.h"
#include "interactions_panel_paths.h"
#include "ytnova_appstate_actions.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_runtime_capture.h"
#include "ytnova_ui.h"

#include <stdlib.h>
#include <string.h>

enum {
  SYNC_PREVIEW_MAX_ROWS = 256,
  SYNC_OUTPUT_BYTES = 128 * 1024,
  SYNC_PREVIEW_MS = 30000,
  SYNC_APPLY_MS = 3600000
};

typedef struct {
  char path[PATH_LENGTH + 1];
  dev_t device;
  ino_t inode;
} SyncDirectory;

static BOOL ResolveSyncDirectory(const char *input, SyncDirectory *directory) {
  char *resolved = realpath(input, NULL);
  struct stat status;
  BOOL ok = FALSE;

  if (resolved && strlen(resolved) < sizeof(directory->path) &&
      stat(resolved, &status) == 0 && S_ISDIR(status.st_mode)) {
    snprintf(directory->path, sizeof(directory->path), "%s", resolved);
    directory->device = status.st_dev;
    directory->inode = status.st_ino;
    ok = TRUE;
  }
  free(resolved);
  return ok;
}

static BOOL SyncDirectoryStillMatches(const SyncDirectory *directory) {
  SyncDirectory current;

  return ResolveSyncDirectory(directory->path, &current) &&
         strcmp(current.path, directory->path) == 0 &&
         current.device == directory->device && current.inode == directory->inode;
}

static BOOL SyncPathContains(const char *parent, const char *child) {
  size_t length = strlen(parent);

  return strcmp(parent, FILE_SEPARATOR_STRING) == 0 ||
         (strncmp(child, parent, length) == 0 &&
          (child[length] == FILE_SEPARATOR_CHAR || child[length] == '\0'));
}

static int SyncCancelled(void *data) {
  return !Progress_Update(data, 0, 0);
}

static RuntimeCaptureResult RunDirectorySync(ViewContext *ctx,
                                              const SyncDirectory *source,
                                              const SyncDirectory *destination,
                                              BOOL preview) {
  char contents[PATH_LENGTH + 2];
  char target[PATH_LENGTH + 1];
  char *argv[] = {"rsync", "--recursive", "--times", "--omit-dir-times",
                  "--links", "--safe-links", "--checksum",
                  preview ? "--dry-run" : "--quiet",
                  preview ? "--out-format=%i\t%C\t%n%L" : "--no-motd",
                  "--", contents, target, NULL};
  RuntimeCaptureRequest request = {
      argv, NULL, SYNC_OUTPUT_BYTES,
      preview ? SYNC_PREVIEW_MS : SYNC_APPLY_MS, SyncCancelled, ctx};
  RuntimeCaptureResult result;

  snprintf(contents, sizeof(contents), "%s/", source->path);
  snprintf(target, sizeof(target), "%s", destination->path);
  Progress_Start(ctx, preview ? _("SYNC PREVIEW") : _("DIRECTORY SYNC"),
                 source->path, destination->path, 0, 0);
  result = RuntimeCaptureRun(&request);
  Progress_Finish(ctx);
  return result;
}

static int SyncPreviewKey(ViewContext *ctx, int key, void *data) {
  int *approved = data;
  (void)ctx;

  if (key == 'D' || key == 'R') {
    *approved = key;
    return 1;
  }
  if (key == CR || key == LF || key == 'y' || key == 'Y') {
    *approved = TRUE;
    return 1;
  }
  return 0;
}

static void HideSyncPlanChecksum(char *line) {
  size_t item_len = strcspn(line, "\t");
  const char *name;

  if (line[item_len] == '\0')
    return;
  name = strchr(line + item_len + 1, '\t');
  if (name) {
    line[item_len] = ' ';
    memmove(line + item_len + 1, name + 1, strlen(name + 1) + 1);
  }
}

static int ShowSyncPlan(ViewContext *ctx, const SyncDirectory *source,
                         const SyncDirectory *destination, const char *plan) {
  static const UICommandStripCommand commands[] = {
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("apply sync"), "Enter", NULL, NULL},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("review removal"), "D", NULL, NULL},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("restore file"), "R", NULL, NULL},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("cancel"), "Esc", NULL, NULL}};
  UIHelpPopupRow rows[SYNC_PREVIEW_MAX_ROWS] = {
      {.kind = UI_HELP_POPUP_TEXT, .text = source->path},
      {.kind = UI_HELP_POPUP_TEXT, .text = destination->path}};
  int approved = FALSE;
  const UIHelpPopupFooterSpec footer = {
      .commands = commands, .command_count = sizeof(commands) / sizeof(commands[0]),
      .key_handler = SyncPreviewKey, .key_data = &approved};
  char *copy = strdup(plan), *remaining = NULL;
  size_t count = 2;
  char *line;

  if (!copy)
    return FALSE;
  rows[0].prefix = _("Source:");
  rows[1].prefix = _("Destination:");
  for (line = strtok_r(copy, "\n", &remaining); line;
       line = strtok_r(NULL, "\n", &remaining)) {
    if (count == SYNC_PREVIEW_MAX_ROWS) {
      free(copy);
      UI_ShowStatusLineError(ctx, "Sync preview has too many rows. Select a smaller directory.");
      return FALSE;
    }
    HideSyncPlanChecksum(line);
    rows[count++] = (UIHelpPopupRow){.kind = UI_HELP_POPUP_TEXT, .text = line};
  }
  (void)UI_ShowHelpPopupWithFooter(ctx, _("Sync preview (no deletions)"), rows,
                                  count, &footer);
  free(copy);
  return approved;
}

static void ApplySyncPlan(ViewContext *ctx, const SyncDirectory *source,
                          const SyncDirectory *destination,
                          RuntimeCaptureResult plan) {
  RuntimeCaptureResult verify, applied;
  BOOL unchanged;

  if (!SyncDirectoryStillMatches(source) || !SyncDirectoryStillMatches(destination)) {
    UI_ShowStatusLineError(ctx, "Sync directories changed. Preview again.");
    return;
  }
  verify = RunDirectorySync(ctx, source, destination, TRUE);
  unchanged = verify.status == RUNTIME_CAPTURE_OK && verify.length == plan.length &&
              memcmp(verify.output, plan.output, plan.length) == 0;
  free(verify.output);
  if (!unchanged || !SyncDirectoryStillMatches(source) ||
      !SyncDirectoryStillMatches(destination)) {
    UI_ShowStatusLineError(ctx, "Sync plan changed or could not be verified. Preview again.");
    return;
  }
  applied = RunDirectorySync(ctx, source, destination, FALSE);
  free(applied.output);
  if (applied.status == RUNTIME_CAPTURE_OK)
    UI_ShowStatusLineNotice(ctx, "Directory sync complete");
  else
    UI_ShowStatusLineError(ctx, "Directory sync incomplete. Completed transfers remain.");
}

void UI_SyncDirectory(ViewContext *ctx, DirEntry *directory) {
  char input[PATH_LENGTH + 1] = "";
  char path[PATH_LENGTH + 1];
  SyncDirectory source, destination;
  RuntimeCaptureResult plan;
  const UIPromptOptions options = {.suppress_history_record = TRUE};

  if (!ctx || !directory ||
      !AppStateValidatedDispatchSurface("surface.filesystem-mutation-result") ||
      !AppStateValidatedEvent("event.filesystem-mutation-result"))
    return;
  if (!ResolveSyncDirectory(GetPath(directory, path), &source)) {
    UI_ShowStatusLineError(ctx, "Sync source is unavailable");
    return;
  }
  if (ctx->is_split_screen) {
    YtreeNovaPanel *peer = ctx->active == ctx->left ? ctx->right : ctx->left;
    if (peer && peer->vol && peer->vol->vol_stats.log_mode != ARCHIVE_MODE)
      (void)UI_GetPanelSelectedDirPath(ctx, peer, input);
  }
  if (UI_ReadStringWithPromptOptions(ctx, ctx->active, "Sync destination directory:",
                                      input, PATH_LENGTH, HST_SYNC_DESTINATION,
                                      &options) != CR ||
      !input[0])
    return;

  if ((input[0] != FILE_SEPARATOR_CHAR &&
       (Path_Join(path, sizeof(path), source.path, input) != 0 ||
        !ResolveSyncDirectory(path, &destination))) ||
      (input[0] == FILE_SEPARATOR_CHAR && !ResolveSyncDirectory(input, &destination))) {
    UI_ShowStatusLineError(ctx, "Choose an existing local destination directory");
    return;
  }
  if (SyncPathContains(source.path, destination.path) ||
      SyncPathContains(destination.path, source.path)) {
    UI_ShowStatusLineError(ctx, "Sync requires separate, non-overlapping directories");
    return;
  }

  plan = RunDirectorySync(ctx, &source, &destination, TRUE);
  if (plan.status != RUNTIME_CAPTURE_OK) {
    UI_ShowStatusLineError(ctx, "Unable to preview sync. Check rsync and directory access.");
  } else {
    InsHistory(ctx, destination.path, HST_SYNC_DESTINATION);
    int choice = ShowSyncPlan(ctx, &source, &destination,
                              plan.length ? plan.output : _("Directory sync has no updates"));
    if (choice == 'D' || choice == 'R') {
      if (SyncDirectoryStillMatches(&source) && SyncDirectoryStillMatches(&destination))
        UI_SyncRecover(ctx, source.path, destination.path, choice == 'R');
      else
        UI_ShowStatusLineError(ctx, "Sync directories changed. Preview again.");
    } else if (choice && plan.length) {
      ApplySyncPlan(ctx, &source, &destination, plan);
    }
  }
  free(plan.output);
}
