#include "ytnova_appstate_actions.h"
#include "ytnova_appstate_volume.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"

#include <errno.h>
#include <string.h>

typedef struct {
  char label[96];
  const char *prefill;
  BOOL hard;
} LinkPrompt;

enum { LINK_TYPE_F3 = 3 };

static void UpdateLinkPrompt(LinkPrompt *prompt) {
  const char *type = prompt->hard ? _("hard link") : _("symbolic link");
  (void)snprintf(prompt->label, sizeof(prompt->label), _("LINK TARGET [%s]:"),
                 type);
}

static BOOL SelectLinkType(ViewContext *ctx, YtreeNovaPanel *panel, int ch,
                           const char *buffer, int max_len, int *cursor,
                           void *data) {
  LinkPrompt *prompt = data;
  (void)ctx;
  (void)panel;
  (void)max_len;

  /* Keep s and h available as filename characters after editing begins. */
  if (ch == KEY_F(LINK_TYPE_F3)) {
    prompt->hard = !prompt->hard;
  } else if ((ch == 's' || ch == 'h') &&
             *cursor == StrVisualLength(prompt->prefill) &&
             strcmp(buffer, prompt->prefill) == 0) {
    prompt->hard = ch == 'h';
  } else {
    return FALSE;
  }
  UpdateLinkPrompt(prompt);
  return TRUE;
}

static struct Volume *LinkOwnerVolume(ViewContext *ctx, DirEntry *owner) {
  struct Volume *volume;
  struct Volume *next;
  while (owner->up_tree)
    owner = owner->up_tree;
  HASH_ITER(hh, ctx->volumes_head, volume, next) {
    if (volume->vol_stats.tree == owner)
      return volume;
  }
  return NULL;
}

BOOL UI_CreateLink(ViewContext *ctx, DirEntry *dir, const FileEntry *selected) {
  static const UICommandStripCommand hints[] = {
      {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("prompt.hints", "symbolic"), "s", NULL,
       "prompt.hints"},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("prompt.hints", "hard"), "h", NULL,
       "prompt.hints"},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("prompt.hints", "type"), "F3", NULL,
       "prompt.hints"},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("prompt.hints", "clear"), "Ctrl+U", NULL,
       "prompt.hints"},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("prompt.hints", "OK"), "Enter", NULL,
       "prompt.hints"},
      {UI_COMMAND_LAYOUT_KEY_PREFIX, NP_("prompt.hints", "cancel"), "Esc", NULL,
       "prompt.hints"}};
  char prefill[PATH_LENGTH + 1];
  char target[PATH_LENGTH + 1];
  char name[PATH_LENGTH + 1] = {0};
  DirEntry *owner = selected ? selected->dir_entry : dir;
  LinkPrompt prompt = {.prefill = prefill};
  const UIPromptOptions options = {
      .hints_override = hints,
      .hints_override_count = sizeof(hints) / sizeof(hints[0]),
      .action_handler = SelectLinkType,
      .action_data = &prompt,
      .replace_prefill_on_type = TRUE,
  };
  struct Volume *volume = owner ? LinkOwnerVolume(ctx, owner) : NULL;
  int result;

  if (!volume || (volume->vol_stats.log_mode != DISK_MODE &&
                  volume->vol_stats.log_mode != USER_MODE))
    return FALSE;
  if (!AppStateValidatedDispatchSurface("surface.filesystem-mutation-result") ||
      !AppStateValidatedEvent("event.filesystem-mutation-result"))
    return FALSE;

  if (selected)
    (void)snprintf(prefill, sizeof(prefill), "%s", selected->name);
  else
    (void)GetPath(owner, prefill);
  memcpy(target, prefill, strlen(prefill) + 1);
  UpdateLinkPrompt(&prompt);
  ClearHelp(ctx);
  if (UI_ReadStringWithPromptOptions(ctx, ctx->active, prompt.label, target,
                                      sizeof(target), HST_FILE, &options) != CR ||
      !target[0] || UI_ReadString(ctx, ctx->active, "LINK NAME:", name,
                                  sizeof(name), HST_FILE) != CR || !name[0])
    return FALSE;

  result = MakeLink(owner, target, name, prompt.hard);
  if (result == EEXIST)
    UI_Message(ctx, "Link destination already exists");
  else if (result == EINVAL)
    UI_Message(ctx, "Enter a name within the selected directory");
  else if (result != 0)
    UI_Message(ctx, "Cannot create link*%s", strerror(result));
  else {
    (void)AppStateCommitVolumeGeneration(volume);
    RecalculateSysStats(ctx, &volume->vol_stats);
  }
  return result == 0;
}
