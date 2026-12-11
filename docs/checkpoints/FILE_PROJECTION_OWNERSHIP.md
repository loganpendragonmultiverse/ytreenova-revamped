# File viewport projection ownership

Branch: `forge/remote-file-projection` in the isolated `ytreenova-projection`
worktree. Base: `815fa60c2a5b4903632a66299ef726467354e051`.
The release, root checkout, protected branch and `ytnova` command are preserved.

## Contract and ownership

File-focused paint uses that pane's canonical file viewport and clamps only local
render coordinates. Tree-focused bottom summaries start at the first file; they
have no file-scroll authority. Both active and inactive tree summaries preserve
remembered file selection and scroll for file-view re-entry, including aggregate
views that share a directory path with a local view.

Paint may rebuild derived rows and metrics. It must not publish selection,
viewport, topology, restore snapshots or generation changes. Missing file-anchor
payload is hydrated by an explicit restore/rebuild owner before paint; painting
an unlogged anchor leaves it unlogged. Explicit FILE resize settles its own pane's
viewport before paint. TREE/modal return does not overwrite remembered FILE intent.

Home, End and file list jump publish their visible file viewport and identity
before each draw. Escape from list jump restores the original identity; cancelling
a subsequent copy preserves the seek selection. Their dedicated keybinding transition retains
the existing TREE jump declarations without granting file writes to unrelated
navigation actions. Shared directory/file namespace generations remain unchanged;
only panel-local selection commits advance panel generation.

## Baseline and red evidence

The independent original paint probe reported identical requested coordinates
advancing generation `7 -> 8`; an invalid request rendered locally clamped values
while publishing changed panel authority. The first added purity test reproduced
that mutation before implementation.

The inherited root binary SHA256 was
`28623e4092884f46fef0222adf7842979419dc9b68cca92c59d28dbf2c1b5eba`
before and after the baseline terminal probe. Selecting `alpha_39.txt`, returning
to TREE, browsing another directory, resizing, then re-entering the original
file view changed COPY's source to `alpha_00.txt`, in both single and split modes.
Evidence: `/tmp/ytnova-projection-detour-red.log`.

Additional focused red proofs covered:

- FILE resize consuming shared directory coordinates or retaining stale/empty
  viewport bounds instead of settling pane authority.
- Direct file navigation drawing before its existing viewport commit.
- FILE paint importing another pane's directory mirror instead of pane coordinates.
- Inactive TREE summary importing a remembered FILE scroll after a different
  directory was selected and the peer was scrolled/resized.
- Inactive paint entering an authoritative reload owner for an unlogged anchor.
- Accepted file list jump displaying `alpha_015.txt` while COPY selected the
  previous `alpha_003.txt`; cancellation already preserved the original identity.
- Direct FILE Home/End copying the previous stable identity, in both single and
  split views. The TREE Home/End frozen-file snapshot control passed before and
  after the file-owner fix. Root-baseline End-to-COPY also reproduced the defect.

Logs are `/tmp/ytnova-projection-file-owners-red.log`,
`/tmp/ytnova-projection-pane-coordinates-red.log`,
`/tmp/ytnova-projection-inactive-tree-red.log`,
`/tmp/ytnova-projection-inactive-reload-red.log` and
`/tmp/ytnova-projection-list-jump-red.log` and
`/tmp/ytnova-projection-home-end-red.log` (four actual terminal failures; the
initial control-probe signature was corrected and the unchanged TREE control
then passed before product changes).

## Inventory reconciliation

- `DisplayFileWindow` and `RenderInactivePanel`: addressed; local projections,
  pane-owned FILE coordinates, first-page TREE summaries, no viewport commit or
  missing-anchor reload in paint. Aggregate controls and active/inactive pane
  permutations are covered by actual full-module C probes and terminal tests.
- Six `dir_nav.c` paths, directory selection/jump, controller TREE entry, tagging,
  expansion/read/collapse/unread, directory create/delete/rename and dotfile
  navigation: deliberately retain existing TREE owners. Their bottom summaries
  do not publish frozen FILE coordinates. `DirListJump` and TREE Home/End gain
  only their dedicated validation surfaces; they gain no file-authority writes.
- FILE navigation and refresh: existing viewport commits moved before their draw
  without making setters idempotent. Horizontal clipping feedback and no-op draw
  behavior are retained. Resize reads canonical pane coordinates, normalizes and
  publishes only under FILE focus; TREE return retains its existing projection.
- FILE `ListJump`: accepted/incremental/backspace and Escape paths commit viewport
  and stable file identity before paint. FILE Home/End also capture the selected
  identity before paint. Single/split tests cancel both copy prompts, repeat the
  command, perform actual copies, and wait for exact payload contents. TREE
  Home/End preserve frozen file keys, viewport, tags and volume snapshots.
- Explicit reload/rebind: existing `RestorePanelFileSelection`, inactive mkdir
  restore and `RefreshTreeSafe` hydration owners remain. A root refresh with a
  frozen deep FILE peer hydrates new payload before paint, keeps the original file
  present in every observed flush, then copies that original selected identity.
- F2 redraw, `RefreshView`, FileInfo and preview composition: no new settlement or
  restore-authority workaround. Their entry/bind/split/volume owners remain intact.
- Metadata: only `ACTION_LIST_JUMP`, `ACTION_HOME` and `ACTION_END` are remapped
  to `transition.keybinding.selection-seek`; their FILE/TREE surfaces and actual
  sequence, generation, invariant and harness links are registered. The runtime
  action/transition write-set equality gate is unchanged. The search sequence's
  MOVE_DOWN prerequisite is executed by confirmation/cancel tests. All prior
  transition records, all other action records, event coverage and shared
  navigation write-set arrays are unchanged. Home/End sequence steps are exercised
  by their actual copy/cancel cases. The FILE focus-read contract now reads the
  target pane, rather than an unrelated active peer.
- Static contracts: the obsolete paint-authority assertion is replaced by a
  no-commit assertion; its single retired exception row is removed. No new
  allowlists, suppressions, skips or validator relaxations are added. New probes
  compile full C modules rather than reading/extracting source.
- Parallel owner exclusions: no changes to LogDisk/relog or archive replacement
  acceptance/upsert. These integrate separately at the parent branch.
- Specification: the canonical split-panel ownership paragraph documents the
  current FILE/TREE projection distinction.

## Validation

All pytest and audit commands ran with host permissions, from this worktree,
using the existing `.venv` and `.remote-deps` dependencies. Build arguments:

```
make clean
make -j4 CPPFLAGS=-I$PWD/.remote-deps/root/usr/include \
  LDFLAGS="-L$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu -Wl,-rpath,$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu"
```

- Clean build: PASS. Existing unrelated compiler warnings remain; no version bump.
- Focused suite: **829 passed** (`36.23s`), comprising
  `test_file_projection_purity.py`, `test_list_jump_identity.py`, all
  `test_appstate_contract_guard.py`, `test_panel_anchor_contract.py`,
  `test_preview_projection.py` and `test_terminal_frames.py`.
- Cross-caller terminal matrix: **116 passed** (`242.71s`), comprising all pane
  isolation, split swap, filtering, UI layout, panels, dual preview and F2 tests,
  plus leaf unlogging and Enter-to-relog tests from `test_archive_exit_ui.py`.
- `make qa-code-quality`: PASS, including strict AppState, module boundaries,
  clean-code, generated help/catalog and test-contract audits.
- `make install DESTDIR=/tmp/ytnova-projection-stage PREFIX=/usr/local`: PASS.
  Staged `ytnova --version` reports the preserved `2.0.0` version.
- Eleven actual terminal tests against the staged command: **11 passed** (`13.18s`).
- Scoped Ubuntu cppcheck **2.13.0**: PASS (exit zero) for all nine changed C
  translation units, with the unchanged `--enable=all --inconclusive --force
  --std=c99 -I include --error-exitcode=1 --suppressions-list=.cppcheck-suppressions.txt`
  diagnostics. Log: `/tmp/ytnova-projection-cppcheck-scoped.log`. This scoped run
  does not replace cross-translation-unit or whole-tree verification. The parent
  explicitly approved retaining the mandatory exact-version whole-tree gate for
  the frozen combined integration tree; no suppressions or flags were relaxed.

The earlier terminal matrix had 112 passes and two non-reproduced failures in
volume-cycle setup and F2 target selection. The isolated checks passed and the
final complete matrix passed; this does not claim their timing root causes were
fixed or that a baseline F2 failure was established.

Tested binary SHA256:
`6cf8436ffdb94157ea5daa52e71479b3857314fa1b504785e2a726b196795b23`.
Source file-list SHA256:
`ca22bbbad8cfebf95ba7390648aa49a85848065621fbc11c2297358c42375975`.

## Remaining gates and seams

No local full `qa-all` or release was attempted: the parent owns final integration,
protected hosted QA, independent approval, version preparation and publication.
Native BSD/illumos hosts are unavailable here; no native-platform testing is claimed.

Separate GLOBAL-to-local FILE re-entry scope identity remains an explicit later
scope-identity gate. The generic file-controller postaction tail can still advance
panel epochs after other owners captured snapshots; the relog owner must verify
its final controller-return boundary after integration.

No claim is made that unrelated navigation, filtering, watchers, aggregate-to-local
scope identity, or global controller ordering is complete. These remain parent
handoff gates rather than being widened into this paint/selection-seek batch.

Semantic discovery was unavailable: no Serena/jcodemunch tools were exposed, and
`make mcp-doctor` reported both absent. Fallback source search was used under the
repository's complete-failure exception.
