"""A redraw clamps presentation without invalidating authoritative pane snapshots."""
import subprocess


def test_preview_projection_clamp_keeps_generation_and_scroll_request(tmp_path):
    source = tmp_path / "projection.c"
    source.write_text(r'''
#include "ytnova_preview.h"
#include "ytnova_appstate_modal.h"
#include <assert.h>
#include <string.h>
#include "ytnova_fs.h"
static int generation_commits;
static int anchor_commits;
ViewFocus AppStateResolveActivePanelFocus(const ViewContext *ctx) { return ctx->active->saved_focus; }
char *GetFileNamePath(FileEntry *entry, char *path) { strcpy(path, "/new/target"); return path; }
int UI_GetPanelSelectedFilePath(ViewContext *ctx, YtreeNovaPanel *panel, char *path) { return -1; }
void CapturePanelSelectionAnchor(ViewContext *ctx, YtreeNovaPanel *panel, const DirEntry *directory) { anchor_commits++; }
BOOL RebindActiveFilePanelSelection(YtreeNovaPanel *panel, DirEntry **directory) { return TRUE; }
const char *I18n_Gettext(const char *msg) { return msg; }
char *GetPath(DirEntry *entry, char *path) { path[0] = 0; return path; }
int Archive_ValidateInternalPath(const char *path, char *out, size_t size) { return -1; }
BOOL Path_CreateTempFile(char *path, size_t size, const char *prefix, BOOL unlink_it, int *fd) { return FALSE; }
void Progress_Start(ViewContext *ctx, const char *operation, const char *source, const char *dest, long long bytes, unsigned int items) {}
void Progress_Finish(ViewContext *ctx) {}
int ExtractArchiveEntry(const char *path, const char *entry, int fd, ArchiveProgressCallback cb, void *data) { return -1; }
int UI_ArchiveCallback(int status, const char *msg, long long bytes, unsigned int items, void *data) { return 0; }
int AppStateValidatedGenerationDomain(const char *id) { return id != NULL; }
int AppStateValidatedOwnerField(const char *id) { return id != NULL; }
BOOL AppStateCommitPanelGeneration(YtreeNovaPanel *panel) {
  (void)panel; generation_commits++; return TRUE;
}
void PreviewHelper_Clear(PanelPreviewState *state) { (void)state; }
const char *PreviewHelper_Path(const ViewContext *ctx, YtreeNovaPanel *panel,
                               const char *file) { (void)ctx; (void)panel; return file; }
void RenderFilePreview(ViewContext *ctx, WINDOW *window, char *path,
                       long *offset, int column) {
  (void)ctx; (void)window; (void)path; (void)column; *offset = 42;
}
int main(void) {
  ViewContext ctx = {0};
  YtreeNovaPanel panel = {0};
  struct Volume volume = {0};
  ctx.left = ctx.active = &panel;
  panel.vol = &volume;
  volume.vol_stats.log_mode = DISK_MODE;
  panel.pan_preview_window = (WINDOW *)1;
  strcpy(panel.preview.target, "/a/file");
  panel.preview.line_offset = 2000000000L;
  Preview_RenderPanel(&ctx, &panel);
  assert(panel.preview.line_offset == 2000000000L);
  assert(panel.preview.rendered_offset == 42);
  assert(generation_commits == 0);
  Preview_SetOffset(&ctx, panel.preview.rendered_offset - 1);
  assert(panel.preview.line_offset == 41);
  assert(generation_commits == 1);
  /* An empty peer must fail before changing the source preview authority or
   * dropping an existing extracted cache. */
  YtreeNovaPanel peer = {0};
  DirEntry directory = {0};
  FileEntry entry = {0};
  FileEntryList list = {0};
  list.file = &entry;
  panel.saved_focus = FOCUS_FILE;
  panel.file_entry_list = &list;
  panel.file_count = 1;
  strcpy(panel.preview.cache, "DO_NOT_INVALIDATE");
  ctx.right = &peer;
  ctx.is_split_screen = TRUE;
  peer.vol = &volume;
  assert(!Preview_PreparePanels(&ctx, &directory));
  assert(strcmp(panel.preview.target, "/a/file") == 0);
  assert(strcmp(panel.preview.cache, "DO_NOT_INVALIDATE") == 0);
  assert(panel.preview.line_offset == 41);
  assert(generation_commits == 1 && anchor_commits == 0);
  return 0;
}
''')
    binary = tmp_path / "projection"
    build = subprocess.run([
        "cc", "-D_GNU_SOURCE", "-Iinclude", "-ffunction-sections", "-fdata-sections",
        str(source), "src/ui/preview_state.c", "src/ui/appstate_modal.c",
        "-Wl,--gc-sections", "-lncursesw", "-o", str(binary),
    ], capture_output=True, text=True)
    assert build.returncode == 0, build.stderr
    subprocess.run([str(binary)], check=True)
