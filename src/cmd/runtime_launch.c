/***************************************************************************
 *
 * src/cmd/runtime_launch.c
 * Shared runtime child-process launch helpers
 *
 ***************************************************************************/

#include "ytnova_runtime_launch.h"
#include "ytnova_runtime_capture.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static int RuntimeLaunchWaitInternal(pid_t child_pid, int *status_out) {
  int wait_status;
  pid_t wait_result;

  do {
    wait_result = waitpid(child_pid, &wait_status, 0);
  } while (wait_result == -1 && errno == EINTR);

  if (wait_result == -1) {
    return -1;
  }
  if (status_out != NULL) {
    *status_out = wait_status;
  }
  return 0;
}

static void RuntimeLaunchCloseOwnedFds(int fd_a, int fd_b, int fd_c) {
  if (fd_a > STDERR_FILENO) {
    close(fd_a);
  }
  if (fd_b > STDERR_FILENO && fd_b != fd_a) {
    close(fd_b);
  }
  if (fd_c > STDERR_FILENO && fd_c != fd_a && fd_c != fd_b) {
    close(fd_c);
  }
}

int RuntimeLaunchExecArgvChild(const char *working_directory,
                                      char *const argv[], int stdin_fd,
                                      int stdout_fd, int stderr_fd,
                                      BOOL create_session) {
  if (argv == NULL || argv[0] == NULL) {
    errno = EINVAL;
    return -1;
  }

  if (create_session && setsid() == -1) {
    return -1;
  }
  if (working_directory != NULL && *working_directory != '\0' &&
      chdir(working_directory) != 0) {
    return -1;
  }

  if (stdin_fd >= 0 && stdin_fd != STDIN_FILENO &&
      dup2(stdin_fd, STDIN_FILENO) == -1) {
    return -1;
  }
  if (stdout_fd >= 0 && stdout_fd != STDOUT_FILENO &&
      dup2(stdout_fd, STDOUT_FILENO) == -1) {
    return -1;
  }
  if (stderr_fd >= 0 && stderr_fd != STDERR_FILENO &&
      dup2(stderr_fd, STDERR_FILENO) == -1) {
    return -1;
  }

  RuntimeLaunchCloseOwnedFds(stdin_fd, stdout_fd, stderr_fd);
  execvp(argv[0], argv);
  return -1;
}

int RuntimeLaunchWait(pid_t child_pid, int *status_out) {
  return RuntimeLaunchWaitInternal(child_pid, status_out);
}

int RuntimeLaunchRunShell(const char *command_line,
                         const char *working_directory, int stdin_fd,
                         int stdout_fd, int stderr_fd, BOOL create_session,
                         int *status_out) {
  pid_t child_pid;

  if (command_line == NULL || *command_line == '\0') {
    errno = EINVAL;
    return -1;
  }

  child_pid = fork();
  if (child_pid == -1) {
    return -1;
  }
  if (child_pid == 0) {
    (void)RuntimeLaunchExecShellChild(command_line, working_directory, stdin_fd,
                                      stdout_fd, stderr_fd,
                                      create_session);
    _exit(127);
  }

  return RuntimeLaunchWaitInternal(child_pid, status_out);
}

int RuntimeLaunchExecShellChild(const char *command_line,
                                const char *working_directory, int stdin_fd,
                                int stdout_fd, int stderr_fd,
                                BOOL create_session) {
  char *argv[4];

  if (command_line == NULL || *command_line == '\0') {
    errno = EINVAL;
    return -1;
  }

  argv[0] = "/bin/sh";
  argv[1] = "-c";
  argv[2] = (char *)command_line;
  argv[3] = NULL;
  return RuntimeLaunchExecArgvChild(working_directory, argv, stdin_fd, stdout_fd,
                                    stderr_fd, create_session);
}

int RuntimeLaunchStartShellWriter(const char *command_line,
                                  const char *working_directory,
                                  FILE **pipe_fp_out, pid_t *child_pid_out) {
  int pipefd[2];
  pid_t child_pid;
  FILE *pipe_fp;

  if (command_line == NULL || *command_line == '\0' || pipe_fp_out == NULL ||
      child_pid_out == NULL) {
    errno = EINVAL;
    return -1;
  }
  if (pipe(pipefd) != 0) {
    return -1;
  }

  child_pid = fork();
  if (child_pid == -1) {
    close(pipefd[0]);
    close(pipefd[1]);
    return -1;
  }
  if (child_pid == 0) {
    close(pipefd[1]);
    (void)RuntimeLaunchExecShellChild(command_line, working_directory, pipefd[0],
                                      -1, -1, FALSE);
    _exit(127);
  }

  close(pipefd[0]);
  pipe_fp = fdopen(pipefd[1], "w");
  if (pipe_fp == NULL) {
    close(pipefd[1]);
    (void)RuntimeLaunchWaitInternal(child_pid, NULL);
    return -1;
  }

  *pipe_fp_out = pipe_fp;
  *child_pid_out = child_pid;
  return 0;
}

int RuntimeLaunchStartArgvWriter(char *const argv[],
                                 const char *working_directory,
                                 const char *redirect_path,
                                 BOOL redirect_append, FILE **pipe_fp_out,
                                 pid_t *child_pid_out) {
  int pipefd[2];
  pid_t child_pid;
  FILE *pipe_fp;

  if (argv == NULL || argv[0] == NULL || pipe_fp_out == NULL ||
      child_pid_out == NULL) {
    errno = EINVAL;
    return -1;
  }
  if (pipe(pipefd) != 0) {
    return -1;
  }

  child_pid = fork();
  if (child_pid == -1) {
    close(pipefd[0]);
    close(pipefd[1]);
    return -1;
  }
  if (child_pid == 0) {
    int out_fd = -1;

    close(pipefd[1]);
    if (redirect_path != NULL) {
      int flags;

      flags = O_WRONLY | O_CREAT | (redirect_append ? O_APPEND : O_TRUNC);
      out_fd = open(redirect_path, flags, 0666);
      if (out_fd == -1) {
        _exit(127);
      }
    }
    (void)RuntimeLaunchExecArgvChild(working_directory, argv, pipefd[0], out_fd,
                                     -1, FALSE);
    _exit(127);
  }

  close(pipefd[0]);
  pipe_fp = fdopen(pipefd[1], "w");
  if (pipe_fp == NULL) {
    close(pipefd[1]);
    (void)RuntimeLaunchWaitInternal(child_pid, NULL);
    return -1;
  }

  *pipe_fp_out = pipe_fp;
  *child_pid_out = child_pid;
  return 0;
}

int RuntimeLaunchCloseWriter(FILE *pipe_fp, pid_t child_pid, int *status_out) {
  int close_status;
  int wait_status;

  if (pipe_fp == NULL) {
    errno = EINVAL;
    return -1;
  }

  close_status = fclose(pipe_fp);
  if (RuntimeLaunchWaitInternal(child_pid, &wait_status) != 0) {
    return -1;
  }
  if (status_out != NULL) {
    *status_out = wait_status;
  }
  if (close_status != 0) {
    return -1;
  }
  return 0;
}

/* Compatibility adapter: existing callers intentionally supply shell syntax.
 * Never split or guess an argv from the template. Only captured helpers use
 * the bounded owner; interactive and detached launch paths stay independent. */
int RuntimeLaunchCaptureShellOutput(const char *command_line,
                                    const char *working_directory,
                                    char **output_ptr) {
  char *argv[] = {"/bin/sh", "-c", (char *)command_line, NULL};
  RuntimeCaptureRequest request = {
      argv, working_directory, RUNTIME_CAPTURE_METADATA_BYTES,
      RUNTIME_CAPTURE_METADATA_MS, NULL, NULL};
  RuntimeCaptureResult result;
  if (!command_line || !*command_line || !output_ptr) {
    errno = EINVAL;
    return -1;
  }
  *output_ptr = NULL;
  result = RuntimeCaptureRun(&request);
  if (result.status != RUNTIME_CAPTURE_OK) {
    free(result.output);
    errno = result.error_number ? result.error_number : EIO;
    return -1;
  }
  *output_ptr = result.output;
  return 0;
}
