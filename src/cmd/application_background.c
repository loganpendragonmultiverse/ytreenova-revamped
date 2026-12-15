#include "ytnova_application_background.h"
#include "ytnova_i18n.h"
#include "ytnova_provider.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

enum { APPLICATION_ARGV_CAPACITY = 64 };

static struct {
  pid_t process;
  int cancel_fd;
  char label[PATH_LENGTH + 1];
  RuntimeCaptureStatus status;
} background;

static int ParseApplicationArgv(char *line, char **argv) {
  char *input = line, *output = line;
  size_t count = 0;

  while (*input) {
    char quote = '\0';
    input += strspn(input, " \t");
    if (!*input)
      break;
    if (count + 1 >= APPLICATION_ARGV_CAPACITY)
      return -1;

    argv[count++] = output;
    while (*input) {
      char ch = *input++;
      if (quote == '\0' && (ch == ' ' || ch == '\t'))
        break;
      if (ch == '\\' && quote != '\'') {
        if (!*input)
          return -1;
        *output++ = *input++;
      } else if (ch == quote || (quote == '\0' && (ch == '\'' || ch == '"'))) {
        quote = quote == '\0' ? ch : '\0';
      } else {
        if (quote == '\0' && strchr("|&;<>$(){}*?[]~\x60\r\n", ch))
          return -1;
        *output++ = ch;
      }
    }
    if (quote != '\0')
      return -1;
    *output++ = '\0';
  }

  argv[count] = NULL;
  return count && *argv[0] ? 0 : -1;
}

typedef struct {
  pid_t owner;
  int read_fd;
} ApplicationControl;

/* Closing the private writer requests cancellation. The supervisor stays
 * alive until RuntimeCaptureRun has cleaned up and reaped its child. */
static int ApplicationCancelled(void *data) {
  const ApplicationControl *control = data;
  struct pollfd fd = {control->read_fd, POLLIN, 0};
  int ready = poll(&fd, 1, 0);
  return getppid() != control->owner || ready > 0 ||
         (ready < 0 && errno != EINTR);
}

static void CloseApplicationControl(void) {
  if (background.cancel_fd >= 0) {
    close(background.cancel_fd);
    background.cancel_fd = -1;
  }
}

static void CaptureBackgroundApplication(char **argv, const char *directory,
                                         ApplicationControl *control) {
  RuntimeCaptureResult result;
  if (setsid() == -1)
    _exit(RUNTIME_CAPTURE_ERROR);

  (void)close(STDIN_FILENO);
  (void)close(STDOUT_FILENO);
  (void)close(STDERR_FILENO);
  result = ProviderRun(PROVIDER_APP, argv, directory, ApplicationCancelled, control);
  _exit(result.status);
}

void ApplicationBackgroundPoll(void) {
  int status;
  pid_t result;

  if (background.process <= 0)
    return;
  result = waitpid(background.process, &status, WNOHANG);
  if (result == 0 || (result < 0 && errno == EINTR))
    return;
  CloseApplicationControl();
  background.process = 0;
  background.status = result > 0 && WIFEXITED(status)
                          ? (RuntimeCaptureStatus)WEXITSTATUS(status)
                          : RUNTIME_CAPTURE_ERROR;
}

int ApplicationBackgroundStart(char *command_line, const char *directory,
                               const char *label) {
  char *argv[APPLICATION_ARGV_CAPACITY];
  ApplicationControl control = {getpid(), -1};
  int channel[2];
  pid_t process;

  ApplicationBackgroundPoll();
  if (background.process > 0) {
    errno = EBUSY;
    return -1;
  }
  if (!label || !command_line || ParseApplicationArgv(command_line, argv) != 0) {
    errno = EINVAL;
    return -1;
  }

  if (pipe(channel) < 0)
    return -1;
  if (fcntl(channel[1], F_SETFD, FD_CLOEXEC) < 0)
    process = -1;
  else
    process = fork();
  if (process < 0) {
    int saved = errno;
    close(channel[0]);
    close(channel[1]);
    errno = saved;
    return -1;
  }
  if (process == 0) {
    close(channel[1]);
    control.read_fd = channel[0];
    CaptureBackgroundApplication(argv, directory, &control);
    _exit(RUNTIME_CAPTURE_ERROR);
  }
  close(channel[0]);
  background.cancel_fd = channel[1];
  background.process = process;
  (void)snprintf(background.label, sizeof(background.label), "%s", label);
  return 0;
}

void ApplicationBackgroundStop(void) {
  ApplicationBackgroundPoll();
  if (background.process > 0)
    CloseApplicationControl();
}

BOOL ApplicationBackgroundActive(void) {
  return background.process > 0;
}

const char *ApplicationBackgroundLabel(void) {
  return background.label;
}

const char *ApplicationBackgroundStatus(void) {
  if (ApplicationBackgroundActive())
    return background.cancel_fd < 0 ? _("Stopping") : _("Running");
  return ProviderStatus(background.status);
}
