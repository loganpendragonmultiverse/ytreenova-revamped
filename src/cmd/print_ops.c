/***************************************************************************
 *
 * src/cmd/print_ops.c
 * Write/Print Dialog and Formatting Logic
 *
 ***************************************************************************/

#include "ytnova_cmd.h"
#include "ytnova_fs.h"
#include "ytnova_print_catalog.h"
#include "ytnova_runtime_launch.h"
#include <fcntl.h>
#include <pwd.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <unistd.h>

/* Expand a leading ~/ to $HOME/. dest must be at least PATH_LENGTH+1 bytes. */
static void ExpandPath(const char *src, char *dest, size_t dest_size) {
  if (src[0] == '~' && (src[1] == '/' || src[1] == '\0' || src[1] == ' ')) {
    const char *home = getenv("HOME");
    if (!home || *home == '\0') {
      const struct passwd *pw = getpwuid(getuid());
      if (pw)
        home = pw->pw_dir;
    }
    if (home) {
      snprintf(dest, dest_size, "%s%s", home, src + 1);
      return;
    }
  }
  snprintf(dest, dest_size, "%s", src);
}

static const struct Volume *PrintSourceVolume(const ViewContext *ctx,
                                               const DirEntry *dir) {
  struct Volume *volume;
  struct Volume *next;

  if (!dir)
    return NULL;
  while (dir->up_tree)
    dir = dir->up_tree;

  if (ctx->active->vol && ctx->active->vol->vol_stats.tree == dir)
    return ctx->active->vol;

  HASH_ITER(hh, ctx->volumes_head, volume, next) {
    if (volume->vol_stats.tree == dir)
      return volume;
  }
  return NULL;
}

/* Write a single file to out_fp.
 * is_first / is_last control whether to emit the page-break separator between
 * files: the separator appears AFTER each file except the last.
 * Framed mode wraps the filename with the configured separator. Page-break
 * mode emits a simple heading and uses the configured separator only between
 * tagged outputs.
 */
static int PrintFileContent(const ViewContext *ctx, FileEntry *file_entry,
                            FILE *out_fp, const PrintConfig *config, BOOL is_first,
                            BOOL is_last) {
  char file_name_path[PATH_LENGTH + 1];
  int in_fd;
  char buffer[4096];
  ssize_t bytes_read;
  int result = 0;

  (void)is_first; /* Reserved for future use (e.g., per-file preamble) */

  const struct Volume *source = PrintSourceVolume(ctx, file_entry->dir_entry);
  if (!source)
    return -1;
  int mode = source->vol_stats.log_mode;
  (void)GetRealFileNamePath(file_entry, file_name_path, mode);

  if (config->format == PRINT_FORMAT_FRAMED) {
    fprintf(out_fp, "%s\n%s\n\n", file_entry->name,
            config->frame_separator[0] ? config->frame_separator : "```");
  } else if (config->format == PRINT_FORMAT_PAGEBREAK) {
    fprintf(out_fp, "### %s\n\n", file_entry->name);
  }

  if (mode == DISK_MODE || mode == USER_MODE) {
    in_fd = open(file_name_path, O_RDONLY);
    if (in_fd != -1) {
      while ((bytes_read = read(in_fd, buffer, sizeof(buffer))) > 0) {
        if (fwrite(buffer, 1, bytes_read, out_fp) < (size_t)bytes_read) {
          result = -1;
          break;
        }
      }
      if (bytes_read < 0)
        result = -1;
      close(in_fd);
    } else {
      result = -1;
    }
  } else {
    /* ARCHIVE_MODE */
#ifdef HAVE_LIBARCHIVE
    const char *archive = source->vol_stats.log_path;
    if (fflush(out_fp) != 0 ||
        ExtractArchiveEntry(archive, file_name_path, fileno(out_fp), NULL,
                            NULL) != 0)
      result = -1;
#else
    result = -1;
#endif
  }

  /* Separator acts as a page-break divider between files, not a wrapper.
   * Emit it after each file except the last. */
  if (config->format == PRINT_FORMAT_FRAMED) {
    fprintf(out_fp, "\n%s\n\n",
            config->frame_separator[0] ? config->frame_separator : "```");
  } else if (config->format == PRINT_FORMAT_PAGEBREAK) {
    if (!is_last) {
      fprintf(out_fp, "\n%s\n\n", config->frame_separator);
    } else {
      fprintf(out_fp, "\n");
    }
  } else {
    /* RAW or Default */
    fprintf(out_fp, "\n");
  }

  return result;
}

static int PrintDirectoryListing(const ViewContext *ctx, const DirEntry *dir_entry,
                                 FILE *out_fp, const PrintConfig *config) {
  const YtreeNovaPanel *active_panel = ctx ? ctx->active : NULL;
  BOOL hide_dot_files =
      (active_panel != NULL && active_panel->hide_dot_files) ? TRUE : FALSE;
  const FileEntry *file_entry;

  if (!dir_entry || !out_fp || !config)
    return -1;

  if (config->format == PRINT_FORMAT_FRAMED) {
    fprintf(out_fp, "%s\n%s\n\n", dir_entry->name,
            config->frame_separator[0] ? config->frame_separator : "```");
  } else if (config->format == PRINT_FORMAT_PAGEBREAK) {
    fprintf(out_fp, "### %s\n\n", dir_entry->name);
  }

  for (file_entry = dir_entry->file; file_entry; file_entry = file_entry->next) {
    if (file_entry->matching) {
      if (!hide_dot_files || file_entry->name[0] != '.') {
        fprintf(out_fp, "%s\n", file_entry->name);
      }
    }
  }

  if (config->format == PRINT_FORMAT_FRAMED) {
    fprintf(out_fp, "\n%s\n\n",
            config->frame_separator[0] ? config->frame_separator : "```");
  } else {
    fprintf(out_fp, "\n");
  }

  return ferror(out_fp) ? -1 : 0;
}

static FileEntry *SelectedPrintFile(const ViewContext *ctx,
                                    const DirEntry *dir_entry) {
  int file_index = dir_entry->start_file + dir_entry->cursor_pos;

  if (ctx->active->saved_focus != FOCUS_FILE || !ctx->active->file_entry_list ||
      file_index < 0 || (unsigned int)file_index >= ctx->active->file_count)
    return NULL;
  return ctx->active->file_entry_list[file_index].file;
}

static char *TaggedCatalogPath(const ViewContext *ctx, FileEntry *file) {
  char path[PATH_LENGTH + 1];
  char target[2 * PATH_LENGTH + 3];
  const struct Volume *source = PrintSourceVolume(ctx, file->dir_entry);

  if (!source)
    return NULL;
  GetFileNamePath(file, path);
  if (source->vol_stats.log_mode != ARCHIVE_MODE)
    return strdup(path);

  const char *archive = source->vol_stats.display_path[0]
                            ? source->vol_stats.display_path
                            : source->vol_stats.log_path;
  int length = snprintf(target, sizeof(target), "%s::%s", archive,
                        path[0] == '/' ? path + 1 : path);
  return length < 0 || (size_t)length >= sizeof(target) ? NULL : strdup(target);
}

static int CompareTaggedCatalogPaths(const void *left, const void *right) {
  char *const *a = left;
  char *const *b = right;
  return strcmp(*a, *b);
}

static int WriteTaggedCatalog(const ViewContext *ctx, FILE *out) {
  const YtreeNovaPanel *panel = ctx->active;
  unsigned int count = 0;
  int result = 0;

  if (!panel->file_entry_list || panel->file_count == 0)
    return 0;
  char **paths = calloc(panel->file_count, sizeof(*paths));
  if (!paths)
    return -1;

  for (unsigned int i = 0; i < panel->file_count; i++) {
    FileEntry *file = panel->file_entry_list[i].file;
    if (file && file->tagged && file->matching) {
      paths[count] = TaggedCatalogPath(ctx, file);
      if (!paths[count]) {
        result = -1;
        break;
      }
      count++;
    }
  }
  if (result == 0) {
    qsort(paths, count, sizeof(*paths), CompareTaggedCatalogPaths);
    for (unsigned int i = 0; i < count; i++) {
      if (PrintCatalogRecord(out, paths[i], FALSE) != 0) {
        result = -1;
        break;
      }
    }
  }
  for (unsigned int i = 0; i < count; i++)
    free(paths[i]);
  free(paths);
  return result;
}

PrintWriteStatus Cmd_WritePrintOutput(ViewContext *ctx, DirEntry *dir_entry,
                                      BOOL tagged, PrintConfig *config,
                                      int *is_pipe, char *error_target) {
  FILE *out_fp = NULL;
  int pipe_output = FALSE;
  char *dest_raw;
  char expanded[PATH_LENGTH + 1];
  PrintDestination destination;
  PrintConfig effective;
  const char *dest;
  char path[PATH_LENGTH + 1];
  int start_dir_fd;
  int write_failed = FALSE;
  int close_failed = FALSE;
  int child_status = 0;
  pid_t child_pid = -1;
  void (*old_sigpipe)(int) = SIG_DFL;

  if (is_pipe) {
    *is_pipe = FALSE;
  }
  if (error_target) {
    error_target[0] = '\0';
  }
  if (!ctx || !ctx->active || !dir_entry || !config) {
    return PRINT_WRITE_IO_ERROR;
  }
  dest_raw = config->print_to;
  destination = config->destination;

  /* Strip leading spaces */
  while (*dest_raw == ' ')
    dest_raw++;

  if (*dest_raw == '\0') {
    return PRINT_WRITE_NO_DESTINATION;
  }

  dest = dest_raw;
  if (*dest == '>') {
    destination = PRINT_DESTINATION_FILE;
    dest++;
    while (*dest == ' ')
      dest++;
  } else if (*dest == '!') {
    destination = PRINT_DESTINATION_COMMAND;
    dest++;
    while (*dest == ' ')
      dest++;
  }

  if (*dest == '\0') {
    return PRINT_WRITE_NO_DESTINATION;
  }

  /* Robustly save current working directory */
  start_dir_fd = open(".", O_RDONLY);
  if (start_dir_fd == -1) {
    return PRINT_WRITE_IO_ERROR;
  }

  /* Change to the current panel's directory so bare relative paths work */
  if (ctx->view_mode == DISK_MODE || ctx->view_mode == USER_MODE) {
    if (chdir(GetPath(dir_entry, path))) {
      close(start_dir_fd);
      return PRINT_WRITE_IO_ERROR;
    }
  }

  if (destination == PRINT_DESTINATION_FILE) {
    pipe_output = FALSE;
    ExpandPath(dest, expanded, sizeof(expanded));
    out_fp = fopen(expanded, "a");
  } else {
    pipe_output = TRUE;
    if (RuntimeLaunchStartShellWriter(dest, NULL, &out_fp, &child_pid) == 0) {
      old_sigpipe = signal(SIGPIPE, SIG_IGN);
    } else {
      out_fp = NULL;
    }
  }

  if (out_fp == NULL) {
    if (fchdir(start_dir_fd) == -1) {
    }
    close(start_dir_fd);
    if (error_target) {
      snprintf(error_target, PATH_LENGTH + 1, "%s",
               pipe_output ? dest : expanded);
    }
    if (is_pipe) {
      *is_pipe = pipe_output;
    }
    return PRINT_WRITE_OPEN_FAILED;
  }

  effective = *config;
  if (pipe_output && effective.format != PRINT_FORMAT_CATALOG)
    effective.format = PRINT_FORMAT_RAW;

  if (effective.format == PRINT_FORMAT_CATALOG) {
    const FileEntry *file = SelectedPrintFile(ctx, dir_entry);
    int result;

    if (tagged)
      result = WriteTaggedCatalog(ctx, out_fp);
    else if (file)
      result = PrintCatalogRecord(out_fp, file->name, FALSE);
    else
      result = PrintCatalogTree(out_fp, dir_entry, ctx->active->hide_dot_files);
    write_failed = result != 0;
  } else if (tagged) {
    /* Count tagged files first */
    int total_tagged = 0, written = 0;
    int i;
    for (i = 0; i < (int)ctx->active->file_count; i++) {
      const FileEntry *fe = ctx->active->file_entry_list[i].file;
      if (fe && fe->tagged && fe->matching)
        total_tagged++;
    }
    for (i = 0; i < (int)ctx->active->file_count; i++) {
      FileEntry *fe_ptr = ctx->active->file_entry_list[i].file;
      if (fe_ptr && fe_ptr->tagged && fe_ptr->matching) {
        written++;
        if (PrintFileContent(ctx, fe_ptr, out_fp, &effective, written == 1,
                             written == total_tagged) != 0) {
          write_failed = TRUE;
          break;
        }
      }
    }
  } else {
    FileEntry *fe_ptr = SelectedPrintFile(ctx, dir_entry);

    if (fe_ptr) {
      if (PrintFileContent(ctx, fe_ptr, out_fp, &effective, TRUE, TRUE) != 0) {
        write_failed = TRUE;
      }
    } else if (PrintDirectoryListing(ctx, dir_entry, out_fp, &effective) != 0) {
      write_failed = TRUE;
    }
  }

  if (pipe_output) {
    if (RuntimeLaunchCloseWriter(out_fp, child_pid, &child_status) != 0 ||
        child_status != 0) {
      close_failed = TRUE;
    }
    if (old_sigpipe != SIG_ERR) {
      (void)signal(SIGPIPE, old_sigpipe);
    }
  } else {
    if (fclose(out_fp) != 0) {
      close_failed = TRUE;
    }
  }

  if (fchdir(start_dir_fd) == -1)
    write_failed = TRUE;
  close(start_dir_fd);

  if (is_pipe) {
    *is_pipe = pipe_output;
  }
  if (write_failed || close_failed) {
    if (error_target) {
      snprintf(error_target, PATH_LENGTH + 1, "%s",
               pipe_output ? dest : expanded);
    }
    return pipe_output && close_failed ? PRINT_WRITE_OPEN_FAILED
                                       : PRINT_WRITE_IO_ERROR;
  }
  return PRINT_WRITE_OK;
}
