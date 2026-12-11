# Remote release checkpoint

Status: In Progress. Target release: v2.7.0 (compatible features after v2.0.0).

## Baseline

- Remote checkout: `/workspace/scratch/bca5263b0a9b/ytreenova-revamped`.
- Follow-up branch: `forge/remote-comparison`; no change to the existing release branch.
- Base: `5573a4b7dd259116e4e2fdd43c40da7f7935d3bf`.
- `v2.0.0^{}` and PR #6 head resolve to that exact commit; no difference.
- Main: `a88c008238b9d5446ca3d21d0d78b7276b1226d5`.
- PR #6 open, mergeable but blocked. Main protected. Branch endpoint reports required checks: Guard and code-quality gate, Static analyzer gate, Runtime and security gate, Full pytest gate, Sanitizer gate, Split panel regression gate, analyze, Up To Date With Main. Detailed protection read returns integration HTTP 403.
- Hosted checks observed: pytest, static analyzer, coverage failed; sanitizer running. Existing passes include split panel, file mutation integrity, Fedora build/install, runtime/security, guards, fuzz, CodeQL, freshness and package.
- Initial build blocked by absent curses headers. Unprivileged host has no sudo and no system apt installation access. Debian development libraries extracted into untracked `.remote-deps/root`; test environment created in `.venv`.
- Baseline build passed using local CPPFLAGS include path and LDFLAGS library/rpath paths.
- Baseline terminal tests: `source .venv/bin/activate && pytest -q tests/test_compare_actions.py tests/test_cli_version_flags.py`; **30 passed, 1 failed in 36.51s**. Failure: `test_file_compare_reads_member_of_logged_archive` (cleanup assertion raced the external return prompt; source and payload were correct); unchanged-base replay with explicit return-prompt synchronization passed.

## Comparison inventory and contract

J keeps target selection, opens read-only aligned text comparison by default, returns to the same file, and retains explicitly configured external helpers and logged archive member targets.

- Dispatch: `ctrl_file_ops.c` ACTION_COMPARE_FILE.
- Request/paths: `compare_request.c`, `file_compare.c`, logged archive extraction and temporary cleanup.
- Comparison engine: system diff through fork/exec argument vector; bounded regular-file snapshots, provider capture/time, line counts; explicit binary/limit/provider outcomes.
- Presentation: dedicated comparison module, framed identities, aligned changes, next/previous difference, scroll, orientation, F1, escape/quit, resize; no file/panel selection mutation.
- Configuration: default FILEDIFF; preserve explicit helper placeholders and working directory/return behavior.
- Documentation: authored help, generated projections, configuration template, specification and roadmap status.
- Tests: new integrated PTY contract coverage; existing comparison, return/viewer, help, config/CLI, width and safety/boundary gates. Test unchanged base first, then changed build.

## Remaining release inventory

All remain active until explicit evidence closes them: independent per-pane F7/F8; split identity restoration and transient redraw; copy/move/overwrite/archive parity; gitignore and navigation; contextual help, translation and themes; state ownership/order, keymaps, bounded helpers, rename/sync and package preparation; full hosted Linux matrix, independent review, native BSD/illumos verification; source downloads/checksums, Forge listing and release/changelog verification.

No merge, release, or platform verification is claimed. Preserve protected-branch checks and independent review. Missing target hosts must be reported explicitly.

## Comparison implementation evidence

- RED: new J integrated-view test failed on unchanged baseline (5.51s).
- Built-in text comparison uses `compare_view.c`; `file_compare.c` retains external command, placeholder, cwd and temporary cleanup semantics. Shared argv execution is exposed from the existing runtime launch owner; no shell provider invocation.
- Input snapshots: bounded regular files, 1 MiB and 32768 lines each; archive extraction applies the same byte bound before writing. Provider: diff full context via argv, 5 MiB file-size/capture bound, ten-second deadline, Esc cancellation, wait/reap on every child path.
- Navigation: aligned rows, independent frames, relationship gutter, next/previous difference, vertical/horizontal scrolling, explicit orientation, contextual F1, quit/return and resize.
- First focused comparison run: 43 passed in 50.74s (new plus existing helpers).
- Expanded integration run: 61 passed, one stale-binary profile-template mismatch after generator ran without recompiling. Rebuild and rerun required. No claim of a clean full gate yet.
- Focused guards passed: `make qa-module-boundaries qa-unsafe-apis qa-help-assets qa-profile-template`.
- External-helper regression synchronization now waits for the actual return prompt and restored footer before asserting cleanup. Initial baseline failure did not indicate wrong archive contents.

## Comparison inventory reconciliation

- Dispatch/request: addressed. J retains its prompt/default target and source selection; explicit FILEDIFF commands retain placeholders, cwd/return, tags and archive-member behavior. Uppercase J is preserved through the existing user-command fallback when vi keys are enabled.
- Provider: addressed. Existing runtime argv executor is shared; no shell. Unified metadata is validated against bounded snapshot lines. Snapshots are normalized to absolute paths even for relative TMPDIR. Output file-size limits, capture limits, deadline/cancel, EINTR retry and reaping are exercised. Special files and unreadable/binary/oversized inputs fail explicitly.
- Rendering/navigation: addressed. Independent frames, stable source/member identities, alignment gutter, focused row, difference jumps, viewer/vi scrolling, resize, side-by-side/stacked orientation and narrow-terminal outcomes. Full paths and Unicode text can scroll horizontally. All four footer families remain visible at 48 columns.
- Shared resources: addressed. Runtime probe proved stdscr background/attribute leakage before the fix and exact restoration after it. Provider restores the incoming input delay. Archive comparison and provider paths clean temporary files.
- Documentation/configuration: addressed for this surface. Authored English/German help, generated help/man/usage, profile template, German catalog and regenerated gettext inventory included. Semantic roles route comparison through existing theme ownership.
- Directory/tree comparison: intentionally unchanged; existing tests pass and no result/tag semantics were redesigned.
- Dual preview/split state: deferred to the next distinct owner-boundary wave; comparison does not claim to implement dual inspection.
- Focused build/PTY evidence: clean build passed; comparison/help/width/CLI set **83 passed in 171.34s**. Staged install and comparison/helper/CLI/i18n/theme set **63 passed in 68.20s**. Review regression set **5 passed**, later exact theme restoration/EINTR/vi set **3 passed**. Comparison/helper/vi/i18n set **58 passed in 70.03s**. Relative-TMPDIR argv regression failed before normalization and passed afterward.
- Structural evidence: `make qa-code-quality` passed; focused cppcheck reports no style/warning/error findings on comparison/launch/user-command seams (tool branch-limit/unmatched-suppression information is recorded separately, no suppressions added).
- Independent code audit: passed after fixing interrupted wait, vi navigation/entry, narrow footer, theme/localization and exact shared-screen restoration; reviewer independently ran the targeted tests.
- Remaining gates: complete suite and hosted matrix after baseline CI repairs, sanitizer/Valgrind release checks, native BSD/illumos hosts and protected-branch maintainer approval. No publication or platform-testing claim.

## Existing CI failures to repair next

Hosted full pytest and coverage on the exact base fail the same two AppState tests (1416 passed). Local replay reproduced both failures: startup required-transition table places swap at the opposite end from the canonical registry; the isolated split boundary probe omits both dispatch-surface and key-action validators needed by shipped swap support. Static cppcheck reports the existing non-const directory pointer at `FileInfoHandleDirAction`. These are pre-existing defects, not failures introduced by comparison. Preserve enforcement and expand the fail-closed probe rather than suppressing it.

Final comparison check: **55 passed in 69.37s**; final staged theme/path/localization/CLI checks: **9 passed in 2.61s**. These supplement the broader checks above.

## Baseline CI repair inventory

Comparison commit: `6dfb671b3742d732ab78560826934f329f2d52aa` on `forge/remote-comparison`.

- Startup table owner: `src/core/main.c`, `kAppStateRequiredTransitionIds`; preserve all IDs and match canonical transition order.
- Isolated boundary probe: `test_split_transition_helpers_fail_closed_on_invalid_appstate_boundary` in `tests/test_appstate_contract_guard.py`; supply the shipped swap validators without weakening invalid-boundary assertions. Reconcile test-contract inventory if source line locations move.
- Const seam: `FileInfoHandleDirAction` in `fileinfo_band.c` and `ytnova_ui.h`; callers pass mutable directories, implementation and downstream renderers only read them.
- RED: both AppState cases fail locally before edits in 2.19s; hosted exact-base pytest/coverage logs confirm the same failures. Focused CPPcheck base failure identifies the const seam.
- Validation: both reproducers, AppState guard suite/quality, file-info runtime tests, clean build and full suite after changes. No change to branch protection or check policies.

Baseline repair focused results: clean build passed; AppState/resilience/file-dispatch/UI family **770 passed in 21.78s**. Independent audit passed and independently replayed both original AppState failures to green. Full 1448-case run remains active; its filesystem-copy progress test also fails on the untouched base (spinner/render throttling synchronization race). A deterministic test-clock repair is being prepared separately; no product throttle change is planned. Debian CPPcheck 2.17 emits additional pre-existing/fallback-style diagnostics; validation is being matched to hosted Ubuntu CPPcheck 2.13 without changing gate flags or suppressions.

Dual-preview implementation is isolated in `/workspace/scratch/bca5263b0a9b/ytreenova-preview`, branch `forge/remote-dual-preview`, while these gates retain an unchanged source snapshot. Its first entry-order PTY regression failed as expected on the release base: only one file preview is displayed. Root checkout does not include the next wave's intentionally red test.

## Deterministic progress-test repair

Baseline repair commit: `bd8df192aa97d799e8ee6fc3d9655d91cf2d3198`. Initial complete run: **1447 passed, one failed in 875.23s**. The sole failure, `test_filesystem_copy_promotes_to_live_determinate_progress`, also failed against the untouched release binary, so it is pre-existing.

Inventory: `tests/archive_progress_gate.c` destination-write gate and opt-in child clock; the filesystem progress case and new clock-token contract in `tests/test_archive_ui.py`; default-off archive preflight/rewrite/move consumers; line-only resilience inventory. No product source, progress threshold, assertion policy, or suppression changes.

The gate pauses after writing but before the progress callback. Fast batches can finish below the 0.1-second render interval, and waiting at the blocked gate cannot repaint. A four-glyph spinner can also alias across uncontrolled paints. The shim now freezes an explicitly enabled MONOTONIC clock only after arming. Ordinary tokens keep time fixed; final P/R batch tokens advance 1.1/0.2 seconds before the callback. Thus each observed frame has exactly one eligible paint at the intended completed-byte count. Other clocks and default-off consumers delegate to the real clock.

RED: new clock-token contract failed against the old shim; existing filesystem progress failure reproduced on exact base. GREEN: clock, filesystem progress and all focused default-off archive consumers **7 passed in 10.89s**. Independent reviewer passed clock/filesystem cases **2 passed in 0.88s**, with no findings. All original percentage, bar, timing/rate, spinner and footer assertions remain. A final full suite is required on this test snapshot.

## Matched static-analysis reconciliation

Progress clock commit: `9a5fba559153014946dad7d80af6d03125564ad4`. The first exact Ubuntu CPPcheck 2.13 whole-tree run found only the new comparison theme helper's non-const context. Both read-only rendering helpers are now const-correct; their caller remains mutable for input and redraw. Rebuild produced the identical executable SHA256 `76c82c0fd052a35dbbe757f99048aaad4abefb3727ddfb931a88d35907d9329a`. Theme/localization tests **2 passed in 1.46s**. Scoped all-configuration analysis has no source findings, but exits for an unmatched global informational suppression that applies elsewhere in the tree; the exact full gate must be rerun without changing its flags/suppressions.

A fresh complete **1449-case** pytest run is active on the clock-fixed source snapshot. No preview changes are in this checkout.

## Controlled viewport regression setup

- Full rerun after deterministic transfer-clock repair: **1447 passed, two failed in 875.01s**. Both remaining failures were viewport test setup/synchronization, not a clean release gate.
- `test_enter_repo_src_preserves_tree_viewport_anchor` depended on traversing the live workspace with a fixed maximum key count. Extra isolated worktrees made the target unreachable within that setup budget. Both viewport cases now use a private repository-shaped fixture with thirty preceding directories, preserving the scrolling challenge.
- `test_enter_repo_src_cmd_preserves_tree_viewport_anchor` sent Escape before file mode was ready. `HandleSwitchWindow` deliberately flushes queued tree input. The original failure also reproduced against unchanged release-base binary (one failed in 12.73s, `/tmp/ytnova-viewport-base-replay.log`). The test now prelogs cmd, waits for CURRENT FILE and fixture identity, then waits for CURRENT DIR after Escape.
- Scan readiness uses the existing semantic tree parser and unread-node slash. It does not demand newly logged children become visible: that would contradict the viewport-origin invariant. Original selection/viewport assertions remain.
- Focused final run: **two passed in 35.11s**, `/tmp/ytnova-viewport-semantic.log`. Inventory regeneration retained all **1342** classified records unchanged except location/IDs; no new suppressions or dispositions.
- These are test-only repairs. The complete suite must run again after the pending dual-preview integration.

## File/archive integrity and explicit transfer outcomes

- Baseline integrity gate on follow-up source: `make qa-fileops-integrity`, **43 passed in 45.96s**. This did not cover all requested conflict decisions.
- Independent audit discovered and reproduced a source-loss bug: archive-to-disk Move, existing destination, answer No. The source archive became empty while destination bytes stayed unchanged. The terminal regression failed at endpoint hashes in **1.39s** on the pre-fix binary. An orderly quit/EOF barrier ensures assertions follow completion.
- `CopyFileWithOutcome` now owns a named `CopyRequest` and reports applied, skipped, aborted or failed. Existing `CopyFile` callers retain their successful-skip return contract through a small adapter. Move's copy/delete owner deletes only after applied; all other outcomes retain the source. Tagged move publishes the actual live source/destination pointer, including skip/abort/failure, rather than allowing the walker to remove an unchanged source from its derived list.
- Source review is independent; the regression matrix covers archive No/Quit/Escape, disk tagged mixed skip/apply, abort-first, escape-first, deterministic rename-failure and repeated selection probes. Unchanged base: **one failed, six passed in 9.82s**; only the archive-No case is claimed as red/green proof, the others are compatibility coverage.
- Initial focused integrity/tagged-overwrite/owner run: **11 passed in 20.91s**. Request-owner refactor plus frame/owner checks: **57 passed in 4.46s**. Final outcome matrix plus complete AppState contract family: **763 passed in 27.67s** (`/tmp/ytnova-transfer-outcome-owner.log`). `make qa-code-quality` passed with no new exceptions/suppressions. All 1342 resilience records retain identical non-location metadata.
- Tested executable SHA256 before preview integration: `0d38b21a55ce269dfa81c6051e82b67da784a0590a4e5305e229fbfe7edc879f`.
- Separate confirmed gaps remain: archive file destinations bypass the shared overwrite prompt; tagged archive Move is advertised but blocked by dispatch. Current archive-destination prompt tests are parked in `/tmp/ytnova-archive-collision-red.patch`; compare-prompt test is parked in `/tmp/ytnova-test-conflict-compare.py`. They are future-wave evidence, not skipped tests or completed features. Directory archive collision behavior is a separate source-preserving path.
- Current-volume relog identity loss is separately reproduced; its regression is `/tmp/ytnova-relog-red.patch` and implementation proceeds in the next state-owner wave. No general stale-generation guard is loosened by this outcome fix.
