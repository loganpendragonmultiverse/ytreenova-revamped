# Tagged archive moves

Status: In Progress.

Baseline: `1025f1a53f567a9e95d1d2fc0bd199dfbfb6897e`, branch `forge/remote-transfer-outcomes`.

Contract: tagged Move admits writable archive sources through the established file transfer helpers, preserves skipped/aborted entries and their tags, moves only tagged members, and rejects unsupported archive mutation before destination copying.

Inventory: `HandleTaggedMutationDispatchAction` archive admission/capability check; `HandleTaggedMoveAction` source-relative versus real filesystem destination resolution; existing detailed Move source lifetime; PTY archive-to-disk No/Q/Escape through enhanced and legacy Ctrl+N; tagged-only archive-to-logged-archive transfer; read-only archive rejection; full AppState guard and archive/file transfer contracts. Copy implementation, archive probing, relog, directory transfer policy, and unrelated action metadata remain outside this owner boundary.

Baseline runtime: six No/Q/Escape enhanced/legacy cases fail at the absent MOVE prompt; read-only format case fails at the absent truthful rejection. The eighth logged-destination case initially used the wrong test prompt label and was corrected to the existing `Log Path:` contract before implementation.

## Scope reconciliation and evidence

The dispatcher admits `ARCHIVE_MODE` only for the tagged Move case and rejects a source lacking `ARCHIVE_CAP_MOVE` using the established single-file error before requesting a name or destination. The tagged move helper uses the same archive filesystem-path resolution as the single-file helper. No action metadata changes are needed: the existing tagged Move action already belongs to the filesystem mutation transition and write set.

The GNU `ar` fixture initially produced entries with mode `0644` and no regular-file type, which the existing archive loader omits. That is an independent archive parsing gap, reported to the parent without changing this boundary. A valid typed AR regular member with mode `100644` exercises the read-only capability rejection. After correcting that fixture, its test was rerun against the unchanged baseline dispatcher and failed at the absent rejection (6.03s). The AR fixture includes format-required odd-byte padding.

Clean build passed using the dependency include/library flags recorded in the transfer source-preservation checkpoint. Final binary SHA-256: `31db6d4388e8a13f3781a2bafb4ed878ac263c11d9ac94f3d4ab823f85e5e6c2`.

`make qa-code-quality` passed with no new suppressions, budgets, skips, or allowlist changes. Existing archive copy and detailed move implementations, capability probing, relog, and unrelated dispatch cases remain unchanged. Logged archive transfer is covered without replacement conflicts; archive-destination conflict policy remains owned by the parent's separate wave.

Final focused command (venv active, host permissions, dependency include/library environment set):

```sh
pytest -q tests/test_archive_tagged_move.py tests/test_transfer_outcomes.py tests/test_appstate_contract_guard.py tests/test_fileops_integrity.py tests/test_archive_write_parity.py
```

Result: **794 passed in 78.16s**. Independent read-only review: **eight new archive terminal cases passed in 11.65s** against the matching final binary, and no concrete new finding in the dispatcher change. `git diff --check` passed. Local implementation and independent scoped audit are completed; integration remains In Progress.

Integration dependency: the existing single-file archive transfer helper has an unsafe same-archive same-member move path. Tagged Move now admits archive sources through that helper. The parent owns the archive destination/self-member guard; integrate that guard and run combined same-member/tagged regressions before release. This scoped worker did not change copy or archive capability policy to avoid conflicting ownership. Ordinary GNU AR untyped-member omission also remains a separate parser limitation.

No full pytest, staged installation, hosted CI, non-Linux host verification, push, PR, or publication was performed by this worker. Those gates remain coordinated by the parent.
