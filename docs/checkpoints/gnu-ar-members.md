# GNU AR member types

Status: In Progress.

Baseline: `bc960c2fde8d5db16e3130acb6313b41948f2bcf`, branch `forge/remote-transfer-outcomes`.

Contract: ordinary GNU AR file members with permission-only mode fields are regular files for listing and extraction; explicit entry types and untyped entries from other formats retain their existing handling. Archive mutation capabilities and unsafe-path validation remain unchanged.

Inventory: canonical private AR-only missing-type normalization; `copy_stat_from_entry` and archive logging; node and tree extraction type gates; raw entry extraction (already type-independent); real GNU `ar rcs` member listing/F7/copy-out; read-only single/tagged mutation rejection; binary node/raw/tree backend extraction; untyped non-AR rejection; archive symlink/directory/path-safety and transfer parity regressions. Copy, capability probing, dispatch and relog modules are outside this boundary. No public header change is required.

Causal coverage gap: the older read-only AR UI test exercised directory action rejection while its ordinary AR members were absent from the tree, so it never established browsability or file transfer. The typed AR fixture remains valid evidence for capability dispatch, but does not cover GNU AR permission-only headers.

Baseline regressions: `pytest -q tests/test_gnu_ar_members.py` produced **three failed, three passed in 5.80s**. Missing GNU AR listing and node extraction failed; raw extraction and non-AR rejection controls passed. The preliminary GNU `ar rcsP` subtree case failed because this host's libarchive rejects its preserved-path string table, so that result is not proof of the missing-type defect. The tree case now uses an AR BSD extended-name header with missing type; rerunning that corrected case against the unchanged source failed in **0.59s**. The strengthened existing read-only UI test also failed at absent member visibility in **3.79s**.

## Validated local behavior

`ArchiveEntryFileType` is private to `archive_read.c`. It returns a regular type only when the existing type is missing and the libarchive format base is AR. Logging/stat normalization and node/tree extraction share that classification; explicit types and all other formats retain their existing classification. Raw entry extraction is already independent of entry type and is intentionally unchanged. The source archive capability probe and path validation are unchanged, and no public header is modified.

Clean build passed with the dependency flags recorded in the transfer source-preservation checkpoint. Binary SHA-256: `0b37b306830159ba5943dddc722e361b716dfdb5f839275296d74edb0ad56183`.

Focused validation (host permissions, venv active, dependency include/library environment set):

```sh
pytest -q tests/test_gnu_ar_members.py tests/test_archive_ui.py::test_read_only_archive_hides_mutations_and_rejects_move tests/test_archive_ui.py::test_archive_internal_path_trust_rejects_unsafe_members tests/test_archive_ui.py::test_archive_traversal_rejection_tree_load_filters_unsafe_variants tests/test_archive_ui.py::test_archive_internal_path_trust_trailing_slash_empty_dir_visible tests/test_archive_ui.py::test_archive_f7_preview_renders_member_content tests/test_archive_backend.py tests/test_archive_write_parity.py tests/test_appstate_contract_guard.py
make qa-code-quality
```

Results: **792 passed in 56.73s**; strict quality passed without suppression, skip, budget, or allowlist changes. The non-AR CPIO controls were subsequently strengthened to use a valid nested member plus trailer, so both node and tree cases fail if missing types from all formats are accidentally treated as regular. The final ten new cases passed in **4.01s**, and strict quality passed again. `git diff --check` passed.

Inventory reconciliation: actual GNU `ar rcs` member presence, F7 preview, exact copy-out bytes, read-only mutation rejection, raw/node binary extraction, AR BSD subtree extraction, non-AR type rejection, unsafe AR paths, explicit TAR symlinks/directories, existing archive backend/write parity and AppState contracts are addressed. Copy, capability probing, dispatch, relog, and public headers remain intentionally unchanged. GNU preserved-path string-table compatibility remains dependent on the host libarchive and is outside this missing-type fix.

No full pytest, staged install, hosted CI, non-Linux verification, push, PR, or release was performed by this worker. The parent owns those integration/release gates.

Independent read-only audit: **eleven cases passed in 5.05s** (the final ten new cases plus the strengthened existing read-only UI case) against the matching final binary. Source review confirmed AR-only missing-type normalization, shared logging/node/tree classification, and unchanged raw extraction, capabilities, and path validation. No concrete safety, lifetime, or type-handling finding remains in this scope. Local implementation and scoped independent audit are completed; integration status remains In Progress pending the parent's merge and release gates. This local audit is not release approval.
