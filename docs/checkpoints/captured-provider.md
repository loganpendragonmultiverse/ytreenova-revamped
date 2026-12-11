# Captured-provider lifecycle

Status: In Progress.

Baseline: `5109bb72466fa123d534ef4d00c9432f41bbbd50`, isolated branch `forge/captured-provider`. This checkpoint accompanies the implementation commit; use that commit's exact SHA for integration and independent review.

Contract: captured helper queries have explicit arguments, working directory, descriptor policy, output cap, monotonic deadline, cancellation, typed outcomes and owned partial output. Their direct child is reaped and their private process group is terminated on every completion path. Interactive commands and detached applications retain their existing execution contract.

## Inventory and ownership

- `src/cmd/runtime_capture.c` and `include/ytnova_runtime_capture.h` own the bounded lifecycle. Arguments and working directory are borrowed during the call; result output is caller-owned even after a failed query. Binary output is length-delimited and has an additional terminator. Standard input and error use the null device, standard output uses a nonblocking pipe, and other inherited descriptors are closed before execution. Internal descriptors stay above standard I/O even when the caller closed it.
- Child and parent establish a private process group. Parent verification fails closed. `waitid` with `WNOWAIT` retains child identity until group termination, followed by an EINTR-safe `waitpid`; EOF with a live child and a descendant retaining stdout still honor the deadline and cancellation. Descendants must remain in the provider group; deliberately daemonizing providers are outside this captured-helper contract. Orphan reaping belongs to the host's init process, without changing the application's global child-reaper policy.
- `src/cmd/runtime_launch.c` retains the explicit shell-template compatibility adapter. It invokes the captured owner with `/bin/sh -c`, without guessing an argument vector from a shell template. Metadata defaults are named centrally: two seconds and one MiB. The old unbounded read/reallocation/wait implementation is removed. The adapter continues to return success only for zero exit and to discard partial output on failure.
- Existing callers are `render_file.c` file-type summary and `fileinfo_git.c` Git status. Git refresh already belongs to FileInfo action `9`; Git rendering reads its cache. File-type summary still calls its helper during paint. Removing that process launch from paint and preparing an immutable summary cache is the next owner-boundary change; this checkpoint does not claim projection purity or cancellation at the TUI input layer.
- Existing interactive shell, writer, detached `F9`, comparison provider, archive, selection, preview and pane state owners are unchanged. No AppState transition or write set changes, generated assets, compatibility registry changes, allowlists, skips, warning suppressions or time-budget increases were needed.

## Verification

All tests ran from this worktree with the parent checkout's `.venv` activated and host permissions. Builds used:

```sh
make clean
make -j4 CPPFLAGS=-I/workspace/scratch/bca5263b0a9b/ytreenova-revamped/.remote-deps/root/usr/include LDFLAGS=-L/workspace/scratch/bca5263b0a9b/ytreenova-revamped/.remote-deps/root/usr/lib/x86_64-linux-gnu
```

The strict red test was `pytest -q tests/test_runtime_capture.py::test_legacy_capture_has_a_deadline`: original code exceeded four seconds, and the test killed its isolated process group. Before this behavioral red, the first compilation attempt identified missing host header search paths; it was rerun with the dependency include path, without implementation changes.

Final focused command, with the same dependency directory in `CPATH`:

```sh
pytest -q tests/test_runtime_capture.py tests/test_security_shell_paths.py tests/test_stats_panel.py::test_summary_fileinfo_overlay_uses_file_command_output tests/test_stats_panel.py::test_tree_focus_git_view_uses_single_column_overlay_rows tests/test_f2_vols.py::test_f9_applications_menu_launches_entries_and_returns_without_pause
```

Result: **25 passed in 10.71s**. The fifteen new runtime cases cover success, empty and binary output, nonzero and signalled exit, hang, closed stdout with a live child, partial output, flood and exact-cap boundaries, cancellation, timer-induced EINTR, descriptor closure, null input/error, working directory, missing executable, closed standard descriptors, direct-child reap and private-group cleanup. Descendant tests use portable FIFO/select notifications from an out-of-group observer that waits for the in-group descendant's actual SIGKILL exit. They do not depend on Linux process files or pidfds and introduce no fixed sleeps. The FileInfo summary/Git and detached F9 cases exercise the actual `build/ytnova` entry point.

Clean build and final incremental build passed. `make qa-code-quality` passed. Strict POSIX compilation passed:

```sh
cc -std=c99 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -Iinclude -c src/cmd/runtime_capture.c -o /tmp/ytnova-runtime-capture-posix.o
```

Linux GNU builds can use `close_range`; the Linux fallback snapshots the actual descriptor table before closing it. Supported native BSD and illumos backends use `closefrom`; no guessed descriptor ceiling remains. Standalone module, unsafe API, comment, compatibility, clean-code and test-contract guards passed. The test-contract scanner initially interpreted a report parser variable called `lines` as a terminal grid; parsing was changed to header/body partitioning, which reflects the actual wire format. No scanner classification was changed. `git diff --check` passed.

Independent review is required before integration. Full pytest, whole-tree static analysis, staged install, hosted CI and native BSD/illumos execution remain parent-coordinated gates. This worker has not run those broader gates or published anything. Strict POSIX compilation on Linux is not native platform verification. The F7 external helper pipeline, summary cache preparation and user-input cancellation wiring remain distinct follow-on work.

## Descriptor isolation audit correction

Independent review of the original implementation reproduced a descriptor leak in its strict-POSIX fallback: an already-open descriptor can remain above both a subsequently lowered soft limit and a subsequently lowered hard limit. The old `sysconf` ceiling was therefore not a valid descriptor-ownership boundary.

The added regression opened a descriptor at or above 256, lowered the soft limit to 64 and separately lowered both limits to 64, and executed a real captured helper that checked inheritance. Before the correction, the strict-POSIX variants failed and the GNU variants passed: **two failed, two passed**. The independent auditor's exact probe reported the leaked descriptor.

The fallback now collects the complete actual Linux descriptor table through `/proc/self/fd` before closing any descriptor. Decimal parsing checks the complete value and integer range. The vector is bounded to 65536 descriptors with overflow checks; collection, parsing, allocation or close failures prevent helper execution. The directory handle remains open until the complete snapshot exists. Native `closefrom` calls use verified platform return types; unknown backends fail closed. Child process-group establishment still precedes all potentially long setup work, so parent cancellation and the deadline cover descriptor preparation too. No soft/hard limit is used to guess the maximum open descriptor.

Native API declarations were checked against the upstream [FreeBSD header](https://raw.githubusercontent.com/freebsd/freebsd-src/main/include/unistd.h), [OpenBSD header](https://raw.githubusercontent.com/openbsd/src/master/include/unistd.h), [NetBSD header](https://raw.githubusercontent.com/NetBSD/src/trunk/include/unistd.h) and [illumos header](https://raw.githubusercontent.com/illumos/illumos-gate/master/usr/src/head/stdlib.h). FreeBSD and illumos return void; OpenBSD and NetBSD return an integer and require EINTR/error handling. Platform-specific feature visibility is requested only within this implementation unit. Header verification does not replace native compilation or execution.

After correction, the unchanged independent probe reported `status=0 output=closed openmax=64`. Every lifecycle case now runs in GNU and strict-POSIX builds, including descriptor closure after lowering either limit. The complete focused command above passed **43 tests in 13.66s**, including the actual final application binary's FileInfo and F9 paths. Final incremental build, strict-POSIX compile, `make qa-code-quality` and `git diff --check` passed. The correction requires independent re-review of its amended commit before integration; broader gates and follow-on owner work remain unchanged.


## Child-only descriptor setup portability

Base: `1749c7991035263ac6dbe8774ac6bfb0cec2d4e9`, isolated branch `forge/capture-ports-static`. The only caller of `CaptureCloseInherited` is `CaptureChild`, after child process-group establishment and stdio setup. Its previous integer result was immediately converted to `_exit(127)` on failure. No other caller observed its errno or return value.

Exact cppcheck 2.13.0 (`--enable=all --inconclusive --force --std=c99 -I include --error-exitcode=1 --suppressions-list=.cppcheck-suppressions.txt`) reproduced `constVariablePointer` for the read-only directory entry and `knownConditionTrueFalse` for the descriptor-setup return across unknown and native void-closefrom configurations. The entry pointer is now const. The child-only close owner now terminates directly with status 127 on the same setup failures, including snapshot/close errors, integer closefrom errors and unsupported platforms. Linux fast-path/fallback and native closefrom behavior are otherwise unchanged; process-group ownership, cancellation, deadlines, interactive commands and detached applications are unchanged.

The identical focused static check on `src/cmd/runtime_capture.c` reports neither source diagnostic across all forced configurations. Its process exit remains 1 solely because the existing repository suppression list has an unmatched `checkLevelNormal` entry in this focused invocation; no suppression or check flags were changed. Logs: `/tmp/ytnova-capture-ports-red.log` and `/tmp/ytnova-capture-ports-green.log`.

`pytest -q tests/test_runtime_capture.py` passed **33 tests in 7.58s**, covering GNU and strict-POSIX capture lifecycles. Required clean application build, standalone strict-POSIX `-Wall -Wextra -Werror` compilation, `make qa-code-quality`, and `git diff --check` passed. Build warnings in other owners remain present in this older base. An exact whole-tree cppcheck run was already started at `/tmp/ytnova-capture-ports-whole-cppcheck.log`; root confirmed this base retains four independently corrected unrelated findings and owns verification of the final composition. This unit does not claim a whole-tree pass, native execution, hosted CI, staged installation or publication. Independent review is required before integration.
