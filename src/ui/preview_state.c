#include "ytnova_preview.h"
#include "ytnova_appstate_modal.h"
#include "ytnova_appstate_focus.h"
#include "ytnova_appstate_panel.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include "interactions_panel_paths.h"
#include "ytnova_panel_anchor.h"
#include <errno.h>
#include <string.h>
#include <unistd.h>

#define PREVIEW_FRAME_GAP 3
#define PREVIEW_HEADER_RESERVE 10
#define PREVIEW_ARCHIVE_LIMIT (64U * 1024U * 1024U)

typedef struct {
  ViewContext *ctx;
  size_t bytes;
  BOOL exceeded;
} PreviewExtraction;

void Preview_InvalidatePanel(YtreeNovaPanel *panel) {
  PanelPreviewState state;
  if (!panel)
    return;
  state = panel->preview;
  if (state.cache[0])
    unlink(state.cache);
  state.cache[0] = state.archive[0] = state.member[0] = '\0';
  memset(&state.archive_stat, 0, sizeof(state.archive_stat));
  PreviewHelper_Clear(&state);
  (void)AppStateCommitPanelPreview(panel, &state);
}

void Preview_Cleanup(ViewContext *ctx) {
  if (!ctx)
    return;
  Preview_InvalidatePanel(ctx->left);
  Preview_InvalidatePanel(ctx->right);
}

static BOOL PreviewResolveTarget(ViewContext *ctx, YtreeNovaPanel *panel,
                                  const DirEntry *active_directory, char *path) {
  path[0] = '\0';
  if (!ctx || !panel || !panel->vol)
    return FALSE;
  if (panel == ctx->active && AppStateResolveActivePanelFocus(ctx) == FOCUS_FILE &&
      active_directory && panel->file_entry_list) {
    int index = active_directory->start_file + active_directory->cursor_pos;
    if (index >= 0 && (unsigned)index < panel->file_count)
      GetFileNamePath(panel->file_entry_list[index].file, path);
  } else if (UI_GetPanelSelectedFilePath(ctx, panel, path) != 0) {
    return FALSE;
  }
  return path[0] != '\0';
}

static BOOL PreviewCommitTarget(YtreeNovaPanel *panel, const char *path) {
  PanelPreviewState state;
  if (strcmp(path, panel->preview.target) == 0)
    return TRUE;
  Preview_InvalidatePanel(panel);
  state = panel->preview;
  snprintf(state.target, sizeof(state.target), "%s", path);
  state.line_offset = 0;
  state.rendered_offset = 0;
  state.column_offset = 0;
  state.mode = 0;
  return AppStateCommitPanelPreview(panel, &state);
}

BOOL Preview_UpdateTarget(ViewContext *ctx, YtreeNovaPanel *panel,
                           const DirEntry *active_directory) {
  char path[PATH_LENGTH + 1];
  return PreviewResolveTarget(ctx, panel, active_directory, path) &&
         PreviewCommitTarget(panel, path);
}

void Preview_RefreshPeerTarget(ViewContext *ctx, YtreeNovaPanel *peer) {
  char fallback[PATH_LENGTH + 1];
  char path[PATH_LENGTH + 1];

  if (!ctx || !peer)
    return;

  const char *selected = peer->preview.target;
  const char *name = Path_LeafName(selected);

  /* The restored row supplies a fallback. Keep the old target when its file
   * still exists in the rebuilt view, even if other entries shifted that row. */
  (void)PreviewResolveTarget(ctx, peer, NULL, fallback);
  if (strcmp(selected, fallback) == 0)
    return;
  for (unsigned int index = 0;
       peer->file_entry_list && index < peer->file_count; ++index) {
    FileEntry *file = peer->file_entry_list[index].file;
    if (!file || strcmp(file->name, name) != 0)
      continue;
    GetFileNamePath(file, path);
    if (strcmp(path, selected) != 0)
      continue;
    if (peer->saved_focus == FOCUS_FILE) {
      int start = MAXIMUM(0, (int)index - peer->file_cursor_pos);
      int cursor = (int)index - start;
      (void)AppStateCommitPanelFileViewport(peer, start, cursor);
      PanelPreviewState state = peer->preview;
      if (strcmp(state.target, state.return_target) == 0) {
        state.return_start_file = start;
        state.return_cursor = cursor;
        (void)AppStateCommitPanelPreview(peer, &state);
      }
    }
    return;
  }
  (void)PreviewCommitTarget(peer, fallback);
}

BOOL Preview_PreparePanels(ViewContext *ctx, const DirEntry *active_directory) {
  char active_path[PATH_LENGTH + 1];
  char other_path[PATH_LENGTH + 1];
  DirEntry *restored = (DirEntry *)active_directory;
  YtreeNovaPanel *other;
  if (!ctx || !active_directory)
    return FALSE;
  other = ctx->active == ctx->left ? ctx->right : ctx->left;
  /* Resolve both participants before publishing targets or dropping caches.
   * A peer with no file blocks composition without changing preview authority. */
  if (!PreviewResolveTarget(ctx, ctx->active, active_directory, active_path) ||
      (ctx->is_split_screen && !PreviewResolveTarget(ctx, other, NULL, other_path)))
    return FALSE;
  CapturePanelSelectionAnchor(ctx, ctx->active, active_directory);
  if (!PreviewCommitTarget(ctx->active, active_path))
    return FALSE;
  if (ctx->is_split_screen) {
    if (!PreviewCommitTarget(other, other_path))
      return FALSE;
    (void)RebindActiveFilePanelSelection(ctx->active, &restored);
  }
  return TRUE;
}

static int PreviewExtractionProgress(int status, const char *message,
                                      long long delta, unsigned int items,
                                      void *data) {
  PreviewExtraction *extraction = data;
  if (delta > 0 && (status == ARCHIVE_STATUS_TOTAL || status == ARCHIVE_STATUS_PROGRESS)) {
    size_t remaining = status == ARCHIVE_STATUS_TOTAL
                           ? PREVIEW_ARCHIVE_LIMIT
                           : PREVIEW_ARCHIVE_LIMIT - extraction->bytes;
    if ((unsigned long long)delta > remaining)
      extraction->exceeded = TRUE;
    else if (status == ARCHIVE_STATUS_PROGRESS)
      extraction->bytes += (size_t)delta;
  }
  if (extraction->exceeded)
    return ARCHIVE_CB_ABORT;
  return UI_ArchiveCallback(status, message, delta, items, extraction->ctx);
}

static BOOL PreviewArchiveFresh(const PanelPreviewState *state,
                                 const char *archive, const char *member,
                                 const struct stat *archive_stat) {
  return state->cache[0] && strcmp(state->archive, archive) == 0 &&
         strcmp(state->member, member) == 0 &&
         state->archive_stat.st_dev == archive_stat->st_dev &&
         state->archive_stat.st_ino == archive_stat->st_ino &&
         state->archive_stat.st_size == archive_stat->st_size &&
         state->archive_stat.st_mtim.tv_sec == archive_stat->st_mtim.tv_sec &&
         state->archive_stat.st_mtim.tv_nsec == archive_stat->st_mtim.tv_nsec &&
         state->archive_stat.st_ctim.tv_sec == archive_stat->st_ctim.tv_sec &&
         state->archive_stat.st_ctim.tv_nsec == archive_stat->st_ctim.tv_nsec &&
         access(state->cache, R_OK) == 0;
}

static const char *PreviewMaterializeArchive(ViewContext *ctx,
                                              YtreeNovaPanel *panel) {
  char root[PATH_LENGTH + 1];
  char member[PATH_LENGTH + 1];
  struct stat current;
  const char *archive = panel->vol->vol_stats.log_path;
  PanelPreviewState state;
  size_t root_length;
  int fd;
  int result;
  PreviewExtraction extraction = {ctx, 0, FALSE};
  GetPath(panel->vol->vol_stats.tree, root);
  root_length = strlen(root);
  if (strncmp(panel->preview.target, root, root_length) ||
      panel->preview.target[root_length] != FILE_SEPARATOR_CHAR ||
      Archive_ValidateInternalPath(panel->preview.target + root_length + 1,
                                   member, sizeof(member)) != 0)
    return N_("Preview blocked: unsafe archive path.");
  if (stat(archive, &current) != 0 || !S_ISREG(current.st_mode))
    return N_("Preview archive is unreadable.");
  if (PreviewArchiveFresh(&panel->preview, archive, member, &current))
    return NULL;
  Preview_InvalidatePanel(panel);
  state = panel->preview;
  if (!Path_CreateTempFile(state.cache, sizeof(state.cache), "ytnova_preview_", FALSE, &fd))
    return N_("Preview extraction failed.");
  Progress_Start(ctx, "ARCHIVE PREVIEW", member, "", 0, 0);
  result = ExtractArchiveEntry(archive, member, fd, PreviewExtractionProgress, &extraction);
  if (close(fd) != 0)
    result = -1;
  Progress_Finish(ctx);
  if (result != 0) {
    unlink(state.cache);
    return extraction.exceeded ? N_("Preview archive member exceeds 64 MiB.")
                               : N_("Preview extraction failed.");
  }
  snprintf(state.archive, sizeof(state.archive), "%s", archive);
  snprintf(state.member, sizeof(state.member), "%s", member);
  state.archive_stat = current;
  if (!AppStateCommitPanelPreview(panel, &state)) {
    unlink(state.cache);
    return N_("Preview extraction failed.");
  }
  return NULL;
}

void Preview_SetOffset(ViewContext *ctx, long offset) {
  PanelPreviewState state;
  if (!ctx || !ctx->active)
    return;
  state = ctx->active->preview;
  state.line_offset = MAXIMUM(0, offset);
  (void)AppStateCommitPanelPreview(ctx->active, &state);
}

void Preview_RenderPanel(ViewContext *ctx, YtreeNovaPanel *panel) {
  const char *path;
  const char *error = NULL;
  WINDOW *window;
  if (!ctx || !panel || !panel->vol || !(window = panel->pan_preview_window))
    return;
  if (!panel->preview.target[0]) {
    werase(window);
    mvwaddnstr(window, 0, 0, _("No file to preview."), getmaxx(window) - 1);
    wnoutrefresh(window);
    return;
  }
  path = panel->preview.target;
  if (panel->vol->vol_stats.log_mode == ARCHIVE_MODE) {
    error = PreviewMaterializeArchive(ctx, panel);
    path = panel->preview.cache;
  }
  if (error) {
    werase(window);
    mvwaddnstr(window, 0, 0, _(error), getmaxx(window) - 1);
    wnoutrefresh(window);
    return;
  }
  /* Archive targets reach the renderer only after bounded extraction into
   * this pane's private cache. The built-in reader uses the same fallback. */
  path = PreviewHelper_Path(ctx, panel, path);
  /* Clamping is derived projection state, like the extracted cache. Keep the
   * requested scroll unchanged during paint/resize; the next explicit scroll
   * action starts from the effective viewport rather than an End sentinel. */
  PanelPreviewState state = panel->preview;
  long effective_offset = state.line_offset;
  RenderFilePreview(ctx, window, (char *)path, &effective_offset,
                     state.column_offset);
  state.rendered_offset = effective_offset;
  (void)AppStateCommitPanelPreview(panel, &state);
}

void Preview_RenderFrames(ViewContext *ctx) {
  YtreeNovaPanel *panels[] = {ctx->left, ctx->right};
  WINDOW *window = ctx->ctx_border_window;
  if (!ctx->is_split_screen || !ctx->preview_mode || !window)
    return;
  for (size_t index = 0; index < 2; ++index) {
    YtreeNovaPanel *panel = panels[index];
    int row = panel->big_file_y - 1;
    int column = panel->big_file_x - 1;
    int width = panel->big_file_w + panel->preview_w + PREVIEW_FRAME_GAP;
    int height = panel->big_file_h + 2;
    wattrset(window, COLOR_PAIR(UI_ROLE_BOX_LINES));
    mvwhline(window, row, column, ACS_HLINE, width);
    mvwhline(window, row + height - 1, column, ACS_HLINE, width);
    mvwvline(window, row, column, ACS_VLINE, height);
    mvwvline(window, row, column + width - 1, ACS_VLINE, height);
    mvwaddch(window, row, column, ACS_ULCORNER);
    mvwaddch(window, row, column + width - 1, ACS_URCORNER);
    mvwaddch(window, row + height - 1, column, ACS_LLCORNER);
    mvwaddch(window, row + height - 1, column + width - 1, ACS_LRCORNER);
    mvwvline(window, row + 1, panel->preview_x - 1, ACS_VLINE, height - 2);
    wattrset(window, COLOR_PAIR(panel == ctx->active ? UI_ROLE_SELECTION : UI_ROLE_STATIC_TEXT));
    mvwprintw(window, row, column + 2, "%s %.*s", panel == ctx->active ? "<*>" : "   ",
                width - PREVIEW_HEADER_RESERVE, Path_LeafName(panel->preview.target));
  }
  wattrset(window, A_NORMAL);
}
