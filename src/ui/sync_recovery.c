/* One exact regular file per approval. This path never invokes rsync or unlink. */
#include "ytnova_directory_sync.h"
#include "ytnova_ui.h"

#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <string.h>
#include <unistd.h>

#if defined(__linux__) && defined(RENAME_NOREPLACE)
#define RECOVERY_DIR_FLAGS (O_DIRECTORY | O_NOFOLLOW | O_RDONLY | O_CLOEXEC)

typedef struct {
  int from;
  int to;
  int file;
  const char *leaf;
  struct stat identity;
} RecoveryMove;

static BOOL SameNode(const struct stat *prior, const struct stat *current) {
  return prior->st_dev == current->st_dev && prior->st_ino == current->st_ino;
}

static BOOL SameVersion(const struct stat *prior, const struct stat *current) {
  return SameNode(prior, current) && prior->st_size == current->st_size &&
         prior->st_mtim.tv_sec == current->st_mtim.tv_sec &&
         prior->st_mtim.tv_nsec == current->st_mtim.tv_nsec &&
         prior->st_ctim.tv_sec == current->st_ctim.tv_sec &&
         prior->st_ctim.tv_nsec == current->st_ctim.tv_nsec;
}

static BOOL ValidRelativeName(const char *name) {
  const char *part = name;
  for (;;) {
    size_t n = strcspn(part, "/");
    if (!n || part[0] == '.' || part[0] == ' ' || part[n - 1] == ' ')
      return FALSE;
    for (size_t i = 0; i < n; ++i)
      if (iscntrl((unsigned char)part[i]))
        return FALSE;
    if (!part[n])
      return TRUE;
    part += n + 1;
  }
}

/* Every recovery directory is private. Never follow a substituted symlink. */
static int OpenPrivate(int parent, const char *name, BOOL create) {
  struct stat st;
  if (create && mkdirat(parent, name, S_IRWXU) != 0 && errno != EEXIST)
    return -1;
  int fd = openat(parent, name, RECOVERY_DIR_FLAGS);
  if (fd >= 0 && (fstat(fd, &st) || st.st_uid != geteuid() ||
                  (st.st_mode & (S_IRWXG | S_IRWXO)) != 0 || (create && fsync(parent)))) {
    close(fd);
    return -1;
  }
  return fd;
}

static int OpenRecoveryRoot(int dest, const struct stat *target, BOOL create) {
  char folder[128];
  int parent = openat(dest, "..", RECOVERY_DIR_FLAGS);
  if (parent < 0)
    return -1;
  snprintf(folder, sizeof(folder), ".ytnova-recovery-%jx-%jx",
           (uintmax_t)target->st_dev, (uintmax_t)target->st_ino);
  int root = OpenPrivate(parent, folder, create);
  close(parent);
  return root;
}

static int WalkParent(int root, const char *name, BOOL private_dir, BOOL create) {
  char path[PATH_LENGTH + 1];
  char *part = path;
  char *slash;
  int fd = dup(root);
  snprintf(path, sizeof(path), "%s", name);
  while (fd >= 0 && (slash = strchr(part, '/')) != NULL) {
    *slash = '\0';
    int next = private_dir ? OpenPrivate(fd, part, create)
                           : openat(fd, part, RECOVERY_DIR_FLAGS);
    int error = errno;
    close(fd);
    fd = next;
    part = slash + 1;
    errno = error;
  }
  return fd;
}

static BOOL Missing(int parent, const char *leaf) {
  struct stat st;
  return fstatat(parent, leaf, &st, AT_SYMLINK_NOFOLLOW) < 0 && errno == ENOENT;
}

static BOOL SourceAbsent(const char *source, const char *name, const char *leaf) {
  int root = open(source, RECOVERY_DIR_FLAGS);
  if (root < 0)
    return FALSE;
  int parent = WalkParent(root, name, FALSE, FALSE);
  BOOL absent = parent < 0 ? errno == ENOENT : Missing(parent, leaf);
  if (parent >= 0)
    close(parent);
  close(root);
  return absent;
}

static void CloseMove(RecoveryMove *move) {
  if (move->file >= 0)
    close(move->file);
  if (move->from >= 0)
    close(move->from);
  if (move->to >= 0)
    close(move->to);
}

static BOOL PrepareMove(RecoveryMove *move, const char *name, int dest,
                        int recovery, BOOL restore) {
  int local = WalkParent(dest, name, FALSE, FALSE);
  int saved = WalkParent(recovery, name, TRUE, !restore);
  move->from = restore ? saved : local;
  move->to = restore ? local : saved;
  move->leaf = strrchr(name, '/');
  move->leaf = move->leaf ? move->leaf + 1 : name;
  if (move->from < 0 || move->to < 0 || !Missing(move->to, move->leaf))
    return FALSE;
  struct stat before;
  if (fstatat(move->from, move->leaf, &before, AT_SYMLINK_NOFOLLOW) ||
      !S_ISREG(before.st_mode) || before.st_nlink != 1)
    return FALSE;
  move->file = openat(move->from, move->leaf,
                      O_NOFOLLOW | O_RDONLY | O_CLOEXEC | O_NONBLOCK);
  return move->file >= 0 && !fstat(move->file, &move->identity) &&
         SameVersion(&before, &move->identity);
}

static BOOL StillBound(int root, const char *name, int original, BOOL private_dir) {
  int current = WalkParent(root, name, private_dir, FALSE);
  struct stat a, b;
  if (current < 0)
    return FALSE;
  BOOL ok = !fstat(original, &a) && !fstat(current, &b) && SameNode(&a, &b);
  close(current);
  return ok;
}

static BOOL CommitMove(RecoveryMove *move, const char *name, int dest,
                       int recovery, BOOL restore) {
  struct stat checked;
  if (!StillBound(dest, name, restore ? move->to : move->from, FALSE) ||
      !StillBound(recovery, name, restore ? move->from : move->to, TRUE) ||
      fsync(move->file) ||
      fstatat(move->from, move->leaf, &checked, AT_SYMLINK_NOFOLLOW) ||
      !SameVersion(&move->identity, &checked))
    return FALSE;
  if (renameat2(move->from, move->leaf, move->to, move->leaf, RENAME_NOREPLACE))
    return FALSE;
  /* A replacement in the last syscall window must never be discarded or
   * overwrite a late arrival. Roll back exclusively or leave both intact. */
  if (fstatat(move->to, move->leaf, &checked, AT_SYMLINK_NOFOLLOW) ||
      !SameNode(&move->identity, &checked) ||
      checked.st_size != move->identity.st_size ||
      checked.st_mtim.tv_sec != move->identity.st_mtim.tv_sec ||
      checked.st_mtim.tv_nsec != move->identity.st_mtim.tv_nsec) {
    (void)renameat2(move->to, move->leaf, move->from, move->leaf, RENAME_NOREPLACE);
    return FALSE;
  }
  return fsync(move->to) == 0 && fsync(move->from) == 0;
}

static BOOL ConfirmMove(ViewContext *ctx, const char *name, BOOL restore) {
  enum { PROMPT_PADDING = 4 };
  char prompt[PATH_LENGTH + 128];
  char approval[PATH_LENGTH + 1] = "";
  const UIPromptOptions options = {.suppress_history_record = TRUE};
  snprintf(prompt, sizeof(prompt), "%s %s | %s",
           restore ? _("Restore") : _("Move to recovery"), name,
           _("Type the file name again:"));
  if (strlen(prompt) + strlen(name) + PROMPT_PADDING >= (size_t)COLS) {
    UI_ShowStatusLineError(ctx, "Widen the terminal to verify the complete name");
    return FALSE;
  }
  return UI_ReadStringWithPromptOptions(ctx, ctx->active, prompt, approval,
                                         PATH_LENGTH, HST_FILE, &options) == CR &&
         strcmp(name, approval) == 0;
}

void UI_SyncRecover(ViewContext *ctx, const char *source, const char *destination,
                    BOOL restore) {
  const UIPromptOptions options = {.suppress_history_record = TRUE};
  char name[PATH_LENGTH + 1] = "";
  struct stat original, current, src, vault;
  RecoveryMove move = {.file = -1, .from = -1, .to = -1};
  int recovery = -1;
  int dest = open(destination, RECOVERY_DIR_FLAGS);
  if (dest < 0 || strstr(source, "/.ytnova-recovery-") ||
      strstr(destination, "/.ytnova-recovery-") ||
      fstat(dest, &original) || lstat(source, &src))
    goto fail;
  if (UI_ReadStringWithPromptOptions(ctx, ctx->active, _("Relative file:"),
                                     name, PATH_LENGTH, HST_FILE, &options) != CR)
    goto done;
  if (!ValidRelativeName(name))
    goto fail;
  recovery = OpenRecoveryRoot(dest, &original, !restore);
  if (recovery < 0 || fstat(recovery, &vault) || SameNode(&vault, &src) ||
      !PrepareMove(&move, name, dest, recovery, restore) ||
      (!restore && !SourceAbsent(source, name, move.leaf)))
    goto fail;
  if (!ConfirmMove(ctx, name, restore))
    goto done;
  int verify = OpenRecoveryRoot(dest, &original, FALSE);
  BOOL same = verify >= 0 && !fstat(verify, &current) && SameNode(&vault, &current);
  if (verify >= 0)
    close(verify);
  if (!same || lstat(destination, &current) || !SameNode(&original, &current) ||
      lstat(source, &current) || !SameNode(&src, &current) ||
      (!restore && !SourceAbsent(source, name, move.leaf)) ||
      !CommitMove(&move, name, dest, recovery, restore))
    goto fail;
  UI_ShowStatusLineNotice(ctx, "%s", restore ? _("File restored") : _("Moved to recovery"));
  goto done;
fail:
  UI_ShowStatusLineError(ctx, "Cannot confirm move. Check destination and sibling .ytnova-recovery directory.");
done:
  CloseMove(&move);
  if (recovery >= 0)
    close(recovery);
  if (dest >= 0)
    close(dest);
}
#else
void UI_SyncRecover(ViewContext *ctx, const char *source, const char *destination,
                    BOOL restore) {
  (void)source;
  (void)destination;
  (void)restore;
  UI_ShowStatusLineError(ctx, "Exclusive recovery moves unavailable on this system");
}
#endif
