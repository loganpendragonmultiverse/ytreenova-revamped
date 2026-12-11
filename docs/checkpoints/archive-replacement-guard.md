# Archive replacement decision guard

Base: corrected transfer outcomes plus the independently reviewed tagged archive
Move dispatcher. This wave prevents unapproved file-member replacement. It does
not complete every archive conflict or cache-consistency requirement.

## Evidence

Before the guard, both disposable terminal cases failed in 8.88s: Copy replaced
the existing member with SOURCE_REPLACEMENT_IDENTITY without prompting; Move
also removed the disk source. Log: `/tmp/ytnova-archive-conflict-base-red.log`.

The archive probe has explicit present/absent/error/cancel outcomes. It reads
regular container descriptors without extracting data, recognizes the rewrite
owner's single `./` alias, detects implicit directories, rejects ambiguous exact
duplicates, and fails closed on invalid input/header streams. FIFO input cannot
block its open. Descriptor/reader resources are released on every path.

Before Archive_AddFile, the copy owner now invokes the ordinary overwrite
callback with a logical destination identity. No/Quit/Escape preserve the
container and source. Explicit archive skip/abort outcomes propagate through the
detailed transfer API; Move deletes only after applied. A same-container inode
and same-member check rejects self-transfers before rewriting. Directories and
unsupported member types cannot be replaced as files. Without a callback,
replacement requires an explicit existing All policy.

## Validation

- Probe initial missing-API red: six compile errors; implementation green: seven
  tests passed in 1.85s. Independent probe: seven passed in 1.93s; additional
  truncated-header/payload checks failed closed.
- Initial Copy/Move No terminal green: two passed in 5.03s.
- Archive parity, No/Quit/Escape, single self-transfer, probe and detailed outcome
  matrix: 38 passed in 54.38s.
- Combined tagged archive dispatch, tagged self-transfer/tag retention, archive
  parity, probe and detailed outcomes: **47 passed in 62.39s**.
- Independent new runtime/probe matrix: **15 passed in 20.93s**; no concrete new
  source finding in the unapproved-replacement guard.
- Complete `make qa-code-quality` and `git diff --check` passed. No new
  suppressions, budgets or allowlist entries.

## Remaining gates

Accepted replacement still uses the inherited append-only cached-entry path:
InsertArchiveFileEntry can duplicate the cached row and counters, although the
physical archive contains the replacement. A separate canonical upsert/count
wave is required. This checkpoint does not claim accepted-replacement parity,
conflict comparison, generated names, or complete batch policy.

Cancellation is checked at header boundaries; archive open/data skipping and
compressed work have no absolute execution deadline. The container is reopened
by the rewrite owner after preflight, so identity/race protection remains a
part-seven gate. Member/source symlink bookkeeping requires further parity
coverage. New diagnostic catalog consolidation belongs to the translation wave.

The frozen root full run on 15fc359 (before this wave) reported 1527 passed and
four failures in 899.28s. Two preview security source checks require migration to
the actual cache owner; path-copy and dotfile tests are under baseline replay.
The exact hosted-version whole-tree cppcheck gate on that root commit passed.
No full-suite, hosted-CI, native BSD/illumos or release claim is made here.
