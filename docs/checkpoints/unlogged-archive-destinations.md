# Explicit archive destinations before mutation

Status: scoped implementation, final local validation and independent audit complete.

Baseline: `6cf35e0d72ba1f0b0be16e3264bc5be816b0ae31` on `forge/remote-conflict-compare`, worktree `/workspace/scratch/bca5263b0a9b/ytreenova-conflict-compare`. This is a distinct follow-up to the completed pending-pair comparison/facts unit.

## RED evidence and contract

The original three active unlogged disk-to-archive Move regressions remain in `tests/test_unlogged_archive_move.py`. Expanded actual-entrypoint tests on the frozen baseline produced **14 failed, one passed in 79.67s** (`/tmp/unlogged-archive-red.log`). Unlogged disk Move never reaches the overwrite decision. Nested unlogged archive Copy/Move is rejected by the prompt adapter before the command can classify it; inserts and replacements consequently cannot complete. The existing read-only Copy route is the passing control. No tests are skipped.

The approved contract is to classify the explicit destination before any directory creation or command mutation, with one shared implementation for Copy and Move. A normal missing filesystem directory remains a filesystem destination. An existing regular-file ancestor must be a readable archive; failed archive probes, special files, broken symlinks, unreadable paths and unsafe internal suffixes fail rather than falling back to mkdir. Classification uses content and owned paths, never extensions, CWD changes, volume loading or registry mutation.

## Reconciled implementation inventory

- `TransferArchiveDestination` owns the canonical backend container path, requested logical root, validated member-directory suffix and canonical probed capabilities. `TransferResolveArchiveDestination` bounds path copying and shrinks its component walk; failed outputs are initialized deterministically. A provided archive owner must match the logical root and current container identity. Direct noncanonical internal `.`/`..`, empty segments and backslash forms retain the existing validator's rejection policy.
- `PromptCopyMoveDestination` is an adapter to that shared classifier before its existing realpath/ensure path. Its six filename-pattern caller blocks are unchanged. Classification business logic lives in `src/fs/transfer_destination.c`, outside input handling.
- Copy's two pathcopy preparers construct the destination and defer directory creation to the existing final filesystem ensure, after typed classification. The archive core uses the validated member suffix and the existing capability, collision, same-member, writer and regular upsert owners. Missing ADD capability is rejected before the overwrite callback.
- Move resolves before its filesystem ensure and routes archive targets through existing CopyDetailed/MoveCopyThenDelete. The existing explicit APPLIED outcome is still the only condition that permits source deletion; skips, aborts and failures preserve the source. The legacy target-stat bookkeeping is extracted without changing its ownership or disk policy.
- Copy binds archive cache/progress updates only to the actual canonical publication owner. It prefers a validated existing owner, otherwise performs a read-only lookup among loaded archive volumes. Canonical path equality and current device/inode are both required. Rewriting one hardlink spelling replaces that named path, so inode equality alone would incorrectly update an unchanged sibling. A symlink spelling resolves to the actual publication path and updates that owner; the requested logical label remains intact.
- `Archive_ProbeCapabilities` now checks its first header status before publishing BROWSE/COPY_OUT flags. Previously a corrupt PK header could receive read capabilities after `archive_read_next_header` failed. Only OK/EOF are accepted; WARN/error outcomes now return zero capabilities. Format/filter/writer capability detection is unchanged. Callers include ReadTree capability initialization and archive Add/Delete/Rename/tree-write checks, as well as the shared resolver. Empty TAR/ZIP, ordinary read-only GNU AR and typed CPIO controls exercise the real canonical function, rather than the backend driver's deliberately stubbed capability function.
- Authored English/German copy/move target help and the English manual describe regular-file transfers into writable logged or unlogged archives and nested member directories. Generated runtime and manual/usage projections are included. No generated-name choice is introduced.

## Focused evidence

The original 15 actual transfer cases first passed **15 in 12.55s**. The classifier/error and normal missing-directory controls then passed **29 in 14.56s**. Alias, owner, valid-format and corruption controls passed **42 in 25.13s** before subsequent boundary additions. The direct broken-symlink classifier test reproduced **two failures in 1.11s** before classification was tightened to distinguish an existing dangling link from an absent directory.

Two fixture corrections strengthen the final tests without changing product behavior: archive size attributes allow the supported human-readable `B` unit, and tagged selection follows the existing tag-and-advance action. Explicit known source endpoints exclude the harness's generated `.config` directory; an actual untagged source and archive member are now checked unchanged. The final tagged No/Q/Esc/All subset passes **four in 4.85s**. File pathcopy tests exercise both disk and archive source preparers into unlogged nested targets.

The final corpus has 21 classifier/backend-owner cases and 34 actual-entrypoint cases: preserved unlogged Move comparison/facts REDs; nested Copy/Move No/Q/Esc with exact-pair J; insert/replacement with exact archive member sets and later-log F7; read-only and corrupt rejection with source-action resumability; normal filesystem creation; symlink actual-owner cached size/preview; hardlink sibling cached size/preview and unchanged bytes; alias same-member rejection; same-archive rename Move with the new member live in cache; archive-source nested comparison; tagged one/all/cancel with untagged preservation; and both file pathcopy paths.

Final clean build succeeded with dependency-qualified CPPFLAGS/LDFLAGS. Frozen binary SHA-256: **937cf89fa8e2596d66dd74bcef287ce75801942f46c762863abe403fab9342f9**. `make qa-code-quality`, help generation/drift and `git diff --check` pass without new exceptions, suppressions or budgets. The broader focused archive/AppState/help run completed as recorded below; independent final source/runtime review completed as recorded below.

## Separate findings and limits

Strengthening a cache test exposed an unrelated split close abort: active archive on the right, unrelated disk volume on the left, F8 close calls DonatePanelState with different volumes. A minimal no-transfer actual PTY regression at `/tmp/test_ytnova_split_close_baseline.py` independently reproduces on an isolated exact baseline checkout `6cf35e0`, binary `865dca92ece316296cf66039c25687590455bc95ada67038f244e0f80ac85edd`: **one failed in 6.39s**, `/tmp/split-close-baseline-red.log`, assertion at `panel_anchor.c:670`. The assigned split-state owner received the test and evidence. This unit does not modify panel donation; alias cache tests verify their owning pane directly through attributes and F7.

This classifier does not provide an atomic archive transaction across concurrent external writers, a batch recovery protocol, generated names, universal deadline/cancellation support for all backend helpers, or distro/native-platform acceptance. The parent retains those gates, full pytest, hosted CI and release approval. No push, publication or version change occurs in this unit; the existing release and command are preserved.


## Final local gate

On frozen binary `937cf89fa8e2596d66dd74bcef287ce75801942f46c762863abe403fab9342f9`:

- `C_INCLUDE_PATH=$PWD/.remote-deps/root/usr/include LIBRARY_PATH=$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu pytest -q tests/test_transfer_destination.py tests/test_unlogged_archive_move.py tests/test_overwrite_conflict_compare.py tests/test_transfer_outcomes.py tests/test_archive_tagged_move.py tests/test_archive_cache_upsert.py tests/test_gnu_ar_members.py tests/test_archive_ui.py tests/test_archive_write_parity.py tests/test_archive_backend.py tests/test_appstate_contract_guard.py tests/test_security_tempfiles.py tests/test_help_generator.py tests/test_help_source_schema.py`: **1021 passed in 272.30s**. Log `/tmp/unlogged-resolver-final-broad.log`.
- Explicit nested original-time assertions were then added to the existing cases: disk source versus old archive member reports destination older; archive source/member timestamps both zero report the same original time, rather than a staging-file timestamp. `pytest -q tests/test_unlogged_archive_move.py -k 'nested_archive_conflict or archive_source_to_unlogged_nested'`: **eight passed, 26 deselected in 7.93s**. Product source and binary remain unchanged.
- `make qa-code-quality`: passed (`/tmp/unlogged-resolver-frozen-quality.log`), including real source-owner guards, generated help drift and fully reconciled test-contract inventory. No allowlist or budget changes.
- `make help-assets`, `make qa-help-assets`, `git diff --check`: passed.

The parent was informed that the new adding-files capability message and the pending-conflict dialog catalog entries require runtime locale reconciliation during UI integration; authored English/German help is included here. Independent final source/runtime audit passed as recorded below. No local result is represented as hosted CI, platform certification or release approval.


## Independent final gate

The independent read-only reviewer matched the frozen source/test hashes and binary `937cf89fa8e2596d66dd74bcef287ce75801942f46c762863abe403fab9342f9`, inspected the implementation/help/ownership diff, and independently ran the complete final resolver corpus: **55 passed in 45.80s**. No remaining concrete defect was found in this scoped classifier, owner binding, regular archive transfer or APPLIED-only deletion behavior. The three original active unlogged Move REDs are closed by the runtime suite, including nested facts, cancellation and tagged selection outcomes.

The separate baseline-confirmed F8 close abort remains with its assigned owner. Concurrent-writer CAS, general helper deadlines, batch recovery, generated names, runtime catalog integration, native platforms, hosted full QA and release approval remain explicit gates outside this local commit. The reviewer approved proceeding with the parent-authorized local commit; no push or publication is performed.
