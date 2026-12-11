# Transfer source preservation

Status: In Progress.

Baseline: `d60e8d22c6e715062ff7eabe95fdd957312d4c67`, branch `forge/remote-transfer-outcomes`.

Contract: only an applied copy may remove a move source; skipped, aborted, and failed transfers retain its live source identity. Applied tagged moves leave the current source list and rely on the existing final rebuild for inclusion.

Inventory: `CopyFile` compatibility wrapper and detailed copy outcome; archive copy-then-delete move path; `MoveFile` source lifetime output; `MoveTaggedFiles` walker output; existing count ownership guard; nine PTY regression cases including archive No/Q/Escape, tagged skip/abort/error, skipped midbatch visibility, and applied midbatch removal. Unchanged: transfer ownership, dual preview, relog, archive dispatcher, archive destination replacement policy, final local/global rebuild.

Baseline build passed with remote dependency include/library paths. `pytest -q tests/test_transfer_outcomes.py`: 2 failed, 7 passed (16.66s). Archive No changed the source hash; tagged skipped source disappeared while the next conflict waited. Applied tagged midbatch removal passed.

## Validated implementation

Local implementation and independent audit: completed. Integration status remains In Progress pending the parent branch and hosted merge gates.

`CopyFileDetailed` returns `COPY_APPLIED`, `COPY_SKIPPED`, `COPY_ABORTED`, or `COPY_FAILED` through a named `CopyRequest`. The existing `CopyFile` compatibility wrapper still maps applied/skipped to zero and aborted/failed to minus one. Archive copy-then-delete removes its source only after an applied copy. Existing callback and per-batch mode ownership is preserved.

`MoveFile` initially returns the original live source, clears it immediately after removal, and retains its historical live destination output when available. The internal detailed move also reports an explicit source-removal flag. The tagged walker uses that flag: a destination allocation can reuse a freed source address, so pointer equality cannot establish source lifetime. Applied entries leave the transient source list; skipped, aborted, or failed entries remain. Existing final rebuilding still determines local/global inclusion. Existing destination bookkeeping is extracted unchanged into `MoveLogDestination` to meet the strict function-size budget, and the ownership guard follows that helper.

Final clean build:

```sh
make clean
make -j4 CPPFLAGS=-I$PWD/.remote-deps/root/usr/include LDFLAGS="-L$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu -Wl,-rpath,$PWD/.remote-deps/root/usr/lib/x86_64-linux-gnu"
```

Passed. Binary SHA-256: `b82dccc5b289dfbbacf09bdb520ed423d50038ec77758a84c05c029cf4398b75`.

Final focused validation (venv active; host permissions; `C_INCLUDE_PATH` and `LIBRARY_PATH` set to the same dependency roots):

```sh
pytest -q tests/test_transfer_outcomes.py tests/test_appstate_contract_guard.py tests/test_fileops_integrity.py tests/test_archive_write_parity.py
make qa-code-quality
```

Results: **786 passed in 65.08s**; strict code quality passed without new suppressions, budget changes, or allowlist changes. `git diff --check` passed. Independent read-only reviewer: **nine terminal cases passed in 12.25s** against the matching final binary; no remaining concrete ownership, security, memory, FD, or process finding. The applied-view test captures the screen once and checks the original fixture identity, preserving the supplied regression behavior.

Inventory reconciliation: detailed copy outcomes, legacy compatibility, archive copy-then-delete, source lifetime output, transient tagged membership, actual count ownership guard, and all nine runtime regressions are addressed. Transfer context/flags ownership, final rebuilding, dual preview and relog are intentionally unchanged. Archive tagged dispatch and archive destination replacement prompts remain separate owner boundaries. No full pytest, staged install, hosted checks, native non-Linux testing, push, PR, or publication was performed by this isolated worker; the coordinating parent owns those remaining integration/release gates.
