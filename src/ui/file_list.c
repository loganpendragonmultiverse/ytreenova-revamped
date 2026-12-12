/***************************************************************************
 *
 * src/ui/file_list.c
 * File Entry List Management (Build, Read, Free, Query, Display)
 *
 ***************************************************************************/

#include "sort.h"
#include "ytnova_appstate_focus.h"
#include "ytnova_appstate_panel.h"
#include "ytnova_appstate_render.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_git_ignore.h"
#include "ytnova_panel_anchor.h"
#include "ytnova_ui.h"

#define MAX(a, b) (((a) > (b)) ? (a) : (b))

/* Display Metrics statics — owned by this module */
static unsigned max_visual_filename_len;
static unsigned max_visual_linkname_len;
static unsigned max_visual_userview_len;
static unsigned global_max_visual_filename_len;
static unsigned global_max_visual_linkname_len;

static void ReadFileList(ViewContext *ctx, YtreeNovaPanel *panel, BOOL tagged_only,
                         DirEntry *dir_entry, const char *filespec) {
  FileEntry *fe_ptr;
  unsigned int name_len;
  unsigned int visual_name_len;
  unsigned int visual_linkname_len;

  max_visual_filename_len = 0;
  max_visual_linkname_len = 0;

  for (fe_ptr = dir_entry->file; fe_ptr; fe_ptr = fe_ptr->next) {
    if ((!tagged_only || fe_ptr->tagged) &&
        (filespec ? FsMatchFilespec(fe_ptr, filespec) : fe_ptr->matching)) {
      /* Ensure hidden dot files are skipped unless option is disabled.
         This applies to both FS mode and Archive mode. */
      if (panel->hide_dot_files && fe_ptr->name[0] == '.')
        continue;

      /* Bounds check */
      if (panel->file_count >= panel->file_entry_list_capacity) {
        size_t new_capacity = panel->file_entry_list_capacity * 2;
        if (new_capacity == 0)
          new_capacity = 128;

        FileEntryList *new_list = (FileEntryList *)realloc(
            panel->file_entry_list, new_capacity * sizeof(FileEntryList));
        if (!new_list) {
          UI_Error(ctx, "", 0, "Realloc failed in ReadFileList*ABORT");
          exit(1);
        }
        memset(new_list + panel->file_entry_list_capacity, 0,
               (new_capacity - panel->file_entry_list_capacity) *
                   sizeof(FileEntryList));
        panel->file_entry_list = new_list;
        panel->file_entry_list_capacity = new_capacity;
      }

      panel->file_entry_list[panel->file_count++].file = fe_ptr;
      visual_name_len = StrVisualLength(fe_ptr->name);
      name_len = strlen(fe_ptr->name);
      if (S_ISLNK(fe_ptr->stat_struct.st_mode)) {
        visual_linkname_len = StrVisualLength(&fe_ptr->name[name_len + 1]);
        if (panel->show_symlink_targets)
          visual_name_len += visual_linkname_len + 4;
      }
      max_visual_filename_len =
          MAX((int)max_visual_filename_len, (int)visual_name_len);
    }
  }
}

static void ReadGlobalFileListInternal(ViewContext *ctx, YtreeNovaPanel *panel,
                                       BOOL tagged_only, DirEntry *dir_entry,
                                       const char *filespec) {
  DirEntry *de_ptr;

  for (de_ptr = dir_entry; de_ptr; de_ptr = de_ptr->next) {
    if (panel->hide_dot_files && de_ptr->name[0] == '.')
      continue;
    if (de_ptr->sub_tree)
      ReadGlobalFileListInternal(ctx, panel, tagged_only, de_ptr->sub_tree,
                                 filespec);
    ReadFileList(ctx, panel, tagged_only, de_ptr, filespec);
    global_max_visual_filename_len =
        MAX((int)global_max_visual_filename_len, (int)max_visual_filename_len);
    global_max_visual_linkname_len =
        MAX((int)global_max_visual_linkname_len, (int)max_visual_linkname_len);
  }
}

static void ReadGlobalFileList(ViewContext *ctx, YtreeNovaPanel *panel,
                               BOOL tagged_only, DirEntry *dir_entry,
                               const char *filespec) {
  global_max_visual_filename_len = 0;
  global_max_visual_linkname_len = 0;
  ReadGlobalFileListInternal(ctx, panel, tagged_only, dir_entry, filespec);
  max_visual_filename_len = global_max_visual_filename_len;
  max_visual_linkname_len = global_max_visual_linkname_len;
}

static void ReadAllVolumesGlobalFileList(ViewContext *ctx, YtreeNovaPanel *panel,
                                         BOOL tagged_only) {
  struct Volume *vol_iter;
  struct Volume *vol_tmp;

  global_max_visual_filename_len = 0;
  global_max_visual_linkname_len = 0;

  HASH_ITER(hh, ctx->volumes_head, vol_iter, vol_tmp) {
    if (vol_iter->vol_stats.tree == NULL)
      continue;
    const char *filespec = PanelFilespec(panel, vol_iter);
    if (panel == ctx->active)
      ApplyFilespecToTree(vol_iter->vol_stats.tree, filespec);
    ReadGlobalFileListInternal(ctx, panel, tagged_only, vol_iter->vol_stats.tree,
                               panel == ctx->active ? NULL : filespec);
  }

  max_visual_filename_len = global_max_visual_filename_len;
  max_visual_linkname_len = global_max_visual_linkname_len;
}


void FileList_RemoveFileEntry(ViewContext *ctx, int entry_no) {
  int i, n;
  FileEntry *fe_ptr;

  max_visual_filename_len = 0;
  max_visual_linkname_len = 0;
  n = ctx->active->file_count - 1;

  for (i = 0; i < n; i++) {
    if (i >= entry_no)
      ctx->active->file_entry_list[i] = ctx->active->file_entry_list[i + 1];
    fe_ptr = ctx->active->file_entry_list[i].file;
    int visual_name_len = StrVisualLength(fe_ptr->name);
    int name_len = strlen(fe_ptr->name);
    /* FIX: Cast StrVisualLength to int for MAX macro */
    max_visual_filename_len =
        MAX((int)max_visual_filename_len, (int)visual_name_len);
    if (S_ISLNK(fe_ptr->stat_struct.st_mode)) {
      if (ctx->active->show_symlink_targets)
        max_visual_filename_len =
            MAX((int)max_visual_filename_len,
                visual_name_len + 4 +
                    (int)StrVisualLength(&fe_ptr->name[name_len + 1]));
    }
  }

  SetFileRenderingMetrics(ctx->active, max_visual_filename_len,
                          max_visual_linkname_len, max_visual_userview_len);
  SetPanelFileMode(ctx, ctx->active, GetPanelFileMode(ctx->active));

  ctx->active->file_count--; /* no realloc */
}

void FileList_ChangeFileEntry(ViewContext *ctx) {
  int i, n;
  FileEntry *fe_ptr;
  int visual_name_len, name_len;

  max_visual_filename_len = 0;
  max_visual_linkname_len = 0;
  n = ctx->active->file_count - 1;

  for (i = 0; i < n; i++) {
    fe_ptr = ctx->active->file_entry_list[i].file;
    if (fe_ptr) {
      visual_name_len = StrVisualLength(fe_ptr->name);
      name_len = strlen(fe_ptr->name);
      /* FIX: Cast StrVisualLength to int for MAX macro */
      max_visual_filename_len =
          MAX((int)max_visual_filename_len, (int)visual_name_len);
      if (S_ISLNK(fe_ptr->stat_struct.st_mode)) {
        if (ctx->active->show_symlink_targets)
          max_visual_filename_len =
              MAX((int)max_visual_filename_len,
                  visual_name_len + 4 +
                      (int)StrVisualLength(&fe_ptr->name[name_len + 1]));
      }
    }
  }

  SetFileRenderingMetrics(ctx->active, max_visual_filename_len,
                          max_visual_linkname_len, max_visual_userview_len);
  SetPanelFileMode(ctx, ctx->active, GetPanelFileMode(ctx->active));
}

void FreeFileEntryList(YtreeNovaPanel *panel) {
  FileInfoGitInvalidate(panel);
  if (panel && panel->file_entry_list) {
    free(panel->file_entry_list);
    panel->file_entry_list = NULL;
    panel->file_entry_list_capacity = 0;
    panel->file_count = 0;
  }
}

void InvalidateVolumePanels(ViewContext *ctx, const struct Volume *vol) {
  GitIgnoreInvalidate(vol->vol_stats.log_path);
  if (ctx->left && ctx->left->vol == vol)
    FreeFileEntryList(ctx->left);
  if (ctx->right && ctx->right->vol == vol)
    FreeFileEntryList(ctx->right);
}

void DisplayFileWindow(ViewContext *ctx, YtreeNovaPanel *panel,
                       const DirEntry *dir_entry) {
  int render_start;
  int render_cursor;
  int highlight_idx;

  if (!panel || !panel->pan_file_window)
    return;

  BuildFileEntryList(ctx, panel);

  render_start = 0;
  render_cursor = 0;
  /* Tree summaries have no file-scroll authority. File panes project their
   * own viewport rather than the shared directory's compatibility mirror. */
  if (panel->saved_focus == FOCUS_FILE) {
    render_start = panel->start_file;
    render_cursor = panel->file_cursor_pos;
  }
  {
    int original_start = render_start;
    int original_cursor = render_cursor;

    AppStateClampRenderFileViewport(panel->file_count, &render_start,
                                    &render_cursor);
    if (original_start != render_start || original_cursor != render_cursor) {
      DEBUG_LOG("DisplayFileWindow:clamp start=%d->%d cursor=%d->%d count=%u",
                original_start, render_start, original_cursor, render_cursor,
                panel->file_count);
    }
  }

  highlight_idx = AppStateResolveRenderFileHighlight(panel->file_count,
                                                     render_start,
                                                     render_cursor);
  if (panel->saved_focus != FOCUS_FILE)
    highlight_idx = -1;

  DisplayFiles(ctx, panel, dir_entry, render_start, highlight_idx, 0,
               panel->pan_file_window);
}

void BuildFileEntryList(ViewContext *ctx, YtreeNovaPanel *panel) {
  DirEntry *dir_entry;
  if (!panel || !panel->vol || panel->vol->total_dirs == 0)
    return;

  /* Safety: If Volume's dir_entry_list was recently freed (e.g. by
     LogDisk/Rescan), rebuild it before attempting to access it. */
  if (panel->vol->dir_entry_list == NULL) {
    BuildDirEntryList(ctx, panel->vol, &panel->current_dir_entry);
  }

  dir_entry = NULL;
  if (panel != ctx->active && panel->saved_focus == FOCUS_FILE) {
    /* A sibling rebuild can reorder shared rows before this pane rebinds. */
    dir_entry = ResolvePanelAnchorTarget(panel, panel->vol,
                                         panel->file_selection_dir_path);
  }
  if (!dir_entry) {
    int idx = panel->disp_begin_pos + panel->cursor_pos;
    if (idx >= panel->vol->total_dirs)
      idx = panel->vol->total_dirs - 1;
    dir_entry = panel->vol->dir_entry_list[idx].dir_entry;
  }

  /* A file-focused peer can own Showall on the very same tree node.
   * Its projection must not expand this tree's small file window. */
  const YtreeNovaPanel *peer = panel == ctx->left ? ctx->right : ctx->left;
  BOOL peer_projection = ctx->is_split_screen && panel->saved_focus == FOCUS_TREE &&
                         peer && peer->saved_focus == FOCUS_FILE &&
                         peer->vol == panel->vol && peer->file_dir_entry == dir_entry;
  BOOL global = dir_entry->global_flag && !peer_projection;
  BOOL tagged = dir_entry->tagged_flag && !peer_projection;
  const char *filespec = PanelFilespec(panel, panel->vol);
  /* Existing command handlers consume matching flags for the active panel.
     Evaluate the inactive view without overwriting that shared projection. */
  if (panel == ctx->active) {
    if (!global)
      FsApplyFilespec(dir_entry, filespec);
    else if (!dir_entry->global_all_volumes)
      ApplyFilespecToTree(panel->vol->vol_stats.tree, filespec);
    filespec = NULL;
  }

  panel->file_count = 0;
  if (global) {
    if (dir_entry->global_all_volumes) {
      ReadAllVolumesGlobalFileList(ctx, panel, tagged);
    } else {
      ReadGlobalFileList(ctx, panel, tagged,
                         panel->vol->vol_stats.tree, filespec);
    }
  } else {
    ReadFileList(ctx, panel, tagged, dir_entry, filespec);
  }
  Panel_Sort(panel, panel->vol->vol_stats.kind_of_sort);

  /* Propagate metrics to the renderer */
  SetFileRenderingMetrics(panel, max_visual_filename_len,
                          max_visual_linkname_len, max_visual_userview_len);
  SetPanelFileMode(ctx, panel, GetPanelFileMode(panel));
}
