/***************************************************************************
 *
 * src/ui/dir_tags.c
 * Directory-Level Tagging Operations (Tag/Untag single and all directories)
 *
 ***************************************************************************/

#include "ytnova_appstate_panel.h"
#include "ytnova_appstate_visibility.h"
#include "ytnova_appstate_volume.h"
#include "ytnova_fs.h"
#include "ytnova_panel_anchor.h"
#include "ytnova_ui.h"

static void SetMatchingDirectoryTags(YtreeNovaPanel *panel, DirEntry *directory,
                                     const char *filespec, BOOL value) {
  Statistic *stats = &panel->vol->vol_stats;
  unsigned int tagged_files = 0;
  long long tagged_bytes = 0;
  FileEntry *file;
  long long file_delta;
  long long byte_delta;

  FsApplyFilespec(directory, filespec);
  for (file = directory->file; file; file = file->next) {
    if (panel->hide_dot_files && file->name[0] == '.')
      continue;
    if (file->matching && file->tagged != value) {
      file->tagged = value;
      PanelTags_RecordFileState(panel, file, value);
    }
    if (file->tagged) {
      tagged_files++;
      tagged_bytes += file->stat_struct.st_size;
    }
  }

  file_delta = (long long)tagged_files - directory->tagged_files;
  byte_delta = tagged_bytes - directory->tagged_bytes;
  if ((file_delta || byte_delta) &&
      AppStateCommitDirEntryTaggedPayload(directory, tagged_files, tagged_bytes)) {
    stats->disk_tagged_files += file_delta;
    stats->disk_tagged_bytes += byte_delta;
  }
}

static void RefreshDirectoryTags(ViewContext *ctx, YtreeNovaPanel *panel,
                                 DirEntry *directory) {
  (void)AppStateCommitDirEntryFileViewport(directory, 0, -1);
  DisplayFileWindow(ctx, panel, directory);
  RefreshWindow(panel->pan_file_window);
  UpdateStatsPanel(ctx, directory, &panel->vol->vol_stats);
}

void HandleTagDir(ViewContext *ctx, DirEntry *dir_entry, BOOL value,
                  YtreeNovaPanel *p) {
  SetMatchingDirectoryTags(p, dir_entry, PanelFilespec(p, p->vol), value);
  RefreshDirectoryTags(ctx, p, dir_entry);
}

void HandleTagAllDirs(ViewContext *ctx, struct Volume *vol, DirEntry *dir_entry,
                      BOOL value, YtreeNovaPanel *p) {
  const char *filespec = PanelFilespec(p, vol);

  for (int i = 0; i < vol->total_dirs; ++i) {
    DirEntry *directory = vol->dir_entry_list[i].dir_entry;
    if (PanelDirIsVisible(p, directory))
      SetMatchingDirectoryTags(p, directory, filespec, value);
  }
  RefreshDirectoryTags(ctx, p, dir_entry);
}

static void HandleInvertDirTags(ViewContext *ctx, DirEntry *dir_entry,
                                YtreeNovaPanel *p) {
  Statistic *s = &p->vol->vol_stats;
  FileEntry *fe_ptr;

  for (fe_ptr = dir_entry->file; fe_ptr; fe_ptr = fe_ptr->next) {
    if (p->hide_dot_files && fe_ptr->name[0] == '.')
      continue;

    if (!fe_ptr->matching)
      continue;

    fe_ptr->tagged = !fe_ptr->tagged;
    if (fe_ptr->tagged) {
      (void)AppStateCommitDirEntryTaggedPayload(
          dir_entry, dir_entry->tagged_files + 1,
          dir_entry->tagged_bytes + fe_ptr->stat_struct.st_size);
      s->disk_tagged_files++;
      s->disk_tagged_bytes += fe_ptr->stat_struct.st_size;
    } else {
      (void)AppStateCommitDirEntryTaggedPayload(
          dir_entry, dir_entry->tagged_files - 1,
          dir_entry->tagged_bytes - fe_ptr->stat_struct.st_size);
      s->disk_tagged_files--;
      s->disk_tagged_bytes -= fe_ptr->stat_struct.st_size;
    }
    PanelTags_RecordFileState(p, fe_ptr, fe_ptr->tagged);
  }

  (void)AppStateCommitDirEntryFileViewport(dir_entry, 0, -1);
  DisplayFileWindow(ctx, p, dir_entry);
  RefreshWindow(p->pan_file_window);
  UpdateStatsPanel(ctx, dir_entry, s);
}

static void HandleDirTaggedOnlyToggle(ViewContext *ctx, DirEntry *dir_entry,
                                      YtreeNovaPanel *p) {
  BOOL tagged_only =
      dir_entry->tagged_files ? !dir_entry->tagged_flag : FALSE;
  if (!AppStateCommitDirEntryTaggedFilter(dir_entry, tagged_only))
    return;

  BuildFileEntryList(ctx, p);
  (void)AppStateCommitDirEntryFileViewport(dir_entry, 0, 0);
  DisplayFileWindow(ctx, p, dir_entry);
  RefreshWindow(p->pan_file_window);
}

BOOL HandleDirTagActions(ViewContext *ctx, int action,
                         DirEntry **dir_entry_ptr, BOOL *need_dsp_help,
                         int *ch) {
  DirEntry *dir_entry = *dir_entry_ptr;
  switch (action) {
  case ACTION_TAG:
    HandleTagDir(ctx, dir_entry, TRUE, ctx->active);
    DirNav_Movedown(ctx, dir_entry_ptr, ctx->active);
    return TRUE;
  case ACTION_UNTAG:
    HandleTagDir(ctx, dir_entry, FALSE, ctx->active);
    DirNav_Movedown(ctx, dir_entry_ptr, ctx->active);
    return TRUE;
  case ACTION_TAG_ALL:
    HandleTagAllDirs(ctx, ctx->active->vol, dir_entry, TRUE, ctx->active);
    return TRUE;
  case ACTION_UNTAG_ALL:
    HandleTagAllDirs(ctx, ctx->active->vol, dir_entry, FALSE, ctx->active);
    return TRUE;
  case ACTION_INVERT:
    HandleInvertDirTags(ctx, dir_entry, ctx->active);
    if (need_dsp_help)
      *need_dsp_help = TRUE;
    return TRUE;
  case ACTION_TOGGLE_TAGGED_MODE:
    HandleDirTaggedOnlyToggle(ctx, dir_entry, ctx->active);
    if (need_dsp_help)
      *need_dsp_help = TRUE;
    return TRUE;
  case ACTION_CMD_TAGGED_S:
    HandleShowAll(ctx, TRUE, FALSE, dir_entry, need_dsp_help, ch, ctx->active);
    return TRUE;
  }
  return FALSE;
}
