# Controller terminal capture

The legacy `YtreeNovaController` must feed every decoded PTY read into its
screen model exactly once, including output consumed by direct `child.expect()`
calls. Polling must still mirror bytes into pexpect's buffers so mixed callers
can find output already observed by a screen predicate. Debug logging stays
independent of screen parsing.

The complete run on `28b6f109657f00adb1ac0690569a7bd0929dc6ba` ended with
1818 passes and one failure in 1284.01 seconds: same-archive copy completed with
the expected two members and payloads, but its destination row was not observed
by the controller. A bounded diagnostic reproduced that failure on its sixth
attempt; the process was alive and the controller showed a stale disk-file row
with an archive footer. Nineteen focused archive-cache checks also passed.
The specific full-run failure's causality remains unclassified; the separate
capture defect below is demonstrated directly.

Two generated-terminal regressions failed on the original helper: direct
expect reads lost the initial frame before an incremental update, and a later
expect read failed to reach the screen after polling. Their RED is retained at
`/tmp/ytnova-controller-capture-red.log`.

The fix uses pexpect's public `logfile_read` observer as the single screen-feed
owner. Polling retains buffer mirroring and no longer feeds the screen twice.
A third generated-terminal test requires a printable append exactly once,
including after buffered expect replay. Restoring the extra polling feed
failed that control with two copies instead of one; restoring the reviewed
helper passed all three tests. The valid receipts are
`/tmp/ytnova-controller-double-feed-red.log` and
`/tmp/ytnova-controller-capture-final-green.log`. An initially incomplete append
fixture is retained in explicitly named `invalid-append-fixture` logs and is
not used as proof.

Independent review passed all three cases in 0.80 seconds. The actual staged
`/tmp/ytnova-stage-packaging-compare.ZNGJ0v/usr/bin/ytnova` then passed all nineteen
archive-cache cases alongside the three helper cases: 22 passes in 29.98 seconds
(`/tmp/ytnova-controller-capture-staged.log`). Code quality passed
(`/tmp/ytnova-controller-capture-quality-final.log`). Its existing canonical
wait-loop classification only moved from line 79 to 91; all 1371 dispositions,
reasons and owners are unchanged. Six test modules directly use this controller;
the inventory is `/tmp/ytnova-controller-affected-files.txt`.

No C source, runtime binary, product assertion, timeout, skip, CI policy or
release version changed. Executable SHA256 remains
`ba3f27688fa74c7d7ee4c1d433e8bdd87d3739c14150f01fdd5f196820e873df`.
Full composed validation remains pending for this helper repair; the previous
failed complete run is retained and is not described as passing.

The complete run on `756b387ac923e160b9f8099f1679a269436e832b` passed 1821
cases and failed one existing navigation observation in 1288.74 seconds
(`/tmp/ytnova-packaging-compare-full-capture-fixed.log`). The earlier archive-copy
case and all three capture regressions passed. The remaining test used a DIR
footer snapshot, while its immediately following diagnostic screen already
showed FILE mode and `child.txt`. Its separate TUI harness is unaffected by this
capture repair. A reviewed test-only correction now waits for its existing H/I/J
footer predicate within the same 0.4-second bound, retaining the original
assertion. All 44 affected archive-exit/navigation cases passed against the
actual staged binary in 33.27 seconds; code quality passed. No subsequent
complete-suite pass is claimed. See the release ledger for the combined gates.
