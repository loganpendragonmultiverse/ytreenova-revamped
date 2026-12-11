#include "ytnova_cmd.h"
#include "ytnova_compare.h"
#include "ytnova_fs.h"
#include "ytnova_ui.h"
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CONFLICT_SIZE_SCALE_THRESHOLD 999.5
#define CONFLICT_SIZE_MAX_UNIT_INDEX 5
#define CONFLICT_ELLIPSIS_WIDTH 3
#define CONFLICT_GENERATED_LIMIT 9999U

static void FormatConflictSize(long long value, char *buffer,
                               size_t buffer_size) {
  double scaled = (double)value;
  int unit_index = 0;
  static const char *units[] = {"B", "K", "M", "G", "T", "P"};

  if (!buffer || buffer_size == 0)
    return;

  if (value < 0) {
    (void)snprintf(buffer, buffer_size, "?");
    return;
  }

  while (scaled >= CONFLICT_SIZE_SCALE_THRESHOLD &&
         unit_index < CONFLICT_SIZE_MAX_UNIT_INDEX) {
    scaled /= 1024.0;
    unit_index++;
  }

  if (unit_index == 0)
    (void)snprintf(buffer, buffer_size, "%lld%s", value, units[unit_index]);
  else
    (void)snprintf(buffer, buffer_size, "%.1f%s", scaled, units[unit_index]);
}

static void FormatConflictTime(time_t when, char *buffer, size_t buffer_size) {
  struct tm tm_buf;
  const struct tm *tm_ptr;

  if (!buffer || buffer_size == 0)
    return;

#if defined(_POSIX_THREAD_SAFE_FUNCTIONS)
  tm_ptr = localtime_r(&when, &tm_buf);
#else
  tm_ptr = localtime(&when);
  if (tm_ptr)
    tm_buf = *tm_ptr;
  tm_ptr = tm_ptr ? &tm_buf : NULL;
#endif

  if (!tm_ptr ||
      strftime(buffer, buffer_size, "%Y-%m-%d %H:%M", tm_ptr) == 0) {
    (void)snprintf(buffer, buffer_size, "?");
  }
}

static const char *ConflictTimeRelation(const struct stat *src_stat,
                                        const struct stat *dst_stat) {
  if (!src_stat || !dst_stat)
    return "time unknown";
  if (dst_stat->st_mtime > src_stat->st_mtime)
    return "dst newer";
  if (dst_stat->st_mtime < src_stat->st_mtime)
    return "dst older";
  return "same time";
}

static const char *ConflictSizeRelation(const struct stat *src_stat,
                                        const struct stat *dst_stat) {
  if (!src_stat || !dst_stat)
    return "size unknown";
  if (dst_stat->st_size > src_stat->st_size)
    return "dst bigger";
  if (dst_stat->st_size < src_stat->st_size)
    return "dst smaller";
  return "same size";
}

static BOOL BuildConflictDetail(const TransferConflictRequest *request,
                                char *buffer, size_t buffer_size) {
  const struct stat *src_stat;
  const struct stat *dst_stat;
  char src_size[24];
  char dst_size[24];
  char src_time[20];
  char dst_time[20];
  int written;

  if (!request || !buffer || buffer_size == 0 ||
      !request->source.metadata_known || !request->destination.metadata_known)
    return FALSE;
  src_stat = &request->source.metadata;
  dst_stat = &request->destination.metadata;

  FormatConflictSize((long long)src_stat->st_size, src_size, sizeof(src_size));
  FormatConflictSize((long long)dst_stat->st_size, dst_size, sizeof(dst_size));
  FormatConflictTime(src_stat->st_mtime, src_time, sizeof(src_time));
  FormatConflictTime(dst_stat->st_mtime, dst_time, sizeof(dst_time));

  written = snprintf(buffer, buffer_size, "src %s %s | dst %s %s | %s, %s",
                     src_size, src_time, dst_size, dst_time,
                     ConflictSizeRelation(src_stat, dst_stat),
                     ConflictTimeRelation(src_stat, dst_stat));
  return written >= 0 && (size_t)written < buffer_size;
}

static void BuildConflictPrompt(ViewContext *ctx,
                                 const TransferConflictRequest *request,
                                 char *message, size_t capacity) {
  const char *prefix = _("Overwrite ");
  const char *choices = request->alternate_name
      ? _("? (Y)es/(N)o/(A)ll/(J)compare/(G)name/(Q)uit")
      : _("? (Y)es/(N)o/(A)ll/(J)compare/(Q)uit");
  int available = getmaxx(ctx->ctx_border_window) - 2 - StrVisualLength(prefix) -
                  StrVisualLength(choices);
  BOOL clipped = StrVisualLength(request->destination.identity) > available;
  char *identity = StrRight(request->destination.identity,
                             available > CONFLICT_ELLIPSIS_WIDTH
                                 ? (size_t)(available - (clipped ? CONFLICT_ELLIPSIS_WIDTH : 0)) : 0);

  (void)snprintf(message, capacity, "%s%s%s%s", prefix, clipped ? "..." : "",
                 identity, choices);
  free(identity);
}

typedef struct {
  const char *leaf;
  const char *suffix;
  size_t limit;
} ConflictNamePattern;

static ConflictNamePattern BuildConflictNamePattern(const char *leaf, size_t limit) {
  const char *suffix = strrchr(leaf, '.');

  if (!suffix || suffix == leaf)
    suffix = leaf + strlen(leaf);
  return (ConflictNamePattern){leaf, suffix, limit};
}

static BOOL FormatConflictName(const ConflictNamePattern *pattern, unsigned int index,
                                char *output) {
  char serial[16];
  int digits = snprintf(serial, sizeof(serial), ".%u", index);
  size_t suffix_length = strlen(pattern->suffix);
  size_t stem = (size_t)(pattern->suffix - pattern->leaf);

  if (digits < 0 || suffix_length >= pattern->limit ||
      (size_t)digits >= pattern->limit - suffix_length)
    return FALSE;
  size_t used = suffix_length + (size_t)digits;
  if (stem > pattern->limit - used)
    stem = pattern->limit - used;
  while (stem && ((unsigned char)pattern->leaf[stem] & 0xc0U) == 0x80U)
    --stem;
  if (!stem)
    return FALSE;
  (void)snprintf(output, NAME_MAX + 1, "%.*s%s%s", (int)stem, pattern->leaf,
                 serial, pattern->suffix);
  return TRUE;
}

static BOOL SuggestDiskConflictName(const char *path, char *suggestion) {
  char parent[PATH_LENGTH + 1];
  char candidate[PATH_LENGTH + 1];
  const char *slash = strrchr(path, FILE_SEPARATOR_CHAR);
  const char *leaf = slash ? slash + 1 : path;
  long limit;

  if (slash)
    (void)snprintf(parent, sizeof(parent), "%.*s", (int)(leaf - path), path);
  else
    (void)snprintf(parent, sizeof(parent), ".");
  limit = pathconf(parent, _PC_NAME_MAX);
  if (limit <= 0 || limit > NAME_MAX)
    limit = NAME_MAX;

  ConflictNamePattern pattern = BuildConflictNamePattern(leaf, (size_t)limit);
  for (unsigned int index = 1; index <= CONFLICT_GENERATED_LIMIT; ++index) {
    struct stat existing;

    if (!FormatConflictName(&pattern, index, suggestion) ||
        Path_Join(candidate, sizeof(candidate), parent, suggestion) != 0)
      return FALSE;
    if (lstat(candidate, &existing) != 0)
      return errno == ENOENT;
  }
  return FALSE;
}

#ifdef HAVE_LIBARCHIVE
typedef struct {
  ConflictNamePattern pattern;
  const char *path;
  size_t parent_length;
  BOOL used[CONFLICT_GENERATED_LIMIT + 1];
} ArchiveConflictNames;

static unsigned int ArchiveConflictSerial(const char *leaf, size_t length,
                                           const char *suffix) {
  size_t suffix_length = strlen(suffix);
  const char *end, *digits;
  char *after;
  unsigned long number;

  if (length <= suffix_length ||
      memcmp(leaf + length - suffix_length, suffix, suffix_length) != 0)
    return 0;
  end = leaf + length - suffix_length;
  for (digits = end; digits > leaf && digits[-1] >= '0' && digits[-1] <= '9';)
    --digits;
  if (digits == end || digits == leaf || digits[-1] != '.')
    return 0;
  number = strtoul(digits, &after, 10);
  return after == end && number <= CONFLICT_GENERATED_LIMIT ? (unsigned int)number : 0;
}

static void VisitArchiveConflictName(const char *stored, void *data) {
  ArchiveConflictNames *names = data;
  char candidate[NAME_MAX + 1];
  const char *basename;
  size_t length;
  unsigned int index;

  if (stored[0] == '.' && stored[1] == '/')
    stored += 2;
  if (strncmp(stored, names->path, names->parent_length) != 0)
    return;
  basename = stored + names->parent_length;
  length = strcspn(basename, FILE_SEPARATOR_STRING);
  if (length > names->pattern.limit)
    return;
  index = ArchiveConflictSerial(basename, length, names->pattern.suffix);
  if (index && FormatConflictName(&names->pattern, index, candidate) &&
      strlen(candidate) == length && memcmp(candidate, basename, length) == 0)
    names->used[index] = TRUE;
}

static BOOL SuggestArchiveConflictName(ViewContext *ctx,
                                       const TransferEndpoint *destination,
                                       char *suggestion) {
  const char *path = destination->member_path;
  const char *slash = strrchr(path, FILE_SEPARATOR_CHAR);
  const char *leaf = slash ? slash + 1 : path;
  size_t parent_length = (size_t)(leaf - path);
  size_t limit = MINIMUM(NAME_MAX, PATH_LENGTH - 1 - parent_length);
  ArchiveConflictNames names = {
      .pattern = BuildConflictNamePattern(leaf, limit),
      .path = path, .parent_length = parent_length};

  if (Archive_VisitMembers(destination->archive_path, VisitArchiveConflictName,
                            &names, ctx->hook_archive_callback, ctx) != 0)
    return FALSE;
  for (unsigned int index = 1; index <= CONFLICT_GENERATED_LIMIT; ++index)
    if (!names.used[index])
      return FormatConflictName(&names.pattern, index, suggestion);
  return FALSE;
}
#endif

static BOOL SuggestConflictName(ViewContext *ctx,
                                 const TransferEndpoint *destination,
                                 char *suggestion) {
#ifdef HAVE_LIBARCHIVE
  if (destination->kind == TRANSFER_ENDPOINT_ARCHIVE)
    return SuggestArchiveConflictName(ctx, destination, suggestion);
#else
  (void)ctx;
#endif
  return SuggestDiskConflictName(destination->disk_path, suggestion);
}

static BOOL ReadConflictName(ViewContext *ctx,
                              const TransferConflictRequest *request) {
  char *name = request->alternate_name;

  if (!SuggestConflictName(ctx, &request->destination, name)) {
    UI_Message(ctx, "Could not suggest an available name.");
    return FALSE;
  }
  for (;;) {
    if (UI_ReadString(ctx, ctx->active, "Keep both as:", name,
                      PATH_LENGTH, HST_FILE) != CR)
      return FALSE;
    if (name[0] && strlen(name) <= NAME_MAX &&
        !strchr(name, FILE_SEPARATOR_CHAR) &&
        (request->destination.kind == TRANSFER_ENDPOINT_DISK || !strchr(name, '\\')) &&
        strcmp(name, ".") != 0 && strcmp(name, "..") != 0)
      return TRUE;
    UI_Message(ctx, "Enter a valid filename in the destination directory.");
  }
}

int UI_AskConflict(ViewContext *ctx, const TransferConflictRequest *request,
                   int *mode_flags) {
  char message[1024];
  char detail[128];

  if (!ctx || !request)
    return CONFLICT_ABORT;
  if (mode_flags && *mode_flags == CONFLICT_ALL)
    return CONFLICT_ALL;
  for (;;) {
    int key;
    const char *keys = request->alternate_name ? "YNAQJG\033" : "YNAQJ\033";

    BuildConflictPrompt(ctx, request, message, sizeof(message));
    if (BuildConflictDetail(request, detail, sizeof(detail)))
      key = InputChoiceWithDetail(ctx, message, detail, keys);
    else
      key = InputChoice(ctx, message, keys);
    if (key == 'J') {
      FileCompare_RunPair(ctx, &request->source, &request->destination, TRUE);
      continue;
    }
    if (key == 'G' && request->alternate_name) {
      if (ReadConflictName(ctx, request))
        return CONFLICT_GENERATED;
      continue;
    }
    if (key == 'Y')
      return CONFLICT_OVERWRITE;
    if (key == 'N')
      return CONFLICT_SKIP;
    if (key == 'A') {
      if (mode_flags)
        *mode_flags = CONFLICT_ALL;
      return CONFLICT_ALL;
    }
    return CONFLICT_ABORT;
  }
}
