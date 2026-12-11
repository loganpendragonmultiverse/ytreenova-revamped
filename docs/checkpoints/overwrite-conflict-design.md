# Pending overwrite decisions

Status: J/facts local implementation and independent audit complete; unlogged Move remains a separate required wave.

Implementation baseline: `5109bb72466fa123d534ef4d00c9432f41bbbd50`, branch `forge/remote-conflict-compare`; clean binary SHA-256 `e234439c8673a69817145c63684f1d015310d9c22fc8bfd402acc62b6012ccd6`. The test-only draft was first reproduced on the earlier cache branch, then carried without product history to this integrated baseline.

The baseline `pytest -q tests/test_overwrite_conflict_compare.py` produced **eleven failed, two passed in 65.73s**: J is ignored for four typed pairs and the tagged case; six archive-related time facts are absent or reversed; both disk/disk time relations pass. Endpoint bytes remain unchanged. The parent approved the J/facts feature wave after that inventory; generated-name mutations remain separate.

## Established behavior and concrete gaps

`UI_AskConflict` in `key_engine.c` accepts Y/N/A/Q/Esc. Y applies one conflict, N skips one, A persists overwrite-all for the current batch, and Q/Esc abort. No J or generated-name choice is currently offered. `BuildConflictDetail` calls `lstat` on two path strings: an archive destination's logical member path is not a filesystem object, while an extracted archive source's temporary mtime is not its original member mtime.

Global J is a selection/target-prompt adapter in `file_compare.c`, limited to disk/user sources. It contains existing FILEDIFF command construction, cwd restoration, archive target extraction, cleanup, and internal comparison launch. `CompareView_Open` takes physical input paths and a separate target label; a typed archive source requires a distinct logical source label too. Calling global J from an overwrite decision would choose a new target or reject the source view, so the pending pair must be passed explicitly.

## Approved comparison/facts contract

The coordinating parent approved J on the exact pending typed pair. It returns to the same unresolved overwrite decision without advancing a walker or changing destination names, tags, selection, focus, or batch policy. Disk and archive-member endpoints carry explicit identity and original metadata. The dialog's newer/older facts describe those endpoints; no automatic newer/older overwrite policy is inferred.

A dedicated transfer conflict module owns dialog/fact/compare behavior; key decoding stays in the input owner. A shared explicit-pair comparison execution seam reuses FILEDIFF/internal behavior, bounded archive staging, temporary cleanup, command quoting, cwd/return behavior and logical labels. The global J target prompt remains an adapter to that shared execution seam.

## Inventory to reconcile

- `ConflictCallback`, `CopyRequest`, `WalkingPackage` copy/move fields, UI wrapper prototypes and call sites.
- Copy disk conflict handling, archive preflight metadata and source extraction; Move filesystem conflict branches and archive copy-then-delete.
- `UI_AskConflict` and factual formatting currently in `key_engine.c`; a dedicated runtime conflict module rather than controller business logic.
- Explicit disk/container/member source and destination identities, stat snapshots and cancellation; no inference from synthetic paths or current inactive selection.
- Compare request/execution staging, source and destination logical labels, FILEDIFF/internal snapshot execution, cwd, temporary ownership, input limits and return to pending decision.
- Same/changed/binary/empty/unreadable comparison failures must return to the decision without mutation. Existing global J, external helper, archive, and source-preservation behavior remains covered.
- Actual disk/disk, archive/disk, disk/unlogged-archive and archive/unlogged-archive conflicts; newer and older facts; single-item and tagged J return; No/Q/Esc/All compatibility and unchanged endpoint bytes.
- Contextual help and key hints must advertise supported live choices; authored `etc/help/f1.en.md` and `etc/help/man.en.md` plus generated assets if behavior changes. Ownership guards follow actual moved symbols.

## Separately approved generated-name design gate

The parent approved G -> one editable per-current-item destination name. The suggestion is the lowest available positive suffix before the final extension (`name.1.ext`); a dotfile with no later extension uses `.env.1`. An archive member stays under its existing parent. Cancel returns to the pending decision, and a tagged batch's original rename pattern remains unchanged.

Generated names are a separate mutation-risk wave. The command owner must rebuild and revalidate the explicit typed destination and enforce atomic no-clobber/retry; probing then using O_TRUNC, rename, or unconditional archive replacement is insufficient. A portable final-publication/container-coherence algorithm must be reviewed before mutation coding. Exact generated-name tests are not encoded in this comparison/facts red phase.

## Implementation boundary

Typed endpoint value records own their disk/container/member paths, logical identity and original stat facts. Command owners construct them explicitly. The conflict callback receives the pair synchronously and can compare it without reconstructing identities from temporary or synthetic paths. Source archive metadata comes from its original member entry; archive target metadata comes from the existing preflight probe. Eager extraction just to display source facts is removed.

`transfer_conflict.c` owns factual formatting and the decision loop. The generic detailed input primitive remains with input handling. `compare_pair.c` owns comparison preparation/execution/cleanup; `file_compare.c` retains global J's target-prompt and existing path resolution adapter. Conflict disk inputs are immutable owned snapshots even for FILEDIFF; global J retains established original disk argv paths. Archive inputs retain typed container/member staging. The view receives distinct logical labels for both sides. Copy/Move filename-building call sites remain owned by the parent's separate capacity-safety worker.


## Validation checkpoint

The supported-route matrix now covers Copy and Move across disk/disk, archive/disk, disk/logged-archive and archive/archive pending conflicts. It also covers tagged Copy/Move without advancing the pending item, empty inputs, binary and oversized failures with temporary cleanup, resize return, and external FILEDIFF helpers receiving owned absolute snapshots. A helper deliberately edits those snapshots; both original endpoints remain byte-identical.

The expanded fixture initially returned from logging an archive to a different disk selection. It now logs the target in the inactive F8 pane and preserves the original source pane explicitly. This supported-route fixture correction is distinct from the unlogged Move dispatcher defect.

- `pytest -q tests/test_overwrite_conflict_compare.py`: **33 passed in 34.52s** on pre-help-generation binary `f59b44b5f3a404993cbbb28085a82c92c0697203aa8886332be13ba7cd55f747`.
- `make help-assets`, `make qa-help-assets`: passed. Only the authored copy/move-targets and comparison topics in English/German contextual help and the English manual are changed; projections are regenerated.
- `pytest -q tests/test_help_generator.py tests/test_help_source_schema.py`: **40 passed in 0.29s**.
- `make qa-code-quality`: passed, including strict C quality, AppState and test-contract checks. No new exceptions or budgets.
- Final documentation-inclusive `make clean` and dependency-qualified parallel `make`: passed. Binary SHA-256 **66582813eb3c8c3c968d81dfa5690bb0ec9161859a44f5345bad0960c085c689**.
- A broader focused run was interrupted by environment recycling at 99 percent with no final summary; it is deliberately not counted as a pass. Its final-build rerun completed successfully as recorded below.

## Required next destination-dispatch wave

`tests/test_unlogged_archive_move.py` retains three separately named active regressions: unlogged disk-to-archive Move never reaches the overwrite dialog, so pending comparison and both original-time relations cannot run. The original expanded matrix reproduced the same missing-dialog route, and a separately recorded base-binary run reproduced it before product changes. These cases are not skipped, and this checkpoint does not declare archive Move parity complete.

Move currently delegates to CopyDetailed only for an archive source or an already logged archive destination. Copy's private archive resolver probes only an exact regular destination candidate, so an unlogged nested archive destination also needs shared classification. The proposed next wave will extract explicit typed archive destination classification for Copy/Move, using existing logged ownership or a content-probed existing archive ancestor and a validated member suffix. The coordinating parent has not yet approved that product algorithm. Capability checks, same-member guards, outcome-based deletion and actual logged-cache ownership must stay with their existing owners. No generated-name mutation is included here.

Full pytest, hosted CI, native-platform and release approval remain parent-owned gates. This local unit does not claim release readiness or a universal atomic archive update protocol.


### Final frozen evidence

On final clean binary `66582813eb3c8c3c968d81dfa5690bb0ec9161859a44f5345bad0960c085c689`:

- `C_INCLUDE_PATH=$PWD/.remote-deps/root/usr/include LIBRARY_PATH=$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu pytest -q tests/test_overwrite_conflict_compare.py tests/test_compare_actions.py tests/test_integrated_compare.py tests/test_security_tempfiles.py tests/test_appstate_contract_guard.py tests/test_transfer_outcomes.py tests/test_archive_tagged_move.py`: **872 passed in 159.26s**. Log `/tmp/conflict-compare-final-focused-recheck.log`.
- Independent read-only source/docs/ownership audit and separate pending-conflict runtime: **33 passed in 35.15s**, matching final binary. No concrete safety, temporary-file, cwd, typed-metadata or ownership defect found. Guard migrations follow the actual moved owners.
- `git diff --check`: clean.

All callback declarations/callers build together; pending facts use original metadata; shared comparison staging owns and releases both inputs; the unchanged global comparison entrypoint and internal provider limits/cancellation, archive cleanup, vi navigation, localization and resize tests pass. Full AppState contracts and previous source-preservation/tagged archive Move regressions pass. Help generation, drift and schema checks pass with the documented choices. No decoder, filename-pattern primitive, log/relog owner, archive overwrite policy, or registry mutation is introduced.

The parent approved the next shared destination resolver algorithm with the independent review constraints after this implementation freeze. That approval does not fold unlogged Move parity or generated-name mutation into this J/facts unit.
