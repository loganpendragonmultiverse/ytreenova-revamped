/***************************************************************************
 *
 * ytnova_appstate_layout.h
 * Layout transition commits for AppState boundaries.
 *
 ***************************************************************************/

#ifndef YTNOVA_APPSTATE_LAYOUT_H
#define YTNOVA_APPSTATE_LAYOUT_H

#include "ytnova_defs.h"

typedef struct {
  int dir_x;
  int dir_y;
  int dir_w;
  int dir_h;
  int small_file_x;
  int small_file_y;
  int small_file_w;
  int small_file_h;
  int big_file_x;
  int big_file_y;
  int big_file_w;
  int big_file_h;
  int stats_x;
  int stats_width;
} YtreeNovaPanelWindowGeometry;

BOOL AppStateCommitPanelPreviewGeometry(YtreeNovaPanel *panel, int column, int row,
                                          int width, int height);
BOOL AppStateCommitSplitScreenLayout(ViewContext *ctx, BOOL is_split_screen);
BOOL AppStateCommitSwapPanelPositions(ViewContext *ctx);
BOOL AppStateCommitTerminalGeometryCache(ViewContext *ctx, int terminal_lines,
                                         int terminal_cols);
BOOL AppStateCommitLayoutGeometry(ViewContext *ctx,
                                  const YtreeNovaLayout *layout);
BOOL AppStateCommitPanelWindowGeometry(
    YtreeNovaPanel *panel, const YtreeNovaPanelWindowGeometry *geometry);
enum { PREVIEW_LIST_DEFAULT_PERCENT = 20, PREVIEW_LIST_MIN_PERCENT = 10,
       PREVIEW_LIST_MAX_PERCENT = 75, PREVIEW_LIST_PERCENT_STEP = 5,
       PREVIEW_LIST_PERCENT_SCALE = 100 };
BOOL AppStateCommitPreviewListPercent(ViewContext *ctx, int percent);
BOOL AppStateCommitFixedColumnWidth(ViewContext *ctx, int fixed_col_width);
BOOL AppStateCommitSmallWindowBypass(ViewContext *ctx, BOOL bypass_small_window);
BOOL AppStateCommitFullLineHighlight(ViewContext *ctx, BOOL highlight_full_line);

#endif /* YTNOVA_APPSTATE_LAYOUT_H */
