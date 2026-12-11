/***************************************************************************
 * FileInfo summary event owner. Paint only reads published derived entries.
 ***************************************************************************/
#include "ytnova_fileinfo_summary.h"
#include "watcher.h"
#include "ytnova_appstate_actions.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"

#include <ctype.h>
#include <poll.h>
#include <time.h>

#define SUMMARY_ROWS_MAX 256U
#define SUMMARY_DETAIL_BYTES 160U
#define SUMMARY_NORMAL_BYTES 128U
#define SUMMARY_OUTPUT_BYTES 4096U
#define SUMMARY_MILLISECONDS 1000
#define SUMMARY_NANOSECONDS 1000000

/* Keys retain no model pointers and cannot become stale dereferences on relog. */
typedef struct {
  char path[PATH_LENGTH + 1];
  struct stat stat;
  int volume_id;
  unsigned int volume_generation;
  RuntimeCaptureStatus outcome;
  BOOL ready;
  char detail[SUMMARY_DETAIL_BYTES];
} SummaryEntry;

struct FileInfoSummaryCache {
  int context_volume_id;
  unsigned int context_volume_generation;
  size_t count;
  SummaryEntry entries[SUMMARY_ROWS_MAX];
};

typedef struct {
  YtreeNovaPanel *panel;
  unsigned int generation;
  int volume_id;
  unsigned int volume_generation;
  struct FileInfoSummaryCache *cache;
  size_t next;
} SummaryRequest;

static const struct Volume *SourceVolume(const ViewContext *ctx,
                                         const FileEntry *file) {
  const DirEntry *root;
  const struct Volume *volume;
  if (!ctx || !file || !file->dir_entry)
    return NULL;
  root = file->dir_entry;
  while (root->up_tree)
    root = root->up_tree;
  for (volume = ctx->volumes_head; volume; volume = volume->hh.next)
    if (volume->vol_stats.tree == root)
      return volume;
  return NULL;
}

static BOOL SameStat(const struct stat *left, const struct stat *right) {
  return left->st_dev == right->st_dev && left->st_ino == right->st_ino &&
         left->st_mode == right->st_mode && left->st_size == right->st_size &&
         left->st_mtim.tv_sec == right->st_mtim.tv_sec &&
         left->st_mtim.tv_nsec == right->st_mtim.tv_nsec &&
         left->st_ctim.tv_sec == right->st_ctim.tv_sec &&
         left->st_ctim.tv_nsec == right->st_ctim.tv_nsec;
}

static BOOL EntryKey(const ViewContext *ctx, const FileEntry *file,
                      SummaryEntry *entry) {
  const struct Volume *volume = SourceVolume(ctx, file);
  if (!volume || (volume->vol_stats.log_mode != DISK_MODE &&
                  volume->vol_stats.log_mode != USER_MODE))
    return FALSE;
  GetFileNamePath((FileEntry *)file, entry->path);
  entry->path[PATH_LENGTH] = '\0';
  entry->stat = file->stat_struct;
  entry->volume_id = volume->id;
  entry->volume_generation = volume->volume_generation;
  return TRUE;
}

static const SummaryEntry *Lookup(const struct FileInfoSummaryCache *cache,
                                   const SummaryEntry *key) {
  if (cache)
    for (size_t index = 0; index < cache->count; ++index) {
      const SummaryEntry *entry = &cache->entries[index];
      if (entry->volume_id == key->volume_id &&
          entry->volume_generation == key->volume_generation &&
          SameStat(&entry->stat, &key->stat) &&
          strcmp(entry->path, key->path) == 0)
        return entry;
    }
  return NULL;
}

static BOOL Enabled(const ViewContext *ctx, const YtreeNovaPanel *panel) {
  return ctx && panel && panel->vol && !ctx->preview_mode &&
         (ctx->is_split_screen || panel == ctx->active) &&
         panel->fileinfo_overlay_mode == FILEINFO_OVERLAY_SUMMARY &&
         panel->pan_file_window && panel->file_entry_list;
}

static size_t VisibleRange(const YtreeNovaPanel *panel, size_t *start) {
  int height = getmaxy(panel->pan_file_window);
  size_t count;
  *start = panel->saved_focus == FOCUS_FILE && panel->start_file > 0
               ? (size_t)panel->start_file : 0;
  if (*start >= panel->file_count || height <= 0 || panel->max_column <= 0)
    return 0;
  count = (size_t)height;
  if (count > SUMMARY_ROWS_MAX / (size_t)panel->max_column)
    count = SUMMARY_ROWS_MAX;
  else
    count *= (size_t)panel->max_column;
  if (count > panel->file_count - *start)
    count = panel->file_count - *start;
  return count;
}

BOOL FileInfoSummaryPending(const ViewContext *ctx) {
  const YtreeNovaPanel *panels[2] = {ctx ? ctx->active : NULL, NULL};
  if (!ctx)
    return FALSE;
  panels[1] = ctx->active == ctx->left ? ctx->right : ctx->left;
  for (size_t pane = 0; pane < 2; ++pane) {
    const YtreeNovaPanel *panel = panels[pane];
    size_t start;
    size_t count;
    if (!Enabled(ctx, panel)) {
      if (panel && panel->summary_cache)
        return TRUE;
      continue;
    }
    if (panel->summary_cache &&
        (panel->summary_cache->context_volume_id != panel->vol->id ||
         panel->summary_cache->context_volume_generation != panel->vol->volume_generation))
      return TRUE;
    if (panel->summary_cache_unavailable)
      continue;
    count = VisibleRange(panel, &start);
    if (!count && panel->summary_cache)
      return TRUE;
    for (size_t index = 0; index < count; ++index) {
      SummaryEntry key = {0};
      if (EntryKey(ctx, panel->file_entry_list[start + index].file, &key) &&
          !Lookup(panel->summary_cache, &key))
        return TRUE;
    }
  }
  return FALSE;
}

BOOL FileInfoSummaryDescribe(const ViewContext *ctx,
                             const YtreeNovaPanel *panel, const FileEntry *file,
                             char *text, size_t capacity) {
  SummaryEntry key = {0};
  const SummaryEntry *entry;
  if (text && capacity)
    text[0] = '\0';
  if (!panel || !text || !capacity || !EntryKey(ctx, file, &key))
    return FALSE;
  entry = Lookup(panel->summary_cache, &key);
  if (!entry || !entry->ready || !entry->detail[0])
    return FALSE;
  (void)snprintf(text, capacity, "%s", entry->detail);
  return TRUE;
}

void FileInfoSummaryInvalidate(YtreeNovaPanel *panel) {
  if (!panel || !AppStateValidatedDispatchSurface("surface.fileinfo-summary-invalidation") ||
      !AppStateValidatedOwnerField("panel.fileinfo_summary_cache"))
    return;
  if (panel->summary_cache)
    DEBUG_LOG("FileInfoSummary: invalidate panel=%p mode=%d",
              (void *)panel, panel->fileinfo_overlay_mode);
  free(panel->summary_cache);
  panel->summary_cache = NULL;
  panel->summary_cache_unavailable = FALSE;
}

void FileInfoSummaryCleanup(ViewContext *ctx) {
  if (!ctx)
    return;
  FileInfoSummaryInvalidate(ctx->left);
  FileInfoSummaryInvalidate(ctx->right);
}

/* A failed admission must not keep a stale cohort requesting another idle
 * event. Retirement releases only derived data and preserves an existing latch. */
static void RetireInvalidCohort(YtreeNovaPanel *panel) {
  if (panel && panel->summary_cache &&
      (!panel->vol || panel->summary_cache->context_volume_id != panel->vol->id ||
       panel->summary_cache->context_volume_generation != panel->vol->volume_generation)) {
    BOOL unavailable = panel->summary_cache_unavailable;
    FileInfoSummaryInvalidate(panel);
    panel->summary_cache_unavailable = unavailable;
  }
}

static long long SummaryClock(void) {
  struct timespec now;
  int status;
  do {
    status = clock_gettime(CLOCK_MONOTONIC, &now);
  } while (status < 0 && errno == EINTR);
  if (status != 0)
    return -1;
  return (long long)now.tv_sec * SUMMARY_MILLISECONDS +
         now.tv_nsec / SUMMARY_NANOSECONDS;
}

/* The scheduler emitted this event with the curses queue empty. No input
 * reader runs during capture, so readiness cancels without consuming tokens. */
static int Interrupted(void *data) {
  const ViewContext *ctx = data;
  struct pollfd descriptors[2] = {{STDIN_FILENO, POLLIN, 0}, {-1, POLLIN, 0}};
  int status;
  if (ctx->resize_request || ytnova_shutdown_flag ||
      ctx->terminal_input_unread_key_pending || ctx->terminal_input_pending_length)
    return TRUE;
  if (ctx->refresh_mode & REFRESH_WATCHER)
    descriptors[1].fd = Watcher_GetFD((ViewContext *)ctx);
  status = poll(descriptors, 2, 0);
  if (status < 0)
    return errno != EINTR || ctx->resize_request || ytnova_shutdown_flag;
  return status > 0 && (descriptors[0].revents || descriptors[1].revents);
}

static void NormalizeDetail(const RuntimeCaptureResult *result,
                             SummaryEntry *entry) {
  char normal[SUMMARY_NORMAL_BYTES];
  size_t length = 0;
  size_t used = 0;
  BOOL space = TRUE;
  while (length < result->length && result->output[length] != '\n' &&
         result->output[length] != '\0')
    ++length;
  if (length >= SUMMARY_DETAIL_BYTES)
    return;
  for (size_t index = 0; index < length && used + 1 < sizeof(normal); ++index) {
    unsigned char ch = (unsigned char)result->output[index];
    if (isspace(ch)) {
      if (!space) normal[used++] = ' ';
      space = TRUE;
    } else if (isprint(ch)) {
      normal[used++] = (char)ch;
      space = FALSE;
    } else
      break;
  }
  if (used && normal[used - 1] == ' ')
    --used;
  normal[used] = '\0';
  if (used)
    (void)snprintf(entry->detail, sizeof(entry->detail), " [%s]", normal);
}

static size_t BuildRequest(const ViewContext *ctx, YtreeNovaPanel *panel,
                            SummaryRequest *request) {
  size_t start;
  size_t count;
  size_t pending = 0;
  if (!Enabled(ctx, panel))
    return 0;
  request->panel = panel;
  request->generation = panel->panel_generation;
  request->volume_id = panel->vol->id;
  request->volume_generation = panel->vol->volume_generation;
  request->cache = calloc(1, sizeof(*request->cache));
  if (!request->cache) {
    panel->summary_cache_unavailable = TRUE;
    return 0;
  }
  request->cache->context_volume_id = panel->vol->id;
  request->cache->context_volume_generation = panel->vol->volume_generation;
  count = VisibleRange(panel, &start);
  for (size_t index = 0; index < count; ++index) {
    SummaryEntry *entry = &request->cache->entries[request->cache->count];
    const SummaryEntry *old;
    if (!EntryKey(ctx, panel->file_entry_list[start + index].file, entry))
      continue;
    old = Lookup(panel->summary_cache, entry);
    if (old)
      *entry = *old;
    else {
      ++pending;
    }
    ++request->cache->count;
  }
  return pending;
}

static SummaryEntry *NextEntry(SummaryRequest *request) {
  if (request->cache)
    while (request->next < request->cache->count) {
      SummaryEntry *entry = &request->cache->entries[request->next++];
      if (!entry->ready)
        return entry;
    }
  return NULL;
}

static RuntimeCaptureStatus QueryEntry(SummaryEntry *entry, int milliseconds,
                                        ViewContext *ctx) {
  struct stat before, after;
  char *argv[] = {"file", "-b", "--", entry->path, NULL};
  RuntimeCaptureRequest request = {argv, NULL, SUMMARY_OUTPUT_BYTES,
                                  milliseconds, Interrupted, ctx};
  RuntimeCaptureResult result;
  if (lstat(entry->path, &before) != 0 || !SameStat(&entry->stat, &before))
    return RUNTIME_CAPTURE_ERROR;
  result = RuntimeCaptureRun(&request);
  if (result.status == RUNTIME_CAPTURE_OK) {
    if (lstat(entry->path, &after) == 0 && SameStat(&before, &after))
      NormalizeDetail(&result, entry);
    else
      result.status = RUNTIME_CAPTURE_ERROR;
  }
  free(result.output);
  return result.status;
}

static BOOL EntryStillCurrent(const ViewContext *ctx, const SummaryEntry *entry) {
  const struct Volume *volume;
  struct stat actual;
  for (volume = ctx->volumes_head; volume; volume = volume->hh.next)
    if (volume->id == entry->volume_id)
      return volume->volume_generation == entry->volume_generation &&
             (volume->vol_stats.log_mode == DISK_MODE ||
              volume->vol_stats.log_mode == USER_MODE) &&
             lstat(entry->path, &actual) == 0 && SameStat(&entry->stat, &actual);
  return FALSE;
}

FileInfoSummaryResult FileInfoSummaryPrepare(ViewContext *ctx) {
  FileInfoSummaryResult result = {FALSE, RUNTIME_CAPTURE_OK};
  SummaryRequest requests[2] = {{0}};
  YtreeNovaPanel *panels[2];
  size_t pending = 0;
  size_t pane = 0;
  long long started = SummaryClock();
  if (!ctx ||
      !AppStateValidatedEvent("event.fileinfo-summary-preparation") ||
      !AppStateValidatedDispatchSurface("surface.fileinfo-summary-preparation"))
    return result;
  if (Interrupted(ctx)) {
    result.outcome = RUNTIME_CAPTURE_CANCELLED;
    return result;
  }
  panels[0] = ctx->active;
  panels[1] = ctx->active == ctx->left ? ctx->right : ctx->left;
  for (size_t index = 0; index < 2; ++index) {
    YtreeNovaPanel *panel = panels[index];
    if (!Enabled(ctx, panel)) {
      FileInfoSummaryInvalidate(panel);
      continue;
    }
    RetireInvalidCohort(panel);
    if (panel->summary_cache_unavailable)
      continue;
    if (started < 0) {
      panel->summary_cache_unavailable = TRUE;
      continue;
    }
    pending += BuildRequest(ctx, panel, &requests[index]);
    if (!requests[index].cache)
      result.outcome = RUNTIME_CAPTURE_ERROR;
  }
  if (started < 0) {
    result.outcome = RUNTIME_CAPTURE_ERROR;
    return result;
  }
  while (pending) {
    SummaryEntry *entry = NextEntry(&requests[pane]);
    pane = 1 - pane;
    if (!entry)
      continue;
    long long now = SummaryClock();
    long long remaining = now < 0 ? 0 : RUNTIME_CAPTURE_METADATA_MS - (now - started);
    int share = remaining > 0 ? (int)(remaining / (long long)pending) : 0;
    if (Interrupted(ctx))
      entry->outcome = RUNTIME_CAPTURE_CANCELLED;
    else if (now < 0)
      entry->outcome = RUNTIME_CAPTURE_ERROR;
    else if (share <= 0)
      entry->outcome = RUNTIME_CAPTURE_TIMEOUT;
    else {
      DEBUG_LOG("FileInfoSummary: query volume=%d/%u path=%s share=%d",
                entry->volume_id, entry->volume_generation, entry->path, share);
      entry->outcome = QueryEntry(entry, share, ctx);
    }
    entry->ready = TRUE;
    if (entry->outcome != RUNTIME_CAPTURE_OK)
      result.outcome = entry->outcome;
    --pending;
  }
  for (size_t index = 0; index < 2; ++index) {
    SummaryRequest *request = &requests[index];
    YtreeNovaPanel *panel = request->panel;
    if (request->cache && Enabled(ctx, panel) &&
        panel->panel_generation == request->generation &&
        panel->vol->id == request->volume_id &&
        panel->vol->volume_generation == request->volume_generation) {
      for (size_t row = 0; row < request->cache->count; ++row) {
        SummaryEntry *entry = &request->cache->entries[row];
        if (entry->detail[0] && !EntryStillCurrent(ctx, entry)) {
          entry->detail[0] = '\0';
          entry->outcome = RUNTIME_CAPTURE_ERROR;
        }
        if (entry->detail[0] && !Lookup(panel->summary_cache, entry))
          result.published_changed = TRUE;
      }
      FileInfoSummaryInvalidate(panel);
      DEBUG_LOG("FileInfoSummary: publish panel=%p generation=%u rows=%zu",
                (void *)panel, panel->panel_generation, request->cache->count);
      if (request->cache->count) {
        panel->summary_cache = request->cache;
        request->cache = NULL;
      }
    }
    free(request->cache);
  }
  return result;
}
