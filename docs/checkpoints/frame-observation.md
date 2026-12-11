# Committed terminal frame observation

Status: In Progress; focused implementation verified, pending coordinating review/integration.

Base: d03824112d25167edcab3e5085f7c0ad61f7da2d.
Branch: forge/remote-frame-observation.
Workspace: /workspace/scratch/bca5263b0a9b/ytreenova-frame-tests.

## Scope and inventory

The split-state handoff requires transient-frame identity checks. The existing
PTY harness drains output to its latest screen and cannot retain intermediate
committed states. This change adds optional, bounded observation without changing
product code, input behavior, or ordinary harness defaults.

- `tests/tui_harness.py`: opt-in frame token/limit, marker parser, immutable
  snapshots, explicit overflow, existing output and keyboard-probe paths.
- `tests/terminal_frame_trace.c`: test-only preload tracer for successful public
  `doupdate` and `wrefresh` calls. A nesting guard prevents duplicate markers.
- `tests/test_terminal_frames.py`: marker fragmentation/batching, partial escape
  state, bounded pending suffix, overflow, disabled behavior, keyboard negotiation,
  and real terminal commits. Add a small mkdir identity check only if supported
  by observed base behavior.
- Compatibility: `wait_for_exit`, default constructor callers, existing harness
  and terminal-input tests. Preserve comparison and progress-clock contracts.
- No runtime `src/` or `include/` changes, no push, no merge or release action.

## Observation contract

A private per-test OSC token emitted after a successful traced flush delimits a
committed snapshot. Partial terminal escape sequences and partial marker bytes
alone never create a frame. Input negotiation receives the original output bytes.
Capture retains a configured maximum number of immutable snapshots; exceeding it
raises an explicit exception rather than discarding frames. Pending transport
storage retains only a possible marker suffix.

This observes successful public ncurses flush calls, not human display timing,
individual terminal writes, or kernel repaint timing. Direct terminal writes
outside these flushes do not create observed frames. This unit does not close the
whole selection/scroll/tag/filter/focus matrix or native-platform verification.

## Evidence

- RED: missing parser API failed in 0.04s before implementation.
- Parser cases: 40 passed in 0.15s, covering every marker split position,
  multiple markers, fragmented terminal escapes, false prefixes, bounded pending
  storage and explicit overflow.
- Initial full frame/harness group: 55 passed in 2.95s, including successful
  real curses flushes, nested flush deduplication, failed-flush exclusion,
  default-off operation, input negotiation and the small split-mkdir check.
- RED: startup capture overflow left its owned child open (0.06s). Constructor
  error cleanup now closes the child before rethrowing; final frame/harness
  group: 56 passed in 2.95s.
- Final frame/harness plus resilience-guard validation: **64 passed in 3.81s**.
  `git diff --check` passed.
- Existing terminal-input protocol plus the two related mkdir regressions:
  18 passed in 15.81s.
- Isolated `make -j2` passed with workspace-local CPPFLAGS include path and
  LDFLAGS library/rpath paths. Product sources were not edited.
- Tracer compiles with `-std=c99 -Wall -Wextra -Werror -shared -fPIC`.
- Focused module-boundary, unsafe-API and test-contract guards passed. Resilience
  inventory regeneration changes only locations/IDs; all 1342 records retain
  every other field, and top-level metadata is unchanged.

Commands run from this worktree:

```sh
make -j2 CPPFLAGS="-I$PWD/.remote-deps/root/usr/include" \
  LDFLAGS="-L$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu -Wl,-rpath,$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu"
source .venv/bin/activate
export C_INCLUDE_PATH="$PWD/.remote-deps/root/usr/include"
export LIBRARY_PATH="$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu"
export CC="cc -Wl,-rpath,$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu"
pytest -q tests/test_terminal_frames.py tests/test_tui_harness_contract.py
pytest -q tests/test_terminal_input_protocol.py \
  tests/test_panel_isolation.py::test_bug_same_volume_home_mkdir_keeps_inactive_source_dir \
  tests/test_panel_isolation.py::test_bug2_copy_cancel_then_destination_mkdir_keeps_source_anchor
make qa-test-contract-resilience qa-unsafe-apis qa-module-boundaries
```

## Reconciliation and limits

All inventoried infrastructure paths are addressed. Optional capture uses a
per-test ASCII token (at most 64 characters), defaults to 256 retained snapshots,
raises `FrameCaptureOverflow` at exhaustion, and retains at most a marker-length
suffix between reads. Snapshots remain immutable after later terminal updates.
The existing output paths, including `wait_for_exit`, pass raw chunks through
keyboard negotiation before marker parsing.

The small mkdir case observed the inactive source filename throughout every
traced flush from prompt acceptance to the settled directory projection. It
re-enters file mode explicitly before checking the final source copy identity.
An initial stronger assumption that Tab immediately restored file focus was
false on this base: that sequence returned to source tree focus. This unit does
not modify or claim closure of that focus behavior, tags, filters, scroll,
relog/release, or the entire split-state matrix.

No new skips, xfails, policy suppressions or contract exceptions were added.
Full QA, hosted checks, sanitizer/platform testing and integration remain with
the coordinating agent; they were not run for this isolated test-only unit.

## Structural gate follow-up

The complete clean-code gate rejected the new session-scoped tracer fixture. It
now compiles into each requesting test's private temporary directory with
function scope. No exception or suppression was added. The frame tests plus the
transfer reproducer and payload-owner guard passed **57 tests in 4.46s**; the
complete `make qa-code-quality` gate passed afterward. Product code and the
committed-frame observer contract are unchanged by this fixture correction.
