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

## Dual preview integration and transfer audit

- Dual-preview feature c7b0f411f46ad5582e6e04d55daac0af3d7b3abb integrated as **7c9b10d**. Worker final broad suite: **840 passed in 124.41s**; independent local audit passed. Scope and bounded-helper residuals are recorded in `dual-preview.md`.
- Root combined comparison/preview/projection/F7/frame/viewport/outcome checks passed **115 tests in 102.77s**, structural gate passed. This run preceded the transfer implementation rollback below; it is not final release evidence.
- Initial file/archive integrity gate passed **43 cases in 45.96s**, but independent additional tests exposed missing coverage: archive-to-disk Move No deletes the original member, and archive file destinations replace existing members without a shared conflict decision. Tagged archive Move is also blocked by dispatch despite the footer hint.
- Initial explicit-outcome implementation 87e5061 passed its seven-case matrix and 763 owner tests. A ninth independent case then caught collateral display behavior: after applying the first tagged move, its destination entry remained in the local source list while the next conflict waited. Baseline passed in **1.04s**; the attempted implementation failed in **0.62s**. The audit gate reopened.
- Per the repository clean-slate policy, the entire invalid implementation unit was reverted as **d60e8d2**, preserving preview, frame, viewport and comparison commits. A fresh-context implementation agent owns the corrected source-preservation wave from this safe base. The exact nine-case test file is retained in `/workspace/scratch/bca5263b0a9b/ytreenova-transfer-tests/tests/test_transfer_outcomes.py`; no failing cases are suppressed.
- Corrected wave must retain the original walker entry for skipped/aborted/failed operations and preserve baseline NULL-removal/final-rebuild behavior for applied moves. Source deletion requires explicit applied outcome; the legacy CopyFile successful-skip return contract remains compatible.
- Current-volume relog stable-identity implementation proceeds independently on the preview branch, including both pane snapshots, tags, filters, focus and fallback/frame checks. Root archive-destination conflict work is isolated on `forge/remote-archive-conflicts` from d60e8d2. Neither wave is complete at this checkpoint.
- Publication still has no working write route: Git transport lacks credentials; connected GitHub tree creation returned 403 Resource not accessible by integration. No task branch, PR, tag or release has been published. Protected checks/review and native BSD/illumos hosts remain required gates.

## Frozen integrated wave and full-suite remediation

- Frozen source **15fc359c7866fd1e4291166cfe8952f47776dfac**, executable SHA256 `0a2b607458ef1d7604891d75b6d45c5475faf28eafc12cbef6fa458153611fb5`: full pytest **1527 passed, four failed in 899.28s**. The unchanged whole-tree Ubuntu cppcheck 2.13 gate passed with exit zero.
- Two failures were source-security checks still pointing at the former preview cache owner. Test-only commit **cfd6b3cdcca8b4bed29f2b4787d156196ea52363** checks the actual pane-owned cache, both-pane refresh/quit cleanup, comparison temporaries and production-wide unsafe creation patterns. **18 passed in 16.80s**; seven in-memory unsafe/cleanup mutations were rejected. No C, allowance, baseline or suppression changes.
- `test_path_copy` waited only for destination existence. The copy owner opens/truncates the output before writing, so existence cannot establish payload completion. It now waits for the original exact payload before retaining the original existence/content assertions.
- The split dotfile test observed FILE mode after its supposed Escape. Its old directory assertion helper was a no-op. Scoped assertions now wait for actual FILE/DIR footer state; Enter reaches the file loop's post-flush refresh before Escape is sent. All original hidden-file, subtree and pane-local visibility assertions remain.
- New interactive pair: **two passed in 3.86s**, independently **two passed in 3.58s**. The unchanged release replay also passed two in 3.49s: that is compatibility evidence, not a claimed baseline-red reproduction. Source ordering and the strengthened predicates explain the synchronization correction. No product behavior or timeout was changed.
- Full structural gate passed. Resilience regeneration retained all **1359** records with identical non-location metadata. The complete suite must run again after the next archive/relog integration; no clean full-suite claim yet.
- Later committed isolated waves awaiting root integration: tagged archive Move **bc960c2**, GNU AR member type normalization **d9581ef**, archive replacement decision/self-member guard **70c6495**. Their durable ledgers include focused and independent reviews. Accepted-replacement cache/count upsert remains a separate active wave.
- Publisher discovery found an authorized separate executor with authenticated repository push permission. This resolves the earlier transport/app access dependency through a verified owner route; no push, PR, tag, release or catalog write has occurred. Protected checks/review remain required. The Forge project record still truthfully identifies v2.0.0. Native BSD/illumos hosts are still unavailable here and have been requested.

## Committed-frame dotfile synchronization

After integrating the archive waves, the combined focused run reported **824
passed, one failed in 92.77s**. The same dotfile case reached its later hide
assertion before the toggle's completed repaint; the original visibility
assertions were still testing the previous frame.

The critical mode and toggle waits now use the existing successful-curses-flush
observer. They check the latest committed frame, and require an unrelated
visible tree identity plus the requested hidden-parent visibility; hide also
requires the descendant to disappear. Blank, stale and partial PTY reads cannot
satisfy this completion predicate. Every original pane/visibility assertion is
retained. The unchanged function-scoped tracer fixture moved into shared
conftest; only this requesting case enables capture.

Root **56 passed in 6.58s**; independent **56 passed in 6.22s** with the staged
header/library environment. Complete code quality passed. All **1359** inventory
records retain identical non-location metadata. This is a test-only correction,
not a complete full-suite or all-transient-frame closure claim.

## Preliminary native portability finding

An actual FreeBSD 15.1-RELEASE amd64 guest booted under task-local QEMU TCG.
The exact 815fa60 source archive was verified inside the guest. Both standard
and legitimate packager-flag builds stopped at the common header's unavailable
`sys/statfs.h`; no application tests were claimed.

The common code uses POSIX statvfs. Linux's only statfs consumer already includes
sys/vfs.h locally in freesp.c, so the unnecessary Linux-only common include was
removed. Linux rebuild and six CLI tests passed in 0.72s; the resulting Linux
binary is bit-identical (`28623e4092884f46fef0222adf7842979419dc9b68cca92c59d28dbf2c1b5eba`).
A new exact source freeze must be transferred back for native build and runtime
verification. This first header repair alone is not a native build/test pass.
Guest preparation and checksums remain in the separate native-verification
workspace; host packages/network configuration and public releases are unchanged.

## Relog and archive cache integration

Integrated same-path relog as `37323b3` and its const runtime-port follow-up as
`a1cacfc`; archive replacement cache upsert is `f94a93e5059f1c9f52aa117301fa339f9d77172e`.
A clean Linux build passed with the documented extracted dependency flags.
The shared function-scoped committed-frame fixture now comes from conftest, so
the redundant relog test import was removed. All 1374 resilience records retain
identical non-location classifications. Independent integration review passed:
registry JSON and runtime metadata match the audited relog worker exactly,
archive transfer hooks remain present, and the relog committed-frame case passed
in 5.87 seconds. Combined focused runtime checks passed **888 tests in 172.48 seconds**
(`/tmp/ytnova-relog-cache-focused.log`). The exact whole-tree static gate and
complete suite remain required after projection integration.

Live GitHub recheck: PR 6 remains open/blocked at
`5573a4b7dd259116e4e2fdd43c40da7f7935d3bf`; protected main remains
`a88c008238b9d5446ca3d21d0d78b7276b1226d5`. Full pytest, static analyzer and
coverage checks on that existing release candidate are failing. The public
v2.0.0 release and its source/checksum asset identities are unchanged. No new
remote mutation has occurred.

FreeBSD preliminary source `f993424` built and staged with native packager
include/library flags and `-lintl`. Its staged runtime matrix passed 14 cases
and failed two resize/swap cases; diagnosis is active. This is not final-version
or complete platform evidence. Exact commands and logs are in the isolated
native verification ledger.

## Comparison, hints and portable panel-swap composition

The root branch now contains captured-helper foundation `01ff891`, pending
overwrite comparison `cd183d9`, Control-hint/localized fitting `3707cc1`, and
portable Shift+F8 registration `41af61b7628140cde1caf79943c4d00d5b150ef7`.
The respective isolated source audits passed; each full unit checkpoint names
its exact source, tests and unresolved families.

After captured-helper integration, a clean root build and focused capture,
shell and FileInfo cluster passed **44 tests, 32 deselected in 13.85 seconds**.
After pending-comparison integration, the full AppState, overwrite-comparison,
global/internal comparison, captured-provider, source-preservation and archive
cache cluster passed **880 tests in 142.49 seconds**. Generated help from the
subsequent authored-help composition passed its drift check.

Two protocol tests still asserted the former caret spelling. On the composed
source they failed on those exact old footer strings (**two failed in 1.33
seconds**). Their expected visible shortcuts now use `Ctrl+M`/`Ctrl+N`; actual
encoded input, tag preconditions, Move dispatch and legacy-capability assertions
are retained. The complete protocol/Control/portable-Shift+F8 cluster passed
**48 tests in 17.09 seconds**. Production code was unchanged by this migration.
Composed executable SHA256:
`331ae5137ba7a47fe62f70fbf8627cda1fb21680d15b7cede1e6a60c523d9b99`.

Still open before a new whole-tree/full run or publication: the native key
fixture needs its reviewed portability/scope/constant cleanup; native runtime
results remain qualified. The previous complete suite was 1612 passes/two
test-contract failures on `5109bb7`, reconciled separately in `aa60e83`. The
previous whole-tree cppcheck pass also belongs to `5109bb7`, not this newer
composition. No complete integrated-suite or new release claim is made here.

The canonical Forge executor has reverified authenticated push permission and
created an isolated registered VPS checkout. No branch/PR/tag/release/catalog
write has occurred. Version 2.7 remains unpublished; the existing v2.0.0 release
and original pull request have not been modified.

## Stable protocol hint contract reconciliation

On source `8de2478`, the quality gate identified two stale exact-prose
allowlist rows after the Control notation migration. The protocol tests now
assert the actual `ctrl+m` / `ctrl+n` key tokens; encoded-input dispatch, tag
preconditions and capability distinctions remain unchanged. Only those two
obsolete exceptions were removed; all 1371 remaining classifications and
review metadata were preserved exactly. `make qa-code-quality` passed
(`/tmp/ytnova-composed-code-quality-reconciled.log`).

The complete protocol module passed **16 tests in 6.36 seconds**
(`/tmp/ytnova-protocol-token-contract-correct-env.log`). An earlier invocation
omitted the task-local include/library environment: seven runtime tests passed,
nine driver builds failed at setup. Correcting that invocation resolved the
setup errors; no product change or test allowance was used.

The native sparse-terminal follow-up is integrated as `8de2478`. Independent
FreeBSD source `58e797e5607ff5f26745d87be6893174408c5bf0` now has seven focused
staged runtime/boundary passes, including Shift+F8, scroll, focus and resize.
That is preliminary source-specific evidence, not final composed platform
verification. Full integrated pytest and whole-tree cppcheck remain open.

## Unlogged archive destination composition

Reviewed source `f2d5b82938fde759a6baa9f0b8db545f673748a1` is integrated as
`15188ca`. Disk and archive Copy/Move share destination classification before
any directory creation. Nested unlogged archive paths, original metadata,
read-only/corrupt/special-file failures and actual logged cache ownership are
covered by the unit ledger. Move source deletion remains conditional on an
applied copy result.

The composed source clean build passed; full AppState, resolver and overwrite
comparison tests passed **844 tests in 97.98 seconds**
(`/tmp/ytnova-resolver-integrated-focused.log`). `make qa-code-quality` passed
(`/tmp/ytnova-resolver-integrated-quality.log`). Exact executable SHA256:
`fb92625e11fd20aab59ac4ebf9a5ec9e9769f954fd9069c3a31e7c879113f4a6`.

Live GitHub verification still shows protected main at `a88c008`, open blocked
PR 6 at `5573a4b`, and unchanged v2.0.0 checksum/source asset digests. No remote
branch, tag, release or catalog mutation has occurred. Generated conflict names,
container coherence, F8 cross-volume close and final locale reconciliation are
separate open gates; the entire file/archive family is not declared complete.

## Composed full regression baseline

Exact source: `1749c7991035263ac6dbe8774ac6bfb0cec2d4e9`, branch
`forge/remote-comparison`. Clean build executable SHA256:
`de0ea39556743f0f1d018e54407e26db036c13b18645298ed18714e284793b1e`.
The complete suite passed **1770 tests in 1202.46 seconds**
(`/tmp/ytnova-archive-hint-full.log`). This supersedes the earlier incomplete
full-suite result; no skips, xfails or allowances were added for this run.

Whole-tree hosted-version cppcheck 2.13 scanned all **121 files** but failed
(`/tmp/ytnova-archive-hint-cppcheck.log`). Findings: const source pointer in
Move conflict resolution; const directory entry and constant return branches in
the captured child descriptor owner; archive capability expression precedence;
inline-key temporary scope/constness; and declaration/definition parameter names
in InputChoiceWithDetail. Root-cause corrections are isolated from this frozen
baseline. No suppression changes or static-analysis PASS claim are made.

The public-source-only review bundle is locally verified at
`/tmp/ytnova-review-1749c79.bundle`, SHA256
`82a42cba4d1bfda23a7d9097dba008374ffe100c96a257375b21cbdece6a8592`.
A persistent empty transfer directory is prepared on the registered Forge VPS;
no source chunk, branch push, PR, tag, release or project-catalog write has
occurred. An initial server-private temporary directory was unsuitable for the
file-transfer API; no source was written there. Protected main and existing
PR/release remain unchanged.

### Historical release inventory before later integration

This historical table is superseded by the later composition evidence and the
current [release scope](../RELEASE_SCOPE.md). It is retained as a checkpoint, not
a current feature-status summary.

| Family | Composed baseline | Concrete open gates |
| --- | --- | --- |
| Built-in comparison | Internal aligned comparison and external fallback | Final composed platform/helper-boundary checks |
| Dual preview | Pane-owned targets, viewports, refresh, focus and swap | Automatic text/hex mode preservation through bounded F7 preparation; separately reviewed cross-volume close awaits integration |
| Split restore | Explicit relog and pure projection/selection ownership | Typed watcher/F5/lazy-scan transaction, reentrant-paint ordering and complete F8 owner metadata |
| Files and archives | Typed outcomes, conflict J/facts, nested unlogged destinations and cache ownership | Capacity-safe generated-name primitive and publication/coherence protocol; final parity closure |
| Filters/navigation | Existing filespec and pane filters retained | Git-ignore unit held on split/scan ownership; directory sorting, directory batch selection and navigation inventory closure |
| Help/interface | Control notation, fitting and legacy F7 hint | Action-bound F1 migration, full locale reconciliation, notifications and independent theme verification |
| Engineering | Captured child lifecycle foundation | Final FileInfo whole-suite/platform verification, bounded helper interfaces, complete keymaps, advanced rename and sync preview/recovery |
| Distribution | Source-specific FreeBSD staged checks | OmniOS SDK/build, final frozen-source native checks, Linux hosted matrix, protected review, packaging/archive/checksum/download/catalog/changelog verification |

The FileInfo wave is not integrated: independent review reproduced repeated idle
metadata events after a generation change plus allocation or clock failure. Its
owner is correcting the latch against that exact RED. Git-ignore and whole F8
metadata remain held; the reviewed typed scan proposal has not been applied or
compiled. A filename-capacity worker was stopped by a platform content guard,
with no product edit executed; that prerequisite is still unresolved. These
are explicit gates, not completed families. Version 2.7 remains unpublished.

## Reviewed FileInfo and captured-child composition

The earlier FileInfo hold is resolved and superseded here. Source
`d69ae53ec27b3ddb78ed05baca58be721f8656e4` passed independent review of 49 cases review and
its unchanged allocation-failure probe, then integrated as `01d793f`. The
composed source plus reviewed immutable-boundary cleanup `58ab083` passed a
clean build, **949 affected tests in 183.50 seconds** and code quality:
`/tmp/ytnova-fileinfo-integrated-{build,focused,quality}.log`.

Reviewed child descriptor-close correction `f2a7a0e` integrated as `3d99396`.
Its child-only void owner preserves the previous fail-closed exit status 127 paths and
removes configuration-constant return diagnostics; independent review of 33 cases lifecycle
review passed. On exact composed source
`3d993965bbca40e3777b28a0509fa936c58f1d87`, a clean build and staged installation
passed. The installed `ytnova` entrypoint/provider/portable-key cluster passed
**57 tests in 23.71 seconds**, and code quality passed. Executable SHA256:
`f7a0076ebfc1913f0246e4027e0d0ed97949be3051b0e48be6a552e479d70325`.
Logs: `/tmp/ytnova-fileinfo-capture-{build,staged-install,staged-focused,quality}.log`.

Whole-tree hosted-version cppcheck 2.13 now **passed all 122 files**, exit 0,
using the unmodified checked-in suppression policy
(`/tmp/ytnova-fileinfo-capture-cppcheck.log`). This closes the prior known static
findings on this exact composition. The full 1770-test pass remains attached to
source `1749c79`; the newer FileInfo composition has focused/staged evidence,
not a new complete-suite claim. The earlier installed source `1749c79` also
passed 100 comparison/archive/preview/protocol checks in 101.41 seconds.

The requested text/hex requirement means independent per-pane preview state.
Existing automatic detection and H/full-viewer behavior are retained; a new
manual format key was not requested and is not an invented release gate. The
bounded F7 preparation owner must preserve those existing format/refresh/swap
contracts. Its source-independent four-case RED and exact typed API proposals
are isolated; no bounded F7 product implementation is integrated yet.

Filename-capacity proposal `f806522` passed exact artifact review after fixing
fuzz initialization and an inconsistent-list guard. It remains unapplied and
uncompiled pending the planned runtime/API/caller proofs. Typed scanner API
`d051362` is held with 962 affected tests and 21 independent tests passed;
its actual UI transaction companion is still required before integration.
OmniOS exact preliminary source `58e797e5607ff5f26745d87be6893174408c5bf0` built/staged, but its 17-case runtime batch
had 10 passes and 7 failures; native diff metadata and first-Enter frames are
under diagnosis. No archive-reader or final native success claim follows from
that batch. No new release, tag or project listing has been published.

## Ordinary packaging and comparison continuation

The computer and clean `edf7952` checkpoint were recovered. Previously blocked
operations remain untouched under the continuation instruction. Generated-name
completion and watcher restoration remain incomplete and explicitly unverified;
those limitations have not been worked around. Isolated drafts and staged work
are preserved. No partial v2.7.0 is prepared or published.

Comparison portability source `c488f70f8980b04b80f2aac7353ac4ecbf0daffb` passed
independent source review and 27 regression cases, then integrated as `1e65037`.
A clean combined build and all 115 comparison, navigation, external fallback
and pending-overwrite comparison checks passed in 132.68 seconds. Code quality
passed. Logs: `/tmp/ytnova-native-compare-integrated-{build,focused,quality}.log`.
Executable SHA256: `a7137cc56ebb5f68cfec3ad7f7968f1f9e7f8dfbba8729860c980e695ed1e3a4`.
Exact-source native verification remains separate and active.

Packaging source `6a7612c88bb62691755859a475133e1351021352` passed renewed
independent review before integration. Locale catalogs now reach the intended
language path; uninstall removes only its named assets, stays inside DESTDIR,
preserves unrelated files, and reports owned-file removal failures. Two fixture
regressions first confirmed false success, then passed alongside all nine
install/uninstall/shadow checks after correction. The initial happy-path-only
review was reopened rather than treated as sufficient. No runtime version,
licensing, CI policy, global installation or release metadata changed.

The packaging guide distinguishes staged startup from final-prefix data lookup,
source-build preparation from native execution and distro acceptance, and
configuration fallbacks from gettext catalogs. Combined clean build, actual
staged smoke/round-trip, whole-tree static analysis and complete pytest are the
next checks; none is claimed complete here for this newer composition.

## Packaging, portability and terminal-observation evidence

Runtime/product source is `50c37ab84e3a9f3fe3edc4477bcc671da943838a`.
The following test-only repairs do not change its C sources, headers or binary.
The clean `PREFIX=/usr` build uses task-local SDK search paths without shipping
RPATH/RUNPATH. Binary SHA256 is
`ba3f27688fa74c7d7ee4c1d433e8bdd87d3739c14150f01fdd5f196820e873df`.
The command and reported runtime version remain `ytnova 2.0.0 (December 2026)`;
no partial version bump or release has been prepared.

The actual staged application and packaging/CLI/comparison cluster passed
130 tests in 134.41 seconds. The eight installed assets include the catalog at
`usr/share/locale/de/LC_MESSAGES/ytnova.mo`. Code quality passed, and whole-tree
cppcheck 2.13 passed all 122 files with the existing suppression policy.
Receipts are `/tmp/ytnova-packaging-compare-{build,install,staged-tests,quality,cppcheck}.log`
and `/tmp/ytnova-packaging-compare-stage-manifest.json`; the retained stage is
`/tmp/ytnova-stage-packaging-compare.ZNGJ0v`.

A fresh source export of `28b6f109657f00adb1ac0690569a7bd0929dc6ba` rebuilt the
identical executable, installed all eight assets, then uninstalled every owned
file while preserving unrelated preset/catalog bytes. It has no RPATH/RUNPATH.
The contained proof is `/tmp/ytnova-source-package-check-k5tq0uba/result.json`;
its local source archive SHA256 is
`62bb87633801626b9950bf60bd90fd0c08a08529fad5d6813049b7da71d599d6`.
This is an unpublished checkpoint artifact, not a release download.

Separate private-prefix lookup proof on package source `6a7612c` used fresh
processes, fresh HOME/XDG directories and an unrelated cwd. A generated benign
catalog translated a CLI diagnostic only while present at the compiled package
path; both absent runs used English. The result is
`/tmp/ytnova-private-prefix-u0iihvb9/evidence/result.json`. It proves that Linux
lookup path, not translation completeness, the shipped catalog's whole content,
all native environments or distro acceptance.

Complete-run observations were retained and investigated:

- Product source `50c37ab`: 1818 passed, one failed in 1285.43 seconds. The source
  contract still required a literal two-input cleanup loop after the implementation
  introduced a constant. Reviewed test-only `28b6f10` requires the constant be
  exactly two and links array/cleanup bounds to it. All ten security contracts
  passed; three negative mutation controls were rejected.
- `28b6f10`: 1818 passed, one failed in 1284.01 seconds. Same-archive copy produced
  the expected archive, but the legacy controller did not observe its destination
  row. Two generated-terminal REDs independently proved direct expect reads were
  missing from that controller's screen model. Reviewed `756b387` repairs the
  single read observer, preserves expect buffer mirroring/debug logs, and adds
  three regressions including a rejected duplicate-feed control. The actual
  staged application passed nineteen cache cases plus those three tests:
  22 passed in 29.98 seconds. Specific causality of the original archive
  observation remains unclassified; the confirmed capture defect is repaired.
- `756b387`: 1821 passed, one failed in 1288.74 seconds. The previous archive case
  and capture regressions passed. The remaining existing tree-relog test asserted
  an earlier DIR footer while its next diagnostic read already showed FILE mode
  and `child.txt`. A reviewed test-only correction waits for its existing H/I/J
  footer predicate within the same 0.4-second budget, retaining the original
  assertion. Its exact case passed in 1.29 seconds, then all 44 cases in that file
  passed through the actual staged application in 33.27 seconds. Code quality
  passed. Fifteen existing baseline rows only moved line identities; all 1371
  classifications, reasons and owners are preserved.

No complete-suite pass after the last single-file test correction is claimed.
The full composed/hosted gate remains required before merge or release.
Detailed capture proof is in `controller-capture.md`; the evidence index is
`/tmp/ytnova-packaging-compare-evidence.json`.

Exact native comparison source `c488f70f8980b04b80f2aac7353ac4ecbf0daffb` has
identical C sources and headers to the current product. Only the newer packaging
recipe differs. Its archive SHA256 is
`6654e5db66d1664b08ea6012f018ad5fb7586b41fc10fdbf2e801182d196a4e1`.
FreeBSD 15.1 under QEMU TCG passed a fresh matched build in 290.18 seconds,
staged installation, CLI startup and all 41 selected entrypoint cases in 405.95
seconds. This is guest OS/ABI evidence, not physical hardware, every BSD, a full
native suite or the final combined packaging recipe.

OmniOS r151060 built/staged successfully, but its original runtime batch remains
36 passed, three failed and two unfinished at its original limit. Actual native
comparison output was accepted when J was reached. A bounded replay isolated
intermittent pre-J directory-logging exit status one despite accessible generated
fixtures; it remains an unresolved startup gate. No product/assertion/budget
change is made for it. Both guests are powered off and retained. The native ledger
is `../ytreenova-native-verification/COMPARE-PORTABILITY-WAVE-LEDGER.md`.

Generated-name completion and watcher restoration remain untouched and explicitly
unverified under the continuation restriction. Held preview, filter and ownership
work and the uncommitted contextual-help work are preserved. Remaining helper
bounds, help/interface, keymaps, batch/sync and distribution work is not complete.
The follow-up branch has not been published; its hosted matrix and protected
approval remain required. Existing release/PR/main history is preserved. No
release tag, GitHub release, Forge listing change or X post occurred.

## Checkpoint regression and revised release scope

The complete `b8bc633a7d4915ff306b693b96edda9716ba2847` run finished with
1821 passes and one failure in 1286.42 seconds
(`/tmp/ytnova-b8bc633-full.log`). The F2 top-boundary test sampled the picker
before its initial styled root row was ready; its actual HOME/UP boundary
assertions had not yet run. A reviewed test-only correction now waits for that
same exact root span within the existing 0.5-second limit, using the supplied
snapshot without nested PTY reads. All original navigation assertions remain.
The exact case passed in 1.48 seconds, all fifteen F2 cases passed in 20.02
seconds, and code quality passed. Independent review confirmed exactly eleven
existing baseline rows changed only location IDs/line references; all 1371
classifications and their non-location metadata are unchanged.

Release authorization now covers a bounded verified v2.7.0 scope, with unfinished
roadmap work handed off instead of made a prerequisite for this release.
Previously blocked operations remain untouched. Protected CI, human approval,
release artifacts and matching public Forge verification remain mandatory.

## Verified-scope release preparation

The final currently underway help unit was integrated as `97de032` after its
independent audit, 119 touched-family checks, 31 final checks, generated drift,
code quality and six installed-command checks passed. It resolves 78 modeled
action/context pairs; fixed controls outside that model remain authored.

Version 2.7.0 is prepared in Make/runtime metadata and the German catalog header.
README and CHANGELOG are included in the same candidate source as the code;
Forge must read them from the eventual release tag, not default-branch HEAD.
The current public tag was verified unused before preparation. Current scope
and the original eight-part handoff are recorded in `../RELEASE_SCOPE.md`.

The composed clean PREFIX=/usr build and actual staged install passed, reporting
`ytnova 2.7.0 (December 2026)`, with eight assets and no task SDK RPATH/RUNPATH.
Fifty-two focused help/picker/CLI checks passed. The new generator's command-table
input was initially absent from six recipe fixtures; fixture closure copies the
canonical table and explicitly retains their existing stub-only compilation
scope. All nine packaging/shadow fixtures then passed in 2.07 seconds. Actual
application compilation and installation remain separate evidence, not those
stub fixtures. Code quality and unsafe-API enforcement passed; all 54 file/archive
integrity checks passed in 71.91 seconds. Receipts:
`/tmp/ytnova-v270-{build,install,focused,packaging-fixture-green,security}.log`
and `/tmp/ytnova-v270-stage-manifest.json`.

The notification formatting candidate is isolated at `97749b2`, outside this
release, pending its test-contract reconciliation. The Debian-style readiness
packet is isolated at `0bf6bed`, without invented shipping metadata or dependency
claims. The late-terminal-reply startup issue is inherited and assessed as a
medium availability limitation, including on Linux; it is documented rather
than represented as fixed. FreeBSD's previous selected-core evidence remains
preserved, and OmniOS remains unverified. No previously blocked operation was
resumed. No additional feature work is started for this release.

Publication still follows the complete composed/hosted checks, exact protected
main commit, human maintainer approval, verified source archive/checksum and
matching Forge directory/information-page rollout. Candidate preparation and
local proof are not a claim that a public release exists.

The first whole-tree static pass on the help composition found three
variable-scope declarations. Their scopes were narrowed without changing
control flow or lifetime ownership. Independent review found no pointer escape
or behavior change. A fresh clean build produced the byte-identical 2.7.0
executable (`ed02c6382278a448c1e74a0a0f00a179794a46b64d5d13209ecc8fc8c963e695`);
all 31 help checks passed in 30.05 seconds and code quality passed. No
suppression was added. The complete static and hosted gates remain enforced.

## Hosted gate remediation

The first normal push is `471a85dad7176b66c4bc10becd5b194cf10d9811` on
`forge/remote-comparison`, reviewed in public PR #7. No force push, tag or
publication occurred. Required human approval remains absent; the current
collaborator listing contains only the PR author, who cannot approve that PR.

Whole-tree cppcheck on that candidate passed all 122 files. Deep interactive
`make qa-valgrind-full` passed in the unprivileged Ubuntu QA runner with zero
errors and zero definitely/indirectly/possibly lost bytes; its reachable-memory
and own-log-descriptor warnings are retained. A clean exported-source build and
staged install also passed, including eight assets and matching README/changelog
hashes. The final native FreeBSD/illumos composition is still not certified.

Fresh hosted scan-build found two nullable command-key accesses and one dead
file-selection assignment. The command-strip routines now normalize absent keys
before use, and the unused assignment is removed without changing selection.
CodeQL identified the comparison heading's direct translated format string.
That heading now uses the existing `I18n_Format` validation/fallback contract and
is rendered as bounded text. An incomplete, benign locale placeholder failed
before the change and passed afterward; all 78 comparison, control-notation,
command-strip, dual-preview and locale checks passed in 74.39 seconds. Clean
build, code-quality and unsafe-API gates passed. The partial cppcheck scope had
no source finding but returned an unmatched existing whole-tree suppression;
it is not represented as a complete final static pass.

The hosted coverage run passed all 1853 cases in 1212.20 seconds, then lcov
reported inconsistent function/line counters in the optimized comparison
provider. It remains an unresolved toolchain gate at this checkpoint; no ignore
rule was added. The normal hosted full-pytest job also passed. Static/CodeQL
corrections still need the same failed-gate replay and fresh hosted checks.

A supplemental feature-specific Valgrind driver reached comparison change
navigation but did not complete resize validation. Its initial raw-output and
startup synchronization attempts are preserved as invalid driver evidence; the
screen-aware resize result is not called passed. It does not replace the
successful deep scripted gate or normal functional resize checks.

## Comparison normal-exit coverage closure

A separate ordinary-exit regression now leaves J, returns to the file manager,
and quits with the existing no-confirmation setting. It verifies exit status
zero, no signal, and unchanged file hashes. It passed locally in 0.76 seconds;
code-quality and unsafe-API checks passed afterward. A fixture initially assumed
confirmation was enabled; the default is disabled, and the final test uses that
established path. Confirmation-setting behavior is not newly certified here.

The isolated source-export coverage probe kept the existing `-O2`, compiler
flags, lcov commands and consistency checks. On GCC/gcov 13.3 with lcov 2.0,
the existing force-close comparison test produced `FNDA:0,RunProvider` while its
child lines had hits. The ordinary-exit test completed the parent's real
cleanup and changed that record to `FNDA:1,RunProvider`. Both local lcov
collection/filter steps returned zero; the stricter hosted GCC 15.2 error was
not reproduced by this older local toolchain. Fresh hosted coverage remains
required to confirm the closure. No counter was synthesized, no check was
ignored, and no compiler optimization setting was changed. Probe receipt:
server job `53f9b59859654e93a8cd55199c36c6fb` and its preserved result JSON/logs.
