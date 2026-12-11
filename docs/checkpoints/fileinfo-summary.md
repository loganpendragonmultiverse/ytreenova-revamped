# FileInfo summary preparation

Status: In Progress.

Branch: `forge/captured-provider`, isolated worktree `ytreenova-captured`.
Provider foundation: `bb2c61234bbc872407075a3ba8762d0e1c1b4040`.
Reviewed parent bases were merged normally, preserving the foundation commit:
`41af61b` through merge `a0c1e20`, then `18a2490` through merge
`951a352cf619734da40568714baf035524918a34`. The implementation commit containing
this checkpoint is the exact review candidate. No root checkout edit, push, PR,
release or external correspondence was performed.

## Contract and inventory

FileInfo `8` first paints the existing basic summary, then prepares optional
file-type descriptions through a dedicated idle metadata event. Rendering only
reads published derived cache entries. Preparation shares an absolute two-second
provider budget across visible panes, alternates their work and assigns each
remaining query a share of the remaining budget. Missing, failed, timed-out,
cancelled, empty or oversized helper output retains basic summaries without a
modal error or an idle retry loop. Explicit `8` or F5 can retry a failed cohort.

- `src/ui/fileinfo_summary.c` and its header own preparation, read-only lookup,
  typed outcomes and resource release. Each pane owns a bounded cache of up to
  256 projected rows. Each query captures at most 4096 output bytes. Paths,
  source volume identity/generation, mode, inode/device, size, and nanosecond
  modification/change times identify entries. There are no saved model pointers
  in cache entries. Request publication separately validates the captured panel
  generation, enabled mode, pane volume generation and actual source stat.
  Cursor-only changes can reuse matching content without rewriting generations.
- Every Global/all-volumes row resolves its actual owning volume by its tree
  root. The active volume does not determine a row's eligibility. Archive
  members never run the disk `file` helper. Disk queries use the existing
  `file -b -- path` argument contract directly, without a shell.
- `render_file.c` no longer constructs or launches a file-type command. Its
  summary lookup is read-only; the existing fallback formatting is retained.
  Rich snippet I/O, Git parsing and preview preparation are outside this unit.
- `GetEventOrKey` only schedules the named internal metadata opportunity token.
  The existing resize/shutdown checks and initial curses queue drain run first.
  A zero-time select must find neither watcher nor stdin work ready before the
  token is emitted. Existing watcher-before-stdin ordering inside select is
  retained. Controller `unput_char` branches do not call this scheduler, so
  queued controller actions still run first.
- The tree and file controllers intercept the token before custom commands or
  action decoding. They call the dedicated owner and redraw only when published
  descriptions changed. No helper executes inside the input owner, cancellation
  callback, file-list builder, DisplayFileWindow or RefreshView.
- Cancellation polls readiness, resize/shutdown flags and existing internal
  pending-input fields without reading, unreading, decoding or dispatching any
  key. Protocol tokens and status-message consumption remain with their existing
  owners. The captured-provider foundation terminates the helper group and reaps
  the direct child. Allocation/clock failures latch basic fallback rather than
  continuously scheduling another metadata event.

## Resource and state ownership

The panel structure has no whole-structure copy in production and no
`CopyPanelState` symbol. `DonatePanelState` commits individual fields and copies
only its existing per-volume file-state list; it never copies the cache pointer.
The destination retains its independent content cache only when entry identity
still matches. Position swaps exchange panel pointers, so cache resources move
with their actual pane identity. No restore snapshot was extended.

Split reseeding/closing calls `FreeFileEntryList`, which is also used by paint;
cache mutation was deliberately not added there. The dedicated idle event drops
hidden/disabled caches. Retargeted or empty cohorts replace/release their old
resources through the same owner. Volume release cannot leave a dangling cache
model pointer because entries contain only value keys. Summary mode resets and
F5 explicitly invalidate through a separate registered cache-release surface.
The existing UI quit hook releases both caches before `Volume_FreeAll`. Init
failure paths occur before cache allocation.

The new owner field, preparation and invalidation surfaces, transition, event
class, invariant, sequence and diff harness are registered in JSON and the C
runtime mirror, including the startup required-ID lists. Their write set is only
`panel.fileinfo_summary_cache`, covering the pointer and allocation-failure
latch. Panel selection, viewport, focus, restore state and canonical panel/volume
generations are excluded. Existing panel/volume generation domains cover this
read-only metadata transition without advancing for it. No blanket navigation
write set was expanded.

## Red and verification evidence

The initial runtime regression reproduced **four helper launches for two visible
files before navigation**. After implementation, those identities are queried
once and repaint, cursor movement and resize do not launch another helper.

All tests ran with host permissions and the parent checkout's `.venv` activated.
C probes used:

```sh
CPATH=/workspace/scratch/bca5263b0a9b/ytreenova-revamped/.remote-deps/root/usr/include
LIBRARY_PATH=/workspace/scratch/bca5263b0a9b/ytreenova-revamped/.remote-deps/root/usr/lib/x86_64-linux-gnu
```

Clean build passed:

```sh
make clean
make -j4 CPPFLAGS=-I/workspace/scratch/bca5263b0a9b/ytreenova-revamped/.remote-deps/root/usr/include LDFLAGS=-L/workspace/scratch/bca5263b0a9b/ytreenova-revamped/.remote-deps/root/usr/lib/x86_64-linux-gnu
```

Complete affected matrix:

```sh
pytest -q tests/test_fileinfo_summary_cache.py tests/test_appstate_contract_guard.py tests/test_security_shell_paths.py tests/test_shift_f8_fallback.py tests/test_stats_panel.py tests/test_file_projection_purity.py
```

**829 passed in 80.91s.** This included thirteen new summary cases. A final
additional ownership/write-set probe verifies separate pane allocations, exact
cache-only state differences, generation neutrality, actual position swapping
and cleanup. After that probe and a nonfunctional include-banner placement
cleanup, the final focused command was:

```sh
pytest -q tests/test_fileinfo_summary_cache.py tests/test_runtime_capture.py
```

**47 passed in 19.67s:** fourteen summary cases plus thirty-three provider
lifecycle cases. Final `make qa-code-quality` and `git diff --check` passed.
The summary cases exercise the actual application entry point for queued-action
priority, key-preserving cancellation, refresh retry, resize, pane swap/close,
a six-hung-provider shared budget, stat-change rejection, empty/error/long/flood
fallback, viewport enrichment without selection movement and watcher priority.
The Global-source-kind and resource/write-set cases use direct C runtime probes.

No test time budget, warning suppression, skip or classification was added.
Adding the required event-class fixture mapping shifted existing test locations;
1137 resilience records had only their ID/location updated using unchanged
path/symbol/pattern/evidence signatures. Dispositions, reasons, owners and removal
conditions were preserved. The reviewed input base's unrelated fixes were merged
normally rather than duplicated in this implementation.

## Investigation reconciliation

- Early registry readiness checks correctly blocked startup until the new
  required IDs and the defined optional sequence-precondition contract matched
  the runtime mirror. Those checks remain strict.
- One wider test run omitted the remote header environment and produced missing
  `curses.h` probe failures. Restoring CPATH/LIBRARY_PATH produced the passing
  complete matrix above; no probe was suppressed.
- Opening F8 creates a new source-volume generation in this baseline. The exact
  setup count is six queries: two initial generation-zero descriptions, two
  generation-one descriptions for the original pane and two for its new peer.
  A proposed lower-bound assertion was rejected by automatic review and never
  executed. It was not retried. The final test retains exact counts and distinct
  provider-stage labels to verify that existing cached contents swap and close
  without new queries.
- A dense viewport initially appeared to select `item20.txt` instead of
  `item39.txt`. The same symptom reproduced on the parent binary; a terminal
  snapshot showed the unsegmented stats helper matched an adjacent file-list
  filename. Parsing the stats pane boundary returned `item39.txt`. The final
  test retains exact End/Home identity assertions with the correct semantic
  stats parser; no navigation implementation changed.

Independent review of this exact implementation commit remains required before
integration. Full repository pytest, whole-tree static analysis, staged install,
hosted CI and native execution of this new module remain parent-coordinated
gates. Native verification of earlier input changes does not verify this new
cache owner. The F7 external-helper pipeline is a separate required follow-on;
this checkpoint does not claim it implemented or claim a complete release.

## Failure-latch audit correction

Independent review reproduced an idle-event loop when a valid cache was followed
by a source-generation change and allocation failure. The old cache still
requested preparation before the failure latch could stop it. Early clock
failure had the same defect. The unchanged independent allocation probe aborted
at its readiness assertion, and deterministic allocation/clock regressions both
failed before implementation (**two failed in 0.94s**).

Preparation now retires an invalid cohort before attempting admission. Retirement
preserves an existing pane failure latch, and latched panes are not implicitly
retried by another pane's request. Disabled-pane cleanup still runs, and explicit
summary mode/F5 invalidation clears the targeted latch for retry. Allocation
failure also returns the typed error outcome. Clock failure is handled before
candidate allocation. Valid old content can remain available during a failed
admission; invalid-generation resources cannot keep scheduling idle work.

The direct runtime probe verifies both failure modes, retirement of invalid
resources, no further pending event, targeted explicit retry and hidden-pane
cleanup even while the clock remains unavailable. Both new regressions and the
unchanged independent probe passed after correction. The complete summary and
AppState contract cluster passed **772 tests in 31.75s**. Incremental build,
`make qa-code-quality` and `git diff --check` passed.

The cancellation sequence wording now distinguishes untargeted caches from both
panes explicitly included in a preparation request. Obsolete provider text is
discarded; a still-valid targeted cohort may record basic fallback. This does
not grant selection or generation authority. Independent re-review of the
amended implementation commit remains required before integration.
