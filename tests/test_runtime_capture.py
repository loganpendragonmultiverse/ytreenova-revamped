"""Bounded captured children must never hold the terminal owner indefinitely."""
import os
import shlex
import subprocess

import pytest


@pytest.fixture
def legacy_capture(tmp_path):
    source = tmp_path / "legacy.c"
    source.write_text(r'''
#include "ytnova_runtime_launch.h"
#include <stdlib.h>
int main(void) {
  char *out = NULL;
  int result = RuntimeLaunchCaptureShellOutput("exec /bin/sh -c 'while :; do :; done'", NULL, &out);
  free(out);
  return result == -1 ? 0 : 1;
}
''')
    binary = tmp_path / "legacy"
    sources = ["src/cmd/runtime_launch.c"]
    if os.path.exists("src/cmd/runtime_capture.c"):
        sources.append("src/cmd/runtime_capture.c")
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), "-std=c99",
                    "-D_GNU_SOURCE", "-Wall", "-Wextra", "-Werror", "-Iinclude",
                    str(source), *sources, "-o", str(binary)], check=True)
    return binary


def test_legacy_capture_has_a_deadline(legacy_capture):
    # A separate session lets the test clean up the deliberately stalled legacy
    # launcher even on the pre-fix code, without leaving its shell behind.
    child = subprocess.Popen([str(legacy_capture)], start_new_session=True)
    try:
        assert child.wait(timeout=4) == 0
    finally:
        if child.poll() is None:
            os.killpg(child.pid, 9)
            child.wait()


@pytest.fixture(params=["-D_GNU_SOURCE", "-D_POSIX_C_SOURCE=200809L"])
def capture_driver(tmp_path, request):
    source = tmp_path / "capture.c"
    source.write_text(r'''
#include "ytnova_runtime_capture.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <unistd.h>
static volatile sig_atomic_t interrupted;
static void interrupt_handler(int sig) { (void)sig; ++interrupted; }
static int cancel(void *data) { int *count = data; return ++*count > 3; }
static int fd_count(void) {
  int count = 0;
  for (int fd = 0; fd < 256; ++fd)
    if (fcntl(fd, F_GETFD) != -1) ++count;
  return count;
}
static void hang(void) { for (;;) pause(); }
static int helper(const char *mode, const char *argument) {
  if (!strcmp(mode, "exit")) return 7;
  if (!strcmp(mode, "signal")) { raise(SIGTERM); return 1; }
  if (!strcmp(mode, "hang")) hang();
  if (!strcmp(mode, "closed")) { close(1); hang(); }
  if (!strcmp(mode, "partial")) { (void)write(1, "partial", 7); hang(); }
  if (!strcmp(mode, "descendant") || !strcmp(mode, "descendant_exit")) {
    int ready[2];
    pid_t group = getpgrp();
    if (pipe(ready) < 0) return 3;
    pid_t monitor = fork();
    if (monitor < 0) return 3;
    if (!monitor) {
      int worker_ready[2], status;
      char byte;
      close(ready[0]);
      /* An out-of-group test observer can reap the real provider descendant
       * portably and report its exit through a FIFO owned by pytest. */
      if (setpgid(0, 0) < 0 || pipe(worker_ready) < 0) _exit(3);
      pid_t worker = fork();
      if (worker < 0) _exit(3);
      if (!worker) {
        close(worker_ready[0]); close(ready[1]);
        if (setpgid(0, group) < 0) _exit(3);
        (void)write(worker_ready[1], "r", 1); close(worker_ready[1]);
        hang();
      }
      close(worker_ready[1]); close(1);
      if (read(worker_ready[0], &byte, 1) != 1) _exit(3);
      close(worker_ready[0]);
      (void)write(ready[1], "r", 1); close(ready[1]);
      while (waitpid(worker, &status, 0) < 0)
        if (errno != EINTR) _exit(3);
      int report = open(getenv("CAPTURE_MONITOR_PATH"), O_WRONLY);
      if (report < 0) _exit(3);
      byte = WIFSIGNALED(status) && WTERMSIG(status) == SIGKILL ? 'k' : 'e';
      (void)write(report, &byte, 1); close(report); _exit(0);
    }
    close(ready[1]);
    char byte;
    if (read(ready[0], &byte, 1) != 1) return 3;
    close(ready[0]);
    if (!strcmp(mode, "descendant_exit")) return 0;
    hang();
  }
  if (!strcmp(mode, "flood")) { for (;;) if (write(1, "xxxxxxxx", 8) < 0) return 0; }
  if (!strcmp(mode, "exact")) {
    char bytes[4096]; memset(bytes, 'x', sizeof(bytes));
    return write(1, bytes, sizeof(bytes)) == sizeof(bytes) ? 0 : 4;
  }
  if (!strcmp(mode, "binary")) { (void)write(1, "a\0b", 3); return 0; }
  if (!strcmp(mode, "empty")) return 0;
  if (!strcmp(mode, "policy")) {
    char input, cwd[4096];
    (void)write(2, "must not escape stderr", 22);
    if (read(0, &input, 1) != 0 || fcntl(atoi(argument), F_GETFD) != -1) return 5;
    if (!getcwd(cwd, sizeof(cwd))) return 6;
    printf("%s", cwd); return 0;
  }
  printf("ok"); return 0;
}
int main(int argc, char **argv) {
  if (argc > 1 && !strcmp(argv[1], "helper"))
    return helper(argv[2], argc > 3 ? argv[3] : "");
  if (argc < 3) return 2;
  int count = 0, leak = open("/dev/null", O_RDONLY);
  if (argc > 3 && (!strcmp(argv[3], "softlimit") || !strcmp(argv[3], "hardlimit"))) {
    int high = fcntl(leak, F_DUPFD, 256);
    struct rlimit limit;
    if (high < 0 || getrlimit(RLIMIT_NOFILE, &limit) < 0) return 9;
    close(leak); leak = high;
    limit.rlim_cur = 64;
    if (!strcmp(argv[3], "hardlimit")) limit.rlim_max = 64;
    if (setrlimit(RLIMIT_NOFILE, &limit) < 0) return 10;
  }
  int before = fd_count(), child_status;
  char fd_text[32]; snprintf(fd_text, sizeof(fd_text), "%d", leak);
  char *args[] = {argv[0], "helper", argv[1], fd_text, NULL};
  RuntimeCaptureRequest request = {args, argv[2], 4096, 150, NULL, NULL};
  if (argc > 3 && !strcmp(argv[3], "cancel")) {
    request.cancelled = cancel; request.cancel_data = &count;
  }
  if (argc > 3 && !strcmp(argv[3], "eintr")) {
    struct sigaction action;
    struct itimerval timer = {{0, 1000}, {0, 1000}};
    memset(&action, 0, sizeof(action));
    action.sa_handler = interrupt_handler; sigemptyset(&action.sa_mask);
    sigaction(SIGALRM, &action, NULL); setitimer(ITIMER_REAL, &timer, NULL);
  }
  if (argc > 3 && !strcmp(argv[3], "missing")) args[0] = "/not/a/provider";
  int report_fd = -1;
  if (argc > 3 && !strcmp(argv[3], "closedstdio")) {
    report_fd = dup(1); close(0); close(1);
  }
  RuntimeCaptureResult result = RuntimeCaptureRun(&request);
  if (report_fd >= 0) {
    dup2(report_fd, 1); close(report_fd);
    int restored = open("/dev/null", O_RDONLY);
    if (restored != 0) return 8;
  }
  int after = fd_count();
  errno = 0;
  int reaped = waitpid(-1, &child_status, WNOHANG) == -1 && errno == ECHILD;
  printf("%d %zu %d %d %d %d %d\n", result.status, result.length,
         result.error_number, result.wait_status, after - before,
         reaped, (int)interrupted);
  if (result.output) {
    for (size_t i = 0; i < result.length; ++i)
      printf("%02x", (unsigned char)result.output[i]);
  }
  printf("\n"); free(result.output); close(leak); return 0;
}
''')
    binary = tmp_path / "capture"
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), "-std=c99",
                    request.param, "-Wall", "-Wextra", "-Werror", "-Iinclude",
                    str(source), "src/cmd/runtime_capture.c", "-o", str(binary)],
                   check=True)
    return binary


def _capture(driver, mode, cwd, option=None, env=None):
    child = subprocess.run([str(driver), mode, str(cwd), *([option] if option else [])],
                           capture_output=True, text=True, check=True, timeout=3, env=env)
    assert child.stderr == "", "provider stderr escaped the capture policy"
    header, _, body = child.stdout.partition("\n")
    status, length, error, wait, fds, reaped, interrupts = map(int, header.split())
    output = bytes.fromhex(body.strip())
    assert len(output) == length
    assert (fds, reaped) == (0, 1), "captured owner leaked descriptors or child"
    return status, output, error, wait, interrupts


@pytest.mark.parametrize("mode,status,output", [
    ("success", 0, b"ok"), ("empty", 0, b""), ("binary", 0, b"a\0b"),
    ("exit", 1, b""), ("signal", 2, b""), ("hang", 3, b""),
    ("closed", 3, b""), ("partial", 3, b"partial"),
    ("flood", 5, b"x" * 4096), ("exact", 0, b"x" * 4096),
])
def test_capture_outcomes(capture_driver, tmp_path, mode, status, output):
    actual = _capture(capture_driver, mode, tmp_path)
    assert actual[:2] == (status, output)


def test_capture_cancellation_and_interruption(capture_driver, tmp_path):
    assert _capture(capture_driver, "partial", tmp_path, "cancel")[:2] == (4, b"partial")
    interrupted = _capture(capture_driver, "hang", tmp_path, "eintr")
    assert interrupted[0] == 3
    assert interrupted[4] > 0


def test_capture_descriptor_and_cwd_policy(capture_driver, tmp_path):
    assert _capture(capture_driver, "policy", tmp_path)[:2] == (0, os.fsencode(tmp_path))
    assert _capture(capture_driver, "success", tmp_path, "closedstdio")[:2] == (0, b"ok")
    assert _capture(capture_driver, "success", tmp_path, "missing")[0] == 1
    assert _capture(capture_driver, "success", tmp_path / "absent")[0] == 1


@pytest.mark.parametrize("mode", ["descendant", "descendant_exit"])
def test_capture_cleans_descendants_holding_stdout(capture_driver, tmp_path, mode):
    import select
    path = tmp_path / "observer"
    os.mkfifo(path)
    descriptor = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    try:
        env = dict(os.environ, CAPTURE_MONITOR_PATH=str(path))
        result = _capture(capture_driver, mode, tmp_path, env=env)
        assert result[0] == 3
        readable, _, _ = select.select([descriptor], [], [], 2)
        assert readable, "descendant observer did not report a provider exit"
        assert os.read(descriptor, 1) == b"k", "provider descendant survived group cleanup"
    finally:
        os.close(descriptor)


@pytest.mark.parametrize("option", ["softlimit", "hardlimit"])
def test_capture_closes_fds_above_lowered_limits(capture_driver, tmp_path, option):
    assert _capture(capture_driver, "policy", tmp_path, option)[:2] == (0, os.fsencode(tmp_path))
