/* Directory batches keep their selection separate from file tags. Paths in
 * a plan are relative to one logged tree and never interpreted by a shell. */
#define NO_YTNOVA_MACROS
#include "ytnova_directory_batch.h"
#include "ytnova_dialog.h"
#include "ytnova_appstate_render.h"
#include "interactions_panel_paths.h"
#include "ytnova_appstate_actions.h"
#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_i18n.h"
#include "ytnova_ui.h"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct {
  char *path;
  dev_t device;
  ino_t inode;
  BOOL copied;
} BatchRoot;

typedef struct {
  ViewContext *ctx;
  char base[PATH_LENGTH + 1];
  BatchRoot *roots;
  size_t count;
  size_t current;
  ArchivePayload payload;
  ArchiveExpandedEntry **tail;
  BOOL archive;
} Batch;

static BOOL ExcludedDirectory(const DirEntry *entry) {
  return entry && (entry->unlogged_flag ||
                   (entry->not_scanned && !entry->sub_tree && !entry->file));
}

BOOL DirectoryHasExcludedBranches(const DirEntry *root) {
  for (const DirEntry *p = root->sub_tree; p; p = p->next)
    if (ExcludedDirectory(p) || DirectoryHasExcludedBranches(p))
      return TRUE;
  return FALSE;
}

static const DirEntry *ChildDirectory(const DirEntry *parent, const char *name) {
  if (parent)
    for (const DirEntry *p = parent->sub_tree; p; p = p->next)
      if (strcmp(p->name, name) == 0)
        return p;
  return NULL;
}

static BOOL Under(const char *root, const char *path) {
  size_t length = strlen(root);
  return !strncmp(root, path, length) &&
         (!path[length] || path[length] == '/' || !strcmp(root, "/"));
}

static const char *Relative(const Batch *batch, const char *path) {
  path += strlen(batch->base);
  return *path == '/' ? path + 1 : path;
}

static BOOL AddDirectory(Batch *batch, const char *input) {
  char full[PATH_LENGTH + 1];
  char *absolute;
  struct stat info;
  BatchRoot *roots;

  if (*input != '/') {
    if (Path_Join(full, sizeof(full), batch->base, input))
      return FALSE;
    input = full;
  }
  absolute = realpath(input, NULL);
  if (!absolute)
    return FALSE;
  if (strlen(absolute) > PATH_LENGTH || !Under(batch->base, absolute) ||
      !strcmp(batch->base, absolute) || lstat(input, &info) ||
      !S_ISDIR(info.st_mode) || strpbrk(absolute, "\033\r\n\t")) {
    free(absolute);
    return FALSE;
  }
  for (size_t i = 0; i < batch->count; i++) {
    if (!strcmp(batch->roots[i].path, absolute)) {
      batch->current = i;
      free(absolute);
      return TRUE;
    }
  }
  if (batch->count >= SIZE_MAX / sizeof(*roots) - 1) {
    free(absolute);
    return FALSE;
  }
  roots = realloc(batch->roots, (batch->count + 1) * sizeof(*roots));
  if (!roots) {
    free(absolute);
    return FALSE;
  }
  batch->roots = roots;
  batch->current = batch->count++;
  roots[batch->current] = (BatchRoot){absolute, info.st_dev, info.st_ino, FALSE};
  return TRUE;
}

static void RemoveBatchRoot(Batch *batch) {
  size_t index = batch->current;
  if (!batch->count)
    return;
  free(batch->roots[index].path);
  --batch->count;
  memmove(batch->roots + index, batch->roots + index + 1,
          (batch->count - index) * sizeof(*batch->roots));
  if (index && index == batch->count)
    --batch->current;
}

enum {
  BATCH_PADDING = 7,
  BATCH_ROW_LIMIT = 12,
  BATCH_WIDTH = 94,
  BATCH_MIN_WIDTH = 20,
  BATCH_INSET = 4
};

static int ReadBatchKey(const Batch *batch) {
  ViewContext *ctx = batch->ctx;
  int rows = batch->count > BATCH_ROW_LIMIT ? BATCH_ROW_LIMIT : (int)batch->count;
  int width = COLS > BATCH_WIDTH ? BATCH_WIDTH : COLS - 2;
  int height;
  WINDOW *win;
  char label[PATH_LENGTH + 1];

  if (rows < 1)
    rows = 1;
  if (rows > LINES - BATCH_PADDING)
    rows = LINES - BATCH_PADDING;
  if (rows < 1 || width < BATCH_MIN_WIDTH)
    return ESC;
  height = rows + BATCH_PADDING;
  win = newwin(height, width, (LINES - height) / 2, (COLS - width) / 2);
  if (!win)
    return ESC;
  if (UI_Dialog_Push(win, UI_TIER_MODAL)) {
    delwin(win);
    return ESC;
  }
  keypad(win, TRUE);
  curs_set(0);
  WbkgdSet(ctx, win, COLOR_PAIR(UI_ROLE_PICKER));
  werase(win);
  box(win, 0, 0);
  (void)I18n_Format(label, sizeof(label), N_("Batch %zu/%zu"),
                 batch->count ? batch->current + 1 : 0, batch->count);
  UI_RenderClippedText(win, 1, 2, width - BATCH_INSET, label, A_BOLD);
  CutPathname(label, batch->base, width - BATCH_INSET);
  UI_RenderClippedText(win, 2, 2, width - BATCH_INSET, label, A_NORMAL);
  size_t start = batch->current / (size_t)rows * (size_t)rows;
  for (int row = 0; row < rows && start + row < batch->count; row++) {
    size_t index = start + row;
    CutPathname(label, Relative(batch, batch->roots[index].path), width - BATCH_INSET);
    UI_RenderClippedText(win, 3 + row, 2, width - BATCH_INSET, label,
                         index == batch->current ? A_REVERSE : A_NORMAL);
  }
  if (!batch->count)
    UI_RenderClippedText(win, 3, 2, width - BATCH_INSET, _("A adds a directory."), A_NORMAL);
  UI_RenderClippedText(win, height - 4, 2, width - BATCH_INSET,
                       _("Includes hidden files. Skips unlogged branches unless selected."), A_NORMAL);
  UI_RenderClippedText(win, height - 3, 2, width - BATCH_INSET,
                       _("A add   R remove   P/N browse"), A_BOLD);
  UI_RenderClippedText(win, height - 2, 2, width - BATCH_INSET,
                       _("C copy   Z archive   Esc cancel"), A_BOLD);
  wrefresh(win);
  int key = WGetch(ctx, win);
  UI_Dialog_Close(ctx, win);
  if (ctx->resize_request || key == KEY_RESIZE) {
    (void)AppStateClearResizeRequest(ctx);
    ReCreateWindows(ctx);
    DisplayMenu(ctx);
    RefreshView(ctx, GetPanelDirEntry(ctx->active));
    return KEY_RESIZE;
  }
  if (key == KEY_UP || key == KEY_DOWN)
    return key == KEY_UP ? 'P' : 'N';
  return key >= 'a' && key <= 'z' ? key - 'a' + 'A' : key;
}

static int PreviewDirectories(Batch *batch) {
  ViewContext *ctx = batch->ctx;
  char input[PATH_LENGTH + 1];
  for (;;) {
    int key = ReadBatchKey(batch);
    switch (key) {
    case 'A':
      input[0] = '\0';
      if (UI_ReadString(ctx, ctx->active, _("Add directory (F2 browse):"),
                        input, PATH_LENGTH, HST_PATH) == CR &&
          input[0] && !AddDirectory(batch, input))
        UI_Message(ctx, N_("Select a directory beneath the logged root."));
      break;
    case 'R':
      RemoveBatchRoot(batch);
      break;
    case 'N':
    case 'P':
      if (batch->count)
        batch->current = (batch->current + (key == 'N' ? 1 : batch->count - 1))
                         % batch->count;
      break;
    case 'C':
    case 'Z':
      if (batch->count)
        return key;
      UI_Message(ctx, N_("Add a directory first."));
      break;
    case ESC:
    case ERR:
      return ESC;
    default:
      break;
    }
  }
}

/* Traverse ancestors first. Finish any selected descendants in place,
 * before restoring potentially read-only permissions on their parents. */
static int CompareRoots(const void *first, const void *second) {
  const BatchRoot *left = first, *right = second;
  return strcmp(left->path, right->path);
}

static BatchRoot *SelectedRoot(const Batch *batch, const char *path) {
  BatchRoot key = {.path = (char *)path};
  return bsearch(&key, batch->roots, batch->count, sizeof(key), CompareRoots);
}

static void AppendArchiveItem(Batch *batch, const char *source,
                              const struct stat *info) {
  ArchiveExpandedEntry *item = xcalloc(1, sizeof(*item));
  item->source_path = xstrdup(source);
  item->archive_path = xstrdup(Relative(batch, source));
  item->verify_identity = TRUE;
  item->device = info->st_dev;
  item->inode = info->st_ino;
  *batch->tail = item;
  batch->tail = &item->next;
}

static BOOL SameEntry(const struct stat *first, const struct stat *second) {
  return first->st_dev == second->st_dev && first->st_ino == second->st_ino;
}

static int CopyRegular(ViewContext *ctx, int src, int dst, const char *name,
                       const struct stat *info) {
  struct stat opened, created, current;
  char buffer[32768];
  int result = -1;
  int in = openat(src, name, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
  int out = -1;
  if (in < 0)
    return -1;
  if (fstat(in, &opened) || !SameEntry(info, &opened) || !S_ISREG(opened.st_mode))
    goto done;
  out = openat(dst, name, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, S_IRUSR | S_IWUSR);
  if (out < 0 || fstat(out, &created))
    goto done;
  for (;;) {
    ssize_t n = read(in, buffer, sizeof(buffer));
    if (n < 0 && errno == EINTR)
      continue;
    if (n < 0)
      goto failed;
    if (!n)
      break;
    for (ssize_t i = 0; i < n;) {
      ssize_t written = write(out, buffer + i, (size_t)(n - i));
      if (written < 0 && errno == EINTR)
        continue;
      if (written <= 0)
        goto failed;
      i += written;
    }
    if (!Progress_Advance(ctx, n, 0))
      goto failed;
  }
  if (fstat(in, &current) || current.st_size != opened.st_size ||
      current.st_mtim.tv_sec != opened.st_mtim.tv_sec ||
      current.st_mtim.tv_nsec != opened.st_mtim.tv_nsec ||
      fchmod(out, opened.st_mode & (S_IRWXU | S_IRWXG | S_IRWXO)))
    goto failed;
  struct timespec times[2] = {opened.st_atim, opened.st_mtim};
  if (futimens(out, times))
    goto failed;
  result = close(out);
  out = -1;
  if (!result)
    goto done;
failed:
  if (!fstatat(dst, name, &current, AT_SYMLINK_NOFOLLOW) &&
      SameEntry(&created, &current))
    (void)unlinkat(dst, name, 0);
done:
  if (out >= 0)
    close(out);
  close(in);
  return result;
}

static int CopyLeaf(ViewContext *ctx, int src, int dst, const char *name,
                    const struct stat *info) {
  if (S_ISREG(info->st_mode))
    return CopyRegular(ctx, src, dst, name, info);
  if (S_ISLNK(info->st_mode)) {
    char link[PATH_LENGTH + 1];
    ssize_t n = readlinkat(src, name, link, sizeof(link));
    if (n < 0 || (size_t)n >= sizeof(link))
      return -1;
    link[n] = '\0';
    return symlinkat(link, dst, name);
  }
  return -1;
}

static int WalkDirectory(Batch *batch, const DirEntry *node, int src, int dst,
                         char *source, size_t length) {
  DIR *dir = fdopendir(src);
  int result = -1;
  if (!dir) {
    close(src);
    return -1;
  }
  for (;;) {
    struct stat info;
    errno = 0;
    struct dirent *entry = readdir(dir);
    if (!entry) {
      result = errno ? -1 : 0;
      break;
    }
    const char *name = entry->d_name;
    if (!strcmp(name, ".") || !strcmp(name, ".."))
      continue;
    int n = snprintf(source + length, PATH_LENGTH + 1 - length, "/%s", name);
    if (n < 0 || (size_t)n > PATH_LENGTH - length ||
        fstatat(src, name, &info, AT_SYMLINK_NOFOLLOW) ||
        !Progress_Advance(batch->ctx, 0, 1))
      break;
    BatchRoot *nested = SelectedRoot(batch, source);
    if (nested && (!S_ISDIR(info.st_mode) || nested->device != info.st_dev ||
                   nested->inode != info.st_ino))
      break;
    if (!S_ISDIR(info.st_mode)) {
      if (!S_ISLNK(info.st_mode) && !S_ISREG(info.st_mode))
        break;
      if (batch->archive)
        AppendArchiveItem(batch, source, &info);
      else if (CopyLeaf(batch->ctx, src, dst, name, &info))
        break;
      continue;
    }

    const DirEntry *child = ChildDirectory(node, name);
    if (!nested && ExcludedDirectory(child))
      continue;
    int from = openat(src, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    int to = -1;
    struct stat opened;
    if (from < 0)
      break;
    if (fstat(from, &opened) || !SameEntry(&info, &opened)) {
      close(from);
      break;
    }
    if (batch->archive)
      AppendArchiveItem(batch, source, &info);
    else if (mkdirat(dst, name, S_IRWXU) ||
             (to = openat(dst, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW)) < 0) {
      close(from);
      break;
    }
    int rc = WalkDirectory(batch, child, from, to, source, length + (size_t)n);
    if (to >= 0) {
      if (!rc && fchmod(to, info.st_mode & (S_IRWXU | S_IRWXG | S_IRWXO)))
        rc = -1;
      close(to);
    }
    if (rc)
      break;
    if (nested)
      nested->copied = TRUE;
  }
  source[length] = '\0';
  if (closedir(dir))
    result = -1;
  return result;
}

/* Never follow a symlink introduced into an output prefix. Only ancestor
 * directories may pre-exist. The requested output directory must be new. */
static int OpenOutput(int base, const char *relative) {
  char parts[PATH_LENGTH + 1];
  int fd = dup(base);
  if (fd < 0)
    return -1;
  (void)snprintf(parts, sizeof(parts), "%s", relative);
  char *part = parts;
  for (;;) {
    char *slash = strchr(part, '/');
    if (slash)
      *slash = '\0';
    if (!*part || !strcmp(part, ".") || !strcmp(part, "..") ||
        (mkdirat(fd, part, S_IRWXU) && (!slash || errno != EEXIST))) {
      close(fd);
      return -1;
    }
    int next = openat(fd, part, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    close(fd);
    if (!slash || next < 0)
      return next;
    fd = next;
    part = slash + 1;
  }
}

static int ProcessRoot(Batch *batch, const BatchRoot *root, const DirEntry *node,
                       int destination, const char *output) {
  char source[PATH_LENGTH + 1];
  struct stat info;
  int src = open(root->path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
  int dst = -1;
  if (src < 0)
    return -1;
  if (fstat(src, &info) || info.st_dev != root->device || info.st_ino != root->inode) {
    close(src);
    return -1;
  }
  (void)snprintf(source, sizeof(source), "%s", root->path);
  if (batch->archive) {
    PathList *original = xcalloc(1, sizeof(*original));
    original->path = xstrdup(root->path);
    original->next = batch->payload.original_source_list;
    batch->payload.original_source_list = original;
    AppendArchiveItem(batch, source, &info);
  } else if ((dst = OpenOutput(destination, output)) < 0) {
    close(src);
    return -1;
  }
  int rc = WalkDirectory(batch, node, src, dst, source, strlen(source));
  if (dst >= 0) {
    if (!rc && fchmod(dst, info.st_mode & (S_IRWXU | S_IRWXG | S_IRWXO)))
      rc = -1;
    close(dst);
  }
  return rc;
}

static int OpenDestination(const Batch *batch, const char *path) {
  char *resolved = realpath(path, NULL);
  if (!resolved)
    return -1;
  for (size_t i = 0; i < batch->count; i++) {
    if (Under(batch->roots[i].path, resolved)) {
      free(resolved);
      return -1;
    }
  }
  int fd = open(resolved, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
  free(resolved);
  return fd;
}

int UI_CopyLoggedDirectory(ViewContext *ctx, const DirEntry *root,
                           const char *source,
                           const char *destination, const char *name) {
  struct stat info;
  char *absolute = realpath(source, NULL);
  if (!absolute)
    return -1;
  if (strlen(absolute) > PATH_LENGTH || lstat(source, &info) ||
      !S_ISDIR(info.st_mode) || !name || strchr(name, '/')) {
    free(absolute);
    return -1;
  }
  BatchRoot item = {absolute, info.st_dev, info.st_ino, FALSE};
  Batch batch = {.ctx = ctx, .count = 1, .roots = &item};
  int fd = OpenDestination(&batch, destination);
  int result = -1;
  if (fd >= 0) {
    Progress_Start(ctx, "COPY", source, destination, 0, 0);
    result = ProcessRoot(&batch, &item, root, fd, name);
    Progress_Finish(ctx);
    close(fd);
  }
  free(absolute);
  return result;
}

static int BatchDestination(Batch *batch) {
  ViewContext *ctx = batch->ctx;
  char destination[PATH_LENGTH + 1] = "";
  char path[PATH_LENGTH + 1];
  YtreeNovaPanel *peer = UI_GetInactivePanel(ctx);
  if (peer && peer->vol && peer->vol->vol_stats.log_mode != ARCHIVE_MODE)
    (void)UI_GetPanelSelectedDirPath(ctx, peer, destination);
  if (GetDestinationDirectoryParameter(ctx, destination))
    return -1;
  if (destination[0] != '/') {
    if (Path_Join(path, sizeof(path), batch->base, destination))
      return -1;
  } else {
    memcpy(path, destination, strlen(destination) + 1);
  }
  int fd = OpenDestination(batch, path);
  if (fd < 0)
    UI_Message(ctx, N_("Choose an existing folder outside the selected trees."));
  return fd;
}

static DirEntry *ExecuteBatch(Batch *batch, DirEntry *selected) {
  ViewContext *ctx = batch->ctx;
  size_t complete = 0, failed = 0;
  int fd = -1;
  if (!batch->archive && (fd = BatchDestination(batch)) < 0)
    return selected;
  qsort(batch->roots, batch->count, sizeof(*batch->roots), CompareRoots);
  batch->tail = &batch->payload.expanded_file_list;
  Progress_Start(ctx, batch->archive ? "ARCHIVE CREATE" : "COPY",
                 batch->roots[0].path, NULL, 0, 0);
  for (size_t i = 0; i < batch->count; i++) {
    const BatchRoot *root = batch->roots + i;
    if (root->copied) {
      complete++;
      continue;
    }
    const DirEntry *node = DirOps_FindDirEntryByPath(ctx, root->path);
    if (ProcessRoot(batch, root, node, fd, Relative(batch, root->path))) {
      if (ctx->progress.cancel_requested)
        break;
      failed++;
      if (batch->archive)
        break;
    } else {
      complete++;
    }
  }
  BOOL cancelled = ctx->progress.cancel_requested;
  Progress_Finish(ctx);
  if (fd >= 0)
    close(fd);
  if (batch->archive) {
    if (cancelled)
      return selected;
    if (failed) {
      UI_Message(ctx, N_("Could not read the selection. No archive was created."));
      return selected;
    }
    if (UI_CreateArchiveFromPayload(ctx, &batch->payload))
      return selected;
  }
  selected = RefreshTreeSafe(ctx, ctx->active, selected);
  RefreshView(ctx, selected);
  if (!batch->archive)
    UI_ShowStatusLineNotice(ctx, cancelled
        ? N_("Batch stopped. %zu complete, %zu failed. Check partial folders.")
        : N_("Batch copy: %zu complete, %zu failed."), complete, failed);
  return selected;
}

DirEntry *UI_DirectoryBatch(ViewContext *ctx, DirEntry *selected) {
  Batch batch = {.ctx = ctx};
  char path[PATH_LENGTH + 1];
  if (!selected || !ctx->active || !ctx->active->vol ||
      !AppStateValidatedDispatchSurface("surface.filesystem-mutation-result") ||
      !AppStateValidatedEvent("event.filesystem-mutation-result"))
    return selected;
  GetPath(ctx->active->vol->vol_stats.tree, path);
  char *absolute = realpath(path, NULL);
  if (!absolute || strlen(absolute) > PATH_LENGTH) {
    free(absolute);
    return selected;
  }
  memcpy(batch.base, absolute, strlen(absolute) + 1);
  free(absolute);
  if (selected->up_tree) {
    GetPath(selected, path);
    if (!AddDirectory(&batch, path))
      return selected;
  }
  int key = PreviewDirectories(&batch);
  if (key == 'C' || key == 'Z') {
    batch.archive = key == 'Z';
    selected = ExecuteBatch(&batch, selected);
  }
  UI_FreeArchivePayload(&batch.payload);
  while (batch.count)
    RemoveBatchRoot(&batch);
  free(batch.roots);
  return selected;
}
