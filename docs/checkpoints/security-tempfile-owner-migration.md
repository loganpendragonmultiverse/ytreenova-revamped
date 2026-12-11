# Temporary-file security owner migration

Status: Completed locally; full release gates remain separate.

Baseline: `15fc359c7866fd1e4291166cfe8952f47776dfac` in the root checkout. This change edits tests and this checkpoint only.

The frozen integrated run had 1527 passes and four failures. Two failures asserted that the removed process-wide preview cache still lived in `view_preview.c`. Local replay of `tests/test_security_tempfiles.py` reproduced exactly those two failures, with five other tests passing. The production owner is now `preview_state.c` and each panel owns its cache.

The migrated assertions require the shared secure creator, panel-state publication, descriptor closure, and unlink on extraction or state-publication failure. Additional scoped checks cover cache invalidation on target/freshness changes, both panel cleanup calls, refresh and normal Quit cleanup before volume teardown. The original execute/view/hex/copy/tagged-view/debug checks remain. Comparison input snapshots, provider capture, and extracted archive comparison members also require their actual creator and cleanup owners.

A production-wide source scan rejects unsafe name-generation APIs and direct opens of fixed `/tmp/ytnova_` paths. It inventories the six existing raw secure creator sites (atomic writes, shared creator, private directories, and startup probing); adding a new raw site fails the test. This does not reject securely randomized `mkdtemp` templates already used by archive directory transfer, or claim that every temporary path follows TMPDIR policy.

Evidence:

- RED: `pytest -q tests/test_security_tempfiles.py`: **2 failed, 5 passed in 0.04s**.
- GREEN: security invariants plus the dual archive-cache lifecycle and integrated archive comparison/provider cleanup cases: **18 passed in 16.80s**. Runtime cases cover normal cleanup, binary/oversized input rejection, provider cancellation/time/output limits, and relative TMPDIR.
- Seven in-memory mutation checks each failed as intended: removed preview shared creation, preview unlink, Quit cleanup, comparison capture unlink; injected unsafe name generation, fixed-name open, and extra raw creator. Production files were never modified for these checks.
- `make qa-test-contract-resilience qa-clean-code`: passed. No resilience baseline edits, suppressions, dispositions, or budgets changed.

Static owner assertions deliberately complement runtime coverage: runtime tests cannot establish global absence of unsafe creation or cover every cleanup branch. They do not claim crash/signal cleanup or close the remaining helper deadline, platform, full-suite, hosted-CI, and independent-review release gates. The other two frozen-suite failures remain with the root coordinator.
