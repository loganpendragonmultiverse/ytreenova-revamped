#include "ytnova_batch_rename.h"
#include "ytnova_i18n.h"
#include "ytnova_ui.h"

#include <ctype.h>
#include <string.h>

enum { BATCH_PREVIEW_ROWS = 32, BATCH_PREVIEW_MARGIN = 12 };

typedef enum { KEEP_CASE, LOWER_CASE, UPPER_CASE, NUMBER_NAMES } BatchRenameMode;

typedef struct {
  char *pattern;
  BatchRenameMode mode;
  unsigned int sequence;
  unsigned int applied;
  unsigned int skipped;
  unsigned int failed;
  BOOL apply_all;
} BatchRenameState;

static BOOL RenameContainsControl(const char *name) {
  for (; *name; ++name)
    if (iscntrl((unsigned char)*name))
      return TRUE;
  return FALSE;
}

static BOOL BuildBatchName(BatchRenameState *state, FileEntry *file,
                            char *result) {
  char expanded[PATH_LENGTH + 1];
  char *pattern = state->pattern;
  state->sequence++;

  if (state->mode == NUMBER_NAMES) {
    char number[32];
    (void)snprintf(number, sizeof(number), "%u", state->sequence);
    if (String_Replace(expanded, sizeof(expanded), pattern, "#", number) != 0)
      return FALSE;
    pattern = expanded;
  }
  if (BuildFilename(file->name, pattern, result) != 0)
    return FALSE;
  for (char *ch = result; *ch; ++ch) {
    unsigned char value = (unsigned char)*ch;
    if (value < 0x80 && state->mode == UPPER_CASE)
      *ch = (char)toupper(value);
    if (value < 0x80 && state->mode == LOWER_CASE)
      *ch = (char)tolower(value);
  }
  return result[0] && !strchr(result, '/') && strcmp(result, ".") != 0 &&
         strcmp(result, "..") != 0 && !RenameContainsControl(result);
}

static BOOL AddRenameRows(UIHelpPopupRow *rows, size_t *count,
                           const char *label, const char *name, int width) {
  for (; *name && *count < BATCH_PREVIEW_ROWS; label = NULL) {
    char *part = StrLeft(name, (size_t)width);
    size_t length = strlen(part);
    if (!length) {
      free(part);
      return FALSE;
    }
    rows[*count] = (UIHelpPopupRow){
        .kind = UI_HELP_POPUP_TEXT, .prefix = label, .text = part};
    (*count)++;
    name += length;
  }
  return *name == '\0';
}

static int ReadBatchChoice(ViewContext *ctx, int ch, void *data) {
  int *choice = data;
  (void)ctx;
  switch (ch) {
  case 'y': case 'Y':
  case 'n': case 'N':
  case 'a': case 'A':
    *choice = toupper(ch);
    return 1;
  default:
    return 0;
  }
}

static int PreviewBatchRename(ViewContext *ctx, const char *old_name,
                              const char *new_name) {
  const UICommandStripCommand commands[] = {
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("Apply"), "Y", NULL, NULL},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("Skip"), "N", NULL, NULL},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("Apply all"), "A", NULL, NULL},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, N_("Cancel"), "Esc", NULL, NULL}};
  UIHelpPopupRow rows[BATCH_PREVIEW_ROWS];
  int choice = ESC;
  UIHelpPopupFooterSpec footer = {
      .commands = commands,
      .command_count = sizeof(commands) / sizeof(commands[0]),
      .key_handler = ReadBatchChoice,
      .key_data = &choice};
  size_t row_count = 0;
  int width = MINIMUM(ctx->layout.main_win_width, COLS) - BATCH_PREVIEW_MARGIN;

  if (width > 0 &&
      AddRenameRows(rows, &row_count, _("From"), old_name, width) &&
      AddRenameRows(rows, &row_count, _("To"), new_name, width))
    (void)UI_ShowHelpPopupWithFooter(ctx, N_("Batch rename preview"), rows,
                                     row_count, &footer);
  for (size_t index = 0; index < row_count; ++index)
    free((void *)rows[index].text);
  return choice;
}

static int ApplyBatchRename(ViewContext *ctx, FileEntry *file,
                             WalkingPackage *package) {
  BatchRenameState *state = package->function_data.rename.batch_state;
  YtreeNovaPanel *other = ctx->active == ctx->left ? ctx->right : ctx->left;
  char name[PATH_LENGTH + 1];
  int choice = 'A';
  BOOL other_tagged = ctx->is_split_screen && other &&
                      other->vol == ctx->active->vol &&
                      PanelTags_FileIsTagged(other, file);

  package->new_fe_ptr = file;
  if (!BuildBatchName(state, file, name) || !S_ISREG(file->stat_struct.st_mode) ||
      RenameContainsControl(file->name)) {
    state->failed++;
    return 0;
  }
  if (strcmp(file->name, name) == 0) {
    state->skipped++;
    return 0;
  }
  if (!state->apply_all)
    choice = PreviewBatchRename(ctx, file->name, name);
  if (choice == ESC)
    return -1;
  if (choice == 'N') {
    state->skipped++;
    return 0;
  }
  state->apply_all = choice == 'A';

  PanelTags_RecordFileState(ctx->active, file, FALSE);
  if (other_tagged)
    PanelTags_RecordFileState(other, file, FALSE);
  if (RenameFileNoReplace(ctx, file, name, &package->new_fe_ptr) == 0)
    state->applied++;
  else
    state->failed++;
  PanelTags_RecordFileState(ctx->active, package->new_fe_ptr, TRUE);
  if (other_tagged)
    PanelTags_RecordFileState(other, package->new_fe_ptr, TRUE);
  return 0;
}

static void ParseBatchMode(BatchRenameState *state, char *pattern) {
  static const struct {
    const char *prefix;
    BatchRenameMode mode;
  } modes[] = {
      {"@lower:", LOWER_CASE}, {"@upper:", UPPER_CASE}, {"@number:", NUMBER_NAMES}};

  state->pattern = pattern;
  for (size_t index = 0; index < sizeof(modes) / sizeof(modes[0]); ++index) {
    size_t length = strlen(modes[index].prefix);
    if (strncmp(pattern, modes[index].prefix, length) == 0) {
      state->mode = modes[index].mode;
      state->pattern += length;
      break;
    }
  }
}

BOOL UI_BatchRenameTagged(ViewContext *ctx, DirEntry *directory) {
  BatchRenameState state = {0};
  WalkingPackage package = {0};
  char pattern[PATH_LENGTH + 1] = "*";
  const UIPromptOptions options = {.replace_prefill_on_type = TRUE};

  if (UI_ReadStringWithPromptOptions(ctx, ctx->active,
         "RENAME TAGGED FILES TO:", pattern, PATH_LENGTH, HST_FILE, &options) != CR)
    return FALSE;
  ParseBatchMode(&state, pattern);
  if (!state.pattern[0] ||
      (state.mode == NUMBER_NAMES && !strchr(state.pattern, '#'))) {
    UI_ShowStatusLineError(ctx, "Use a rename pattern with # for numbering.");
    return FALSE;
  }
  package.function_data.rename.batch_state = &state;
  FileTags_WalkTaggedFiles(ctx, directory->start_file, directory->cursor_pos,
                           ApplyBatchRename, &package);
  InvalidateVolumePanels(ctx, ctx->active->vol);
  BuildFileEntryList(ctx, ctx->active);
  UI_RefreshSyncPanels(ctx, directory);
  UI_ShowStatusLineNotice(ctx, "Batch rename: %u applied, %u skipped, %u failed.",
                           state.applied, state.skipped, state.failed);
  return TRUE;
}
