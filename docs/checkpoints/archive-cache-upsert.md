# Written archive member cache

Status: In Progress.

Baseline: `3a4441cbc9c44b059d8c5c119955db75b343ed18` (parent replacement-guard commit `70c6495` cherry-picked onto the AR member branch), branch `forge/remote-transfer-outcomes`.

Contract: an accepted member replacement publishes one cached logical member with current typed metadata and correct directory/volume counters; all borrowed pane references remain live, and tags, selection, filters and focus retain their owners. New members increment counts once. Archive read-time duplicate-header policy and overwrite decisions remain unchanged.

Inventory: post-write `CopyTryArchiveDestination` bookkeeping; canonical regular-file archive cache upsert with explicit stat metadata; retained in-place payload identity and all pane/Git non-owning FileEntry references; total/matching/tagged/member counters; symlink allocation and source metadata; actual accepted Copy/Move runtime with physical hashes and logged/F8 inactive target; same-archive different-member transfer and existing self-transfer rejection; focused direct cache invariants plus archive/AppState gates. No rendering, input, progress callback, or source deletion may occur inside entry replacement. Ambiguous read-time duplicate archives and overlapping tagged source/destination batches remain distinct policy gates.

## Root cause and bounded implementation

The baseline accepted replacement wrote one physical member but appended a second cached member and incremented its member/file counters. The actual file Copy/Y regression failed at **two cached logical rows rather than one in 2.94s**. Its earlier generic stats-label wait was not a valid reproducer because partial redraw can omit the label; the final assertion counts semantic member rows without fixed screen coordinates.

`ArchiveUpsertFileEntry` validates its archive owner, tree, regular type, size and internal path. Replacements update the existing `FileEntry` in place: the logical name is unchanged and regular metadata needs no extra trailing allocation. No borrowed pointer is freed or rebound, and tagged/matching flags remain unchanged. Total, matching and tagged byte deltas are checked and committed through the existing payload owners. File/member counts remain unchanged for replacement; new members increment once, including matching and implicit-directory counts. New counter additions are bounded. The replaced member's packed-size cache is invalidated.

`CopyTryArchiveDestination` uses that helper only for an actual logged archive owner, rather than a containing disk volume. The unlogged-archive UI regression was already green before that guard because later filtering rebuilds disk metadata; it is not claimed as an additional runtime-red bug. A direct owner-rejection case protects the explicit API boundary.

Source inspection confirmed that `ArchiveWriteFilesystemEntry` already rejects nonregular file transfers. Consequently, the suspected symlink path-buffer read is unreachable after a successful current writer call; no confirmed overread is claimed. Copy now performs the same regular-type check before invoking the rewrite. Real symlink Copy/Move tests preserve source, link target, and destination archive bytes. Symlink archive-file transfers remain unsupported; this change does not claim to add support. An already cached symlink replaced by a supported regular file retains its allocation and safely ignores old trailing link data.

Replacement has no rendering, input, or progress call path: its private implementation receives only the live entry, new stat and owning statistics. The direct driver checks both pane arrays and Git cache references immediately after the API, before any UI flush. No action or owner metadata expansion is needed: only the existing shared volume payload owner changes, with no new pane-state writes.

The source read-time insertion/duplicate-header policy is unchanged. Ambiguous existing duplicate-header archives and overlapping tagged source/destination batches remain separate parent policy/recovery gates; this patch does not claim batch atomicity.

Final clean build passed with the dependency flags in the transfer source-preservation checkpoint. Binary SHA-256: `742c5253a791f0a40771849da718c867268c710aecf63d23cca1a2246e9b176b`.

The focused cache set passed **fourteen cases in 19.21s** before the final new-insertion bounds helper. Strict `make qa-code-quality` passed on the final source without suppressions, skips, budgets or allowlist changes. Subsequent validation is recorded below.

## Final local validation

With the venv active, host permissions, and the established dependency include/library environment:

```sh
pytest -q tests/test_archive_cache_upsert.py tests/test_archive_write_parity.py tests/test_archive_tagged_move.py tests/test_transfer_outcomes.py tests/test_archive_conflict_probe.py tests/test_archive_backend.py tests/test_gnu_ar_members.py tests/test_appstate_contract_guard.py
make qa-code-quality
```

Earlier results before the directory-capacity correction: **834 passed in 111.94s**; strict quality passed; `git diff --check` passed. That earlier cache set included fourteen cases: actual logged replacement; seven direct payload/identity/count cases (regular, shrink, empty, cached-link-to-regular, filtered, unsupported new link, wrong disk owner); unsupported symlink Copy/Move; inactive F8 tagged target preservation; same-archive different-member Copy/Move; and unlogged target disk-cache preservation.

Inventory reconciliation: post-write upsert, supported type validation, retained references before any flush, stat refresh, total/matching/tagged byte deltas, new file/directory/member counts, actual logged/F8/same-archive entry points and source/destination payloads are addressed. Existing No/Q/Escape/All and self-transfer policies are unchanged and covered by the affected suite. Read-time duplicate-header policy and ambiguous archive/batch recovery semantics remain intentionally separate parent gates.

No full pytest, local full QA, staged install, hosted CI, non-Linux verification, push, PR, or publication was performed by this isolated worker; those remain parent-owned integration/release gates.

## Directory capacity boundary

Independent review supplied a synthetic direct-API reproducer with `disk_total_directories == UINT_MAX`. Creating an implicit parent directory wrapped that counter, despite the file/member/byte checks. This was a narrow count-boundary miss in the insertion preflight, not a normal-runtime archive reproducer.

The preflight now walks cached parent components and counts every missing directory before insertion. It rejects insufficient capacity without creating partial parents, allows the last available slot, and allows insertion into an existing directory when the directory counter is saturated. Four direct cases cover those boundaries, including a two-missing-components/one-slot rejection. Assertions use the host C unsigned-int limit. The final nineteen cache cases passed in **24.74s** against the final clean build. The explicit tagged Copy/All case verifies both existing archive members are replaced exactly once and both source payloads remain unchanged.

Strict quality passed again on the final directory-capacity implementation with no suppressions or metadata expansion. Subsequent validation includes the corrected preflight and visible failure reporting.

## Final reviewed snapshot

The early unsupported-type check initially omitted the writer's existing visible failure report. Independent review identified that reporting regression. It now routes the same `ARCHIVE_STATUS_ERROR` message through the established callback before cleanup/finish. The unsupported source tests require the reported failure and unchanged source/link-target/archive bytes; supported types and confirmation policy are unchanged.

Final clean build binary: `742c5253a791f0a40771849da718c867268c710aecf63d23cca1a2246e9b176b`.

The complete affected command above passed **839 tests in 115.56s** on this final source, including all nineteen cache cases. Strict `make qa-code-quality` passed; `git diff --check` passed. No suppression, skip, budget, allowlist, action write-set, or owner metadata expansion was added.

Independent read-only audit: **nineteen cases passed in 24.50s** on the directory-boundary build, including All and inactive F8 behavior. The final failure-reporting delta was separately source-reviewed and its **two unsupported-source cases passed in 4.61s** against the matching final binary. The reviewer's private saturated-directory probe now rejects with unchanged counter and no partial tree/file mutation. No concrete finding remains in this regular post-write upsert scope. Ambiguous read-time duplicate archives, overlapping batch semantics, and bounded helper/recovery policy remain explicit separate parent gates.

Local implementation and scoped independent review are completed. Integration status remains In Progress pending the coordinating parent's hosted checks, protected review, merge, and release gates. This local review is not release approval.
