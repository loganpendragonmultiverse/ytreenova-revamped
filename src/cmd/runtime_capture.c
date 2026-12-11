/***************************************************************************
 * Captured-provider lifecycle owner. No terminal or panel state lives here.
 ***************************************************************************/
/* Expose only the native descriptor-close extensions used by this owner. */
#if defined(__OpenBSD__) && !defined(_BSD_SOURCE)
#define _BSD_SOURCE 1
#endif
#if defined(__NetBSD__) && !defined(_NETBSD_SOURCE)
#define _NETBSD_SOURCE 1
#endif
#if defined(__sun) && !defined(__EXTENSIONS__)
#define __EXTENSIONS__ 1
#endif
#include "ytnova_runtime_capture.h"

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#ifdef __linux__
#include <dirent.h>
#include <sys/syscall.h>
#endif

#define CAPTURE_POLL_MS 20
#define CAPTURE_READ_BYTES 4096
#define CAPTURE_FD_CHUNK 32U
#define CAPTURE_FDS_MAX 65536U
#define CAPTURE_FD_RADIX 10

static int CaptureClock(long long *milliseconds) {
  struct timespec now;
  int status;
  do {
    status = clock_gettime(CLOCK_MONOTONIC, &now);
  } while (status < 0 && errno == EINTR);
  if (status != 0)
    return -1;
  *milliseconds = (long long)now.tv_sec * 1000 + now.tv_nsec / 1000000;
  return 0;
}

/* Keep internal descriptors away from stdio even if the caller closed it. */
static int CaptureLiftFd(int fd) {
  int lifted;
  if (fd > STDERR_FILENO)
    return fd;
  lifted = fcntl(fd, F_DUPFD_CLOEXEC, STDERR_FILENO + 1);
  close(fd);
  return lifted;
}

static int CapturePipe(int descriptors[2]) {
  if (pipe(descriptors) != 0)
    return -1;
  descriptors[0] = CaptureLiftFd(descriptors[0]);
  descriptors[1] = CaptureLiftFd(descriptors[1]);
  if (descriptors[0] < 0 || descriptors[1] < 0 ||
      fcntl(descriptors[0], F_SETFD, FD_CLOEXEC) == -1 ||
      fcntl(descriptors[1], F_SETFD, FD_CLOEXEC) == -1 ||
      fcntl(descriptors[0], F_SETFL, O_NONBLOCK) == -1) {
    int saved = errno;
    if (descriptors[0] >= 0)
      close(descriptors[0]);
    if (descriptors[1] >= 0)
      close(descriptors[1]);
    errno = saved;
    return -1;
  }
  return 0;
}

#ifdef __linux__
/* Limits can be lowered below an already-open descriptor. Snapshot the actual
 * table completely before closing anything, including the directory handle. */
static int CaptureSnapshotFds(int **fds_out, size_t *count_out) {
  DIR *directory = opendir("/proc/self/fd");
  int *fds = NULL;
  size_t count = 0;
  size_t capacity = 0;
  int error = 0;
  if (!directory)
    return -1;
  for (;;) {
    const struct dirent *entry;
    char *end;
    long number;
    errno = 0;
    entry = readdir(directory);
    if (!entry) {
      if (errno == EINTR)
        continue;
      error = errno;
      break;
    }
    if (entry->d_name[0] == '.')
      continue;
    if (entry->d_name[0] < '0' || entry->d_name[0] > '9') {
      error = EIO;
      break;
    }
    number = strtol(entry->d_name, &end, CAPTURE_FD_RADIX);
    if (errno || end == entry->d_name || *end || number < 0 || number > INT_MAX) {
      error = EIO;
      break;
    }
    if (number <= STDERR_FILENO)
      continue;
    if (count == capacity) {
      int *grown;
      if (capacity >= CAPTURE_FDS_MAX ||
          capacity > SIZE_MAX / sizeof(*fds) - CAPTURE_FD_CHUNK) {
        error = EOVERFLOW;
        break;
      }
      capacity += CAPTURE_FD_CHUNK;
      grown = realloc(fds, capacity * sizeof(*fds));
      if (!grown) {
        error = ENOMEM;
        break;
      }
      fds = grown;
    }
    fds[count++] = (int)number;
  }
  if (closedir(directory) != 0 && !error)
    error = errno;
  if (error) {
    free(fds);
    errno = error;
    return -1;
  }
  *fds_out = fds;
  *count_out = count;
  return 0;
}
#endif

/* Child-only setup owns failure termination before exec can inherit any FD. */
static void CaptureCloseInherited(void) {
#if defined(__linux__)
#if defined(SYS_close_range) && defined(_GNU_SOURCE)
  if (syscall(SYS_close_range, STDERR_FILENO + 1U, ~0U, 0) == 0)
    return;
#endif
  int *fds = NULL;
  size_t count = 0;
  int error = 0;
  if (CaptureSnapshotFds(&fds, &count) != 0)
    _exit(127);
  /* No opens occur between snapshot and closure. Retrying close after EINTR
   * cannot close a reused descriptor in this single-threaded child. */
  for (size_t index = 0; index < count; ++index) {
    int status;
    do {
      status = close(fds[index]);
    } while (status < 0 && errno == EINTR);
    if (status < 0 && errno != EBADF)
      error = errno;
  }
  free(fds);
  if (error)
    _exit(127);
#elif defined(__FreeBSD__) || defined(__sun)
  closefrom(STDERR_FILENO + 1);
#elif defined(__OpenBSD__) || defined(__NetBSD__)
  int status;
  do {
    status = closefrom(STDERR_FILENO + 1);
  } while (status < 0 && errno == EINTR);
  if (status != 0 && errno != EBADF)
    _exit(127);
#else
  _exit(127);
#endif
}

static void CaptureChild(const RuntimeCaptureRequest *request, int output_fd) {
  int null_fd;
  if (setpgid(0, 0) != 0)
    _exit(127);
  null_fd = open("/dev/null", O_RDWR);
  if (null_fd >= 0)
    null_fd = CaptureLiftFd(null_fd);
  if (null_fd < 0 || dup2(null_fd, STDIN_FILENO) < 0 ||
      dup2(output_fd, STDOUT_FILENO) < 0 ||
      dup2(null_fd, STDERR_FILENO) < 0)
    _exit(127);
  CaptureCloseInherited();
  if (request->working_directory && *request->working_directory &&
      chdir(request->working_directory) != 0)
    _exit(127);
  execvp(request->argv[0], request->argv);
  _exit(127);
}

/* Parent and child both establish the group. EACCES means exec won the race,
 * where the child already established it. Never signal an unverified group. */
static int CaptureOwnGroup(pid_t child) {
  if (setpgid(child, child) == 0)
    return 1;
  if ((errno == EACCES || errno == ESRCH) && getpgid(child) == child)
    return 1;
  return 0;
}

/* WNOWAIT pins the child identity until group cleanup finishes. */
static void CaptureFinish(pid_t child, int own_group,
                           RuntimeCaptureResult *result) {
  int saved = result->error_number;
  if (own_group)
    (void)kill(-child, SIGKILL);
  {
    pid_t waited;
    (void)kill(child, SIGKILL);
    do {
      waited = waitpid(child, &result->wait_status, 0);
    } while (waited < 0 && errno == EINTR);
    if (waited < 0 && result->status == RUNTIME_CAPTURE_OK) {
      result->status = RUNTIME_CAPTURE_ERROR;
      saved = errno;
    }
  }
  result->error_number = saved;
}

static int CaptureRead(int fd, size_t limit, RuntimeCaptureResult *result,
                       int *eof) {
  char bytes[CAPTURE_READ_BYTES];
  size_t room = limit - result->length;
  size_t wanted = room < sizeof(bytes) ? room + 1 : sizeof(bytes);
  ssize_t got = read(fd, bytes, wanted);
  if (got < 0) {
    if (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK)
      return 0;
    result->error_number = errno;
    result->status = RUNTIME_CAPTURE_ERROR;
    return -1;
  }
  if (got == 0)
    *eof = 1;
  else {
    size_t keep = (size_t)got > room ? room : (size_t)got;
    for (size_t i = 0; i < keep; ++i)
      result->output[result->length + i] = bytes[i];
    result->length += keep;
    result->output[result->length] = '\0';
    if ((size_t)got > room) {
      result->status = RUNTIME_CAPTURE_OUTPUT_LIMIT;
      return -1;
    }
  }
  return 0;
}

static void CaptureCollect(const RuntimeCaptureRequest *request, int fd,
                            pid_t child, long long started, int *exited,
                            RuntimeCaptureResult *result) {
  int eof = 0;
  for (;;) {
    long long now;
    siginfo_t child_info;
    int delay;
    struct pollfd descriptor = {fd, POLLIN, 0};
    if (request->cancelled && request->cancelled(request->cancel_data)) {
      result->status = RUNTIME_CAPTURE_CANCELLED;
      return;
    }
    if (CaptureClock(&now) != 0) {
      result->status = RUNTIME_CAPTURE_ERROR;
      result->error_number = errno;
      return;
    }
    if (now - started >= request->timeout_ms) {
      result->status = RUNTIME_CAPTURE_TIMEOUT;
      return;
    }
    if (!*exited) {
      child_info.si_pid = 0;
      if (waitid(P_PID, (id_t)child, &child_info,
                 WEXITED | WNOHANG | WNOWAIT) == 0) {
        if (child_info.si_pid == child)
          *exited = 1;
      } else if (errno != EINTR) {
        result->status = RUNTIME_CAPTURE_ERROR;
        result->error_number = errno;
        return;
      }
    }
    if (!eof && CaptureRead(fd, request->output_limit, result, &eof) < 0)
      return;
    if (eof && *exited)
      return;
    delay = request->timeout_ms - (int)(now - started);
    if (delay > CAPTURE_POLL_MS)
      delay = CAPTURE_POLL_MS;
    /* EOF does not imply child exit; keep cancellation and deadline alive. */
    if (poll(eof ? NULL : &descriptor, eof ? 0 : 1, delay) < 0 && errno != EINTR) {
      result->status = RUNTIME_CAPTURE_ERROR;
      result->error_number = errno;
      return;
    }
  }
}

RuntimeCaptureResult RuntimeCaptureRun(const RuntimeCaptureRequest *request) {
  RuntimeCaptureResult result = {RUNTIME_CAPTURE_ERROR, NULL, 0, 0, 0};
  long long started;
  int descriptors[2];
  pid_t child;
  int own_group;
  int exited = 0;
  if (!request || !request->argv || !request->argv[0] ||
      request->timeout_ms <= 0 || request->output_limit == SIZE_MAX) {
    result.error_number = EINVAL;
    return result;
  }
  if (CaptureClock(&started) != 0) {
    result.error_number = errno;
    return result;
  }
  result.output = malloc(request->output_limit + 1);
  if (!result.output) {
    result.error_number = ENOMEM;
    return result;
  }
  result.output[0] = '\0';
  if (CapturePipe(descriptors) != 0) {
    result.error_number = errno;
    return result;
  }
  child = fork();
  if (child == 0)
    CaptureChild(request, descriptors[1]);
  if (child < 0) {
    result.error_number = errno;
    close(descriptors[1]);
    close(descriptors[0]);
    return result;
  }
  close(descriptors[1]);
  own_group = CaptureOwnGroup(child);
  if (own_group) {
    result.status = RUNTIME_CAPTURE_OK;
    CaptureCollect(request, descriptors[0], child, started, &exited, &result);
  } else
    result.error_number = errno;
  close(descriptors[0]);
  CaptureFinish(child, own_group, &result);
  if (result.status == RUNTIME_CAPTURE_OK) {
    if (WIFSIGNALED(result.wait_status))
      result.status = RUNTIME_CAPTURE_SIGNALLED;
    else if (!WIFEXITED(result.wait_status) || WEXITSTATUS(result.wait_status) != 0)
      result.status = RUNTIME_CAPTURE_EXIT_ERROR;
  }
  return result;
}
