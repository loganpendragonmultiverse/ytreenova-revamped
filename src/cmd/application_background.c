#include "ytnova_application_background.h"
#include "ytnova_i18n.h"
#include "ytnova_runtime_capture.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

enum {
  APPLICATION_ARGV_CAPACITY = 64,
  APPLICATION_OUTPUT_LIMIT = 64 * 1024,
  APPLICATION_TIMEOUT_MS = 30000
};

static struct {
  pid_t process;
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

static int ApplicationOwnerExited(void *data) {
  const pid_t *owner = data;
  return getppid() != *owner;
}

static void CaptureBackgroundApplication(char **argv, const char *directory,
                                         pid_t owner) {
  RuntimeCaptureResult result;
  const RuntimeCaptureRequest request = {
      .argv = argv,
      .working_directory = directory,
      .output_limit = APPLICATION_OUTPUT_LIMIT,
      .timeout_ms = APPLICATION_TIMEOUT_MS,
      .cancelled = ApplicationOwnerExited,
      .cancel_data = &owner};

  if (setsid() == -1)
    _exit(RUNTIME_CAPTURE_ERROR);

  (void)close(STDIN_FILENO);
  (void)close(STDOUT_FILENO);
  (void)close(STDERR_FILENO);
  result = RuntimeCaptureRun(&request);
  free(result.output);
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
  background.process = 0;
  background.status = result > 0 && WIFEXITED(status)
                          ? (RuntimeCaptureStatus)WEXITSTATUS(status)
                          : RUNTIME_CAPTURE_ERROR;
}

int ApplicationBackgroundStart(char *command_line, const char *directory,
                               const char *label) {
  char *argv[APPLICATION_ARGV_CAPACITY];
  pid_t owner = getpid();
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

  process = fork();
  if (process < 0)
    return -1;
  if (process == 0)
    CaptureBackgroundApplication(argv, directory, owner);
  background.process = process;
  (void)snprintf(background.label, sizeof(background.label), "%s", label);
  return 0;
}

BOOL ApplicationBackgroundActive(void) {
  return background.process > 0;
}

const char *ApplicationBackgroundLabel(void) {
  return background.label;
}

const char *ApplicationBackgroundStatus(void) {
  if (ApplicationBackgroundActive())
    return _("Running");
  switch (background.status) {
  case RUNTIME_CAPTURE_OK:
    return _("Completed");
  case RUNTIME_CAPTURE_EXIT_ERROR:
    return _("Command exited with an error");
  case RUNTIME_CAPTURE_TIMEOUT:
    return _("Time limit reached");
  case RUNTIME_CAPTURE_OUTPUT_LIMIT:
    return _("Output limit reached");
  case RUNTIME_CAPTURE_SIGNALLED:
    return _("Stopped by a signal");
  default:
    return _("Could not run command");
  }
}
