# Release scope and remaining work

## Shipped waves

| Release | Scope |
| --- | --- |
| 3.0.0 | Safe archive creation and direct navigation. Suggest an available archive name, retain its format suffix within the filesystem limit, keep existing archives intact after an interrupted write, and log a recognized archive with Enter. |
| 3.2.0 | Preserve inactive tree selection on shared-volume refresh and reuse terminal windows on volume switches. Add opt-in Git ignore filtering, reverse sibling sort, direct parent navigation and branch tag fixes. Preserve relative paths in multi-source archives and verify nested, read-only transfers. |
| 3.5.0 | Add rsync-backed local directory updates with preview and no destination-only deletions, per-item generated names for supported filesystem copy and move conflicts, preview-first Linux batch rename, and improvements to contextual command bindings. |
| 3.7.0 | Recheck sync source checksums, preserve explicitly unlogged directories through manual refresh and watcher events, fix separate tree and file view settings, and verify comparison fallback and footer restoration. |
| 3.9.0 | Add editable alternate names for supported archive destinations, batch rename rules, conditional FreeBSD exclusive rename, both split archive roots, pinned sync destinations, remembered compare options, command argument completion, visual breadcrumbs and case-aware file sorting. |
| 4.0.0 | Add bounded F7 renderers, tracked F9 presets, built-in comparison aliases and optional editor and pager theming. |
| 4.3.0 | Combined reliability and file operations release with link creation, Output Catalog, alternate extraction names, adjustable columns, preview and split restoration, comparison tag retention and shell completion fixes. [Verification and report results](RELEASE_VERIFICATION_4_3.md). |
| 4.5.0 | Keep the tree highlight, selected directory and file summary together when returning from Showall in a split view. Keep the other panel’s filter and directory projection independent. |

| Original handoff | Included code | Remaining work |
| --- | --- | --- |
| Built-in comparison | Read-only aligned J view, change jumps, wide/stacked layouts, selection return, bounded input/provider handling and external/archive fallback. | Broader helper-boundary validation. |
| Dual F7/F8 preview | Independent panel targets, scroll/cache/refresh/focus, both entry orders, swaps and layered exits. | Broader cross-volume restore cases and archive-member renderer support. |
| Split state and redraw | Current-volume relog anchors, pure file projections and selection ownership. Restore the inactive directory by identity and keep explicitly unlogged branches unlogged after a shared-volume refresh. | Broader cross-volume reentry, lazy-scan and failure-ordering cases. |
| Files and archives | Available archive names, staged publication, and relative paths for multi-source creation. Supported filesystem and writable archive destinations offer safe alternate names. Tagged regular-file renames have a preview on Linux and supporting FreeBSD systems. | Archive-to-filesystem alternate names, portable batch rename on platforms without a native no-replace API and arbitrary directory batches beyond the two split selections. |
| Filters and navigation | Pane-local patterns, Git-aware filtering, case-aware file sorting, sibling order, breadcrumbs and visible-branch tagging. | Broader directory batch actions. |
| Interface and help | Notifications reflow on resize and use the active theme's severity colors. German Log controls, Unicode command fitting and contextual main-view F1 keys are available. | Additional translations and support for more terminal helpers. |
| Longer-term engineering | Audited captured-provider lifecycle, contextual command remapping and bounded rsync previews. Local sync recalls and pins destinations, rechecks the preview and keeps destination-only files. | Recoverable sync deletion, further modal contexts and a unified extension registry. |
| Source portability | Correct catalog installation, owned-file uninstall and staged Linux source checks. | Collect native BSD and illumos reports from users. |

## Remaining work after 4.0

There are **15 work packages across three releases**. The historical reports in [BUGS.md](BUGS.md) have recorded dispositions. On December 11, 2026, GitHub showed zero open issues and a failing hosted static-analysis check on the 4.0 release commit. Cppcheck 2.13 crashed while scanning `src/cmd/commands.c`. The local Clang scan passed. Reproduce the hosted failure before attributing it to the tool or the application. [Hosted analyzer run](https://github.com/loganpendragonmultiverse/ytreenova-revamped/actions/runs/48860577328/job/150250369948)

Start from `v4.0.0` at `254bb5801365f4d8b7f9c5982bf9c418fab99dd4` and work in release order. The [upstream roadmap](ROADMAP.md) includes a future wishlist. A new terminal backend, Windows support, a database VFS, and keyboard macros remain outside this completion plan unless the maintainer adds them.

### 4.1.0 — Reliability and terminal usability

| ID | Work | Completion check |
| --- | --- | --- |
| R41-01 | Restore the hosted analyzer gate. Start in `Makefile` and `src/cmd/commands.c`. | Compare the exact 4.0 commit with its predecessor using the hosted Cppcheck version and flags. Record the cause, get the whole-tree gate passing, and check the hosted pytest, coverage and sanitizer results. |
| R41-02 | Verify F7/F8, watcher and lazy-scan restore. | Exercise cross-volume return, volume release, watcher relog, disappearing targets and split reentry. Verify each pane's selection, focus, scroll, filter and tags, plus stable fallback and preservation of explicit unlog. Start with `test_volume_refresh_identity.py`, `test_panel_isolation.py` and `test_dual_preview.py`. |
| R41-03 | Add manual file-column and F7 preview sizing. Align viewer geometry and modal shadows. | Verify narrow and wide terminals, clamping, reset, Unicode filename fitting, selected-row visibility and independent split panes. Check that shadows stay within the available space. |
| R41-04 | Expand named modal bindings and contextual help. | Extend beyond the shipped `[COMPARE]` bindings. Verify default keys, collision detection, terminal aliases, and agreement between active keys, the footer and F1. Update English and German help together. |
| R41-05 | Verify redraw, progress, input priority and overlay ownership. | Exercise resize, watcher, cancel and modal return sequences. Verify keys reach the active mode and the footer returns. Profile reported slow paths and limit refactoring to measured problems or reproducible state defects. |

#### Implementation checkpoint

- R41-01 in progress. Cppcheck 2.13 crashes on the compare binding parser's
  conditional use of the ncurses `KEY_F(1)` macro. Using the equivalent
  `KEY_F0 + 1` key value at the shared compare binding preserves the default
  and configurable F1 behavior. Strict Linux build, 48 compare and keymap
  tests, the source quality gate and targeted Cppcheck passed. The separate
  full hosted analyzer, coverage and sanitizer results require review.
- R41-02 in progress. Shared-volume refresh restores a surviving inactive F7
  file by path and falls back to the selected file when the target disappears.
  Changing the active F7 pane moves the filesystem watch to its directory.
  The strict Linux build passed 33 focused tests. Other cross-volume, exit,
  and lazy-scan scenarios remain in scope.
- R41-03 in progress. Compact file columns and the single F7 file list can be
  resized and reset. Two Linux PTY tests, five existing Compact tests and
  the code-quality gate passed. Viewer geometry and modal shadows remain open.
- R41-04 and R41-05 remain open.

### 4.3.0 — File and directory workflows

| ID | Work | Completion check |
| --- | --- | --- |
| R43-01 | Add inline creation of symbolic and hard links. | Test both link types, cancellation, an existing destination, Showall and Global owner-directory resolution, and split isolation. The operation must preserve any existing entry at the destination. |
| R43-02 | Add `Catalog` mode to Output. | Verify deterministic ordering, directory markers and recursion in filesystem and archive views. Exercise file and command destinations alongside ordinary content output. Start with `test_print_feature.py`. |
| R43-03 | Extend directory batches beyond the two split selections. | Preview selected roots, handle overlaps once, preserve relative paths for duplicate basenames, and define hidden and unlogged branch behavior. Cover copy, archive creation, cancellation and partial failure. |
| R43-04 | Finish transfer parity, copy path options and portable rename behavior. | Cover alternate names for archive-to-disk conflicts, late collisions, ancestor-relative copy and unlogged source rules. Use native no-replace rename where supported and preserve the original when the operation is unavailable. |
| R43-05 | Verify remaining comparison, nested archive and completion cases. | Confirm recursive and nonrecursive `J`, saved compare options and nested traversal on the current build. Cover missing cancellation, selection return and cleanup cases. Preserve simple Tab completion and specify behavior for quoted or escaped arguments. |

#### Implementation checkpoint

- R43-01 implemented and tested. Shift+N creates symbolic or hard links in the tree
  or file view and uses the highlighted file's owning directory in aggregate
  file views. The destination must be a new name in that directory. Twenty-one
  focused Linux link, dispatch and help tests passed.
- R43-02 implemented and tested. Catalog works across filesystem and archive
  trees and writes to a file or a printer command. Twelve focused Linux Output
  tests passed, including existing content export.
- R43-04 in progress. Generated alternate names now work for regular archive
  members copied to disk, including late destination collisions. Thirty-nine
  unprivileged Linux transfer tests passed. Archive-to-disk Move, broader path
  options, and portable rename remain open.
- R43-03 remains open. Existing two-panel archive selection remains available.
- R43-05 implemented and tested. Execute and
  Pipe preserve already typed shell syntax on Tab. Directory comparison now
  records recursive tags in the active pane and repaints its file rows at once.
  Twenty-two focused Linux tests passed for comparison, completion and nested
  archives.

### 4.5.0 — Recoverable sync, extensions and final verification

| ID | Work | Completion check |
| --- | --- | --- |
| R45-01 | Resolve recoverable sync deletion. | Keep non-deleting sync as the default. Any opt-in deletion must approve exact entries, recheck identity, preserve recoverable copies outside the synchronized tree and prove restore after interruption. Late arrivals and changed entries must survive. If those checks fail, leave deletion disabled and record the limitation. Start with `src/ui/directory_sync.c` and `test_directory_sync.py`. |
| R45-02 | Finish the shared F7/F9 external-provider contract. | Reuse bounded argument execution, report completion, verify cancellation and cleanup, and preserve the built-in preview fallback. Cover archive-member rendering with constrained temporary input. |
| R45-03 | Finish helper and viewer polish. | Exercise `FORCE_INTERNAL_VIEWER`, theme forwarding and tagged-view parity. Fill translation gaps for shipped behavior. Keep any command terminator opt-in and prove ordinary shell syntax and pasted text cannot trigger it unexpectedly. |
| R45-04 | Verify defensive QA and source portability. | Review archive and command boundaries, sanitizer and fuzz coverage, and cleanup on failure. Record tested platforms and installation evidence. Incorporate available native BSD and illumos reports and state any remaining gaps. |
| R45-05 | Reconcile the roadmap and release evidence. | Give every package verified evidence or an explicit maintainer-approved deferral. Verify the exact tag, checksum, changelog, Forge listing and public download. Retain attribution, selective tree logging, the `ytnova` command and configuration compatibility. |

#### Rob's report against `a88c008`

Reproduce each sequence on the 4.3 release before changing code for 4.5.
Use a shared logged tree for the F8 cases and check the idle panel as well as
the focused panel. Use a disposable fixture for mutations. Measure actual
WSL `/mnt/c` timing when a suitable test host is available.

| ID | Report | Expected result |
| --- | --- | --- |
| ROB-01 | Press Esc in the tree. Rob saw Down navigation and a directory/file display-mode change. | Escape follows the current mode's cancel/return behavior. It preserves selection and view settings when there is no navigation action. |
| ROB-02 | Log `/mnt/c` and create directory `00`. | The new directory appears without blocking input for a whole-volume refresh. |
| ROB-03 | Press F8 and set the left filter with `f`. Tab right and open `f`. | The right filter prompt starts with the right panel's own pattern, or `*` for a new panel. |
| ROB-04 | Press F8, End, `f`, set `*.h`, then Tab, End, `f`, set `*.c`, press `s` for Showall, and Tab back. | The left panel retains its filter, projection, directory and file selection. |
| ROB-05 | Continue ROB-04 with Up. Rob saw the path and small file window change while the tree cursor stayed put. | Tree highlight, displayed path, and selected directory's file list move together. |
| ROB-06 | Log `/mnt/c`, press `x`, enter `df -f`, and return from the command. | The file manager responds after a read-only command without waiting for a full-volume rescan. |

4.1 is mainly verification and state fixes. 4.3 adds the largest group of new
user workflows. 4.5 has the most uncertainty because sync recovery must work
after partial failure and native verification depends on available platforms.

### Upstream roadmap cross-check

| Upstream task numbers | Disposition in this plan |
| --- | --- |
| 1, 5–6, 11, 16–20, 23, 37–40 | AppState, progress, redraw, input and modal behavior already exist in part. Verify them in 4.1 and R45-04. Broad rewrites require a demonstrated problem. |
| 2–4, 7 | The 4.3 candidate includes link creation, both sizing controls and Catalog output. See R41-03 and R43-01 through R43-02 for verification and remaining geometry work. |
| 8–10, 12–13, 21–22, 24, 27–29, 33–35 | 4.0 includes compare presets and recursive compare, composed previews, basic command argument completion, case-aware sorting, viewer bypass, nested traversal, fuzz gates, rename rules, tracked F9 jobs, bounded F7 rendering and helper theming. The packages above address gaps in coverage and parity. |
| 14–15 | Recursive source discovery and the module layout exist. Preserve deterministic builds and module boundaries in R45-04. |
| 25–26, 30–32, 36 | Resolve command termination, viewer layout, copy and sync, shared providers, and remaining modal bindings in their corresponding packages. |

### AI handoff

1. Confirm GitHub's latest release, the tag commit, the live Forge version and
   [PR #7 checks](https://github.com/loganpendragonmultiverse/ytreenova-revamped/pull/7/checks).
   Base each wave on the last verified release tag.
2. Read [development](../DEVELOPMENT.md), [testing](../TESTING.md),
   [architecture](ARCHITECTURE.md) and [specification](SPECIFICATION.md).
   Begin with R41-01. Compare each package's completion check against current
   code and tests before implementing it.
3. For a failure, capture a reproducer, fix the cause, and run adjacent checks.
   For a feature, exercise the new behavior and the existing default through the
   normal entry point. Keep path, state and compatibility rules in AppState and
   reuse existing POSIX and libarchive paths.
4. Record the result using the checkpoint below. Use `open`, `in progress`,
   `verified` or `deferred`. Include the exact commit, test evidence, remaining
   limits, and any reason for deferral.
5. For each authorized release, update the version and changelog, regenerate
   affected help, verify the published source archive and checksum, and verify
   the live Forge listing. Base the next wave on the published tag.

```yaml
baseline: v4.0.0
next_release: 4.3.0
work_package: R41-01 through R43-05
status: in progress
commit: null
verification: []
remaining: []
```

## Platform and release gates

The [README limitations](../README.md#known-limitations) describe the native platform qualifications. Earlier
FreeBSD evidence is retained; it does not certify the final composition or all
BSD systems. OmniOS remains unverified. GitHub release assets are limited to the source archive and its checksum. Native binaries, installers, and distribution packages are outside this project’s release scope.

The maintainer authorizes publication. Open a release PR into `main`, verify
branch freshness and the project's required GitHub checks, and use squash
merge, as in Tabitha Workspaces. GitHub requires zero approving reviews,
resolved review conversations, and linear history. Run the source build,
installed-command checks, and applicable test gates against the release
candidate.

Tag the resulting protected-main commit. Verify the downloaded source
archive and checksum, then reconcile the GitHub release with the Forge
listing and information page.

The detailed commit/test provenance is in the
[release checkpoint ledger](checkpoints/remote-release.md). Unfinished items
above are handed off rather than represented as release-complete features.
