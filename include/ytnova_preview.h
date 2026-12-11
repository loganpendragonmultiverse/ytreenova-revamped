#ifndef YTNOVA_PREVIEW_H
#define YTNOVA_PREVIEW_H
#include "ytnova_defs.h"

typedef struct {
  DirEntry *directory;
  BOOL switched_panel;
  BOOL return_to_tree;
} PreviewTransitionResult;

BOOL Preview_InitializeFileWindow(ViewContext *ctx, DirEntry *directory);
BOOL Preview_InitializeSession(ViewContext *ctx, DirEntry *directory);
BOOL Preview_HandleAction(ViewContext *ctx, YtreeNovaAction action,
                            PreviewTransitionResult *result);
BOOL Preview_UpdateTarget(ViewContext *ctx, YtreeNovaPanel *panel,
                           const DirEntry *active_directory);
BOOL Preview_PreparePanels(ViewContext *ctx, const DirEntry *active_directory);
void Preview_RefreshPeerTarget(ViewContext *ctx, YtreeNovaPanel *peer);
void Preview_SetOffset(ViewContext *ctx, long offset);
void Preview_RenderPanel(ViewContext *ctx, YtreeNovaPanel *panel);
void Preview_RenderFrames(ViewContext *ctx);
void Preview_InvalidatePanel(YtreeNovaPanel *panel);
void Preview_Cleanup(ViewContext *ctx);
void PreviewHelper_Clear(PanelPreviewState *state);
const char *PreviewHelper_Path(const ViewContext *ctx, YtreeNovaPanel *panel,
                               const char *file);
#endif
