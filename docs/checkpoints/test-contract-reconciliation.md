# Integrated test-contract reconciliation

Baseline source: `5109bb72466fa123d534ef4d00c9432f41bbbd50` on
`forge/remote-comparison`. The tested command was `build/ytnova`, SHA256
`203dd8d870529626f1ae8eff5257266050017d7c1d17ccbb0c46d4683b615ee5`.
This change alters tests and their inventory locations only; the command and
production sources are unchanged.

## Full-run findings

The frozen integrated run completed with **1612 passed, 2 failed in 1130.13s**.
Log: `/tmp/ytnova-projection-integrated-full.log`.

- `test_log_command_on_current_volume_reloads_tree_state` passed its old/new
  directory freshness assertions, then demanded a volume-root selection. The
  actual header retained `active_dir`. That assertion contradicted the authorized
  relog identity-preservation behavior and SPECIFICATION stable-key restoration
  rules (including release/relog). It also required an unclipped absolute path.
- `test_every_control_letter_uses_the_shared_enhanced_decoder` observed all 26
  expected decoded values and EOF, then read `exitstatus=None`. Pexpect 4.9.0's
  `spawn.close()` calls `isalive()` to transfer the reaped process status into
  `exitstatus`; observing stream EOF alone does not guarantee that transfer.
  The common `_finish_probe` helper already closed the child correctly.

The coordinator reported the matching whole-tree cppcheck **2.13.0** gate passed
with exit zero and unchanged flags. Its log,
`/tmp/ytnova-projection-integrated-cppcheck.log`, records the exact command and
`116/116 files checked 100% done`. No new static-analysis run is attributed to
this test-only change.

## Corrections

The relog case now establishes `active_dir` as the selected identity before the
external rename, retains every stale/new tree assertion, and checks the same
selected basename afterward through the existing semantic selection helper.
It does not depend on an unclipped path or fixed screen coordinates.

All five direct EOF sites in the protocol module now close the child before
checking its expected zero exit status. Four sites needed closure; three also
lacked an exit-code assertion. All byte, capability, modifier and decoded-key
checks remain. No sleeps, timeouts, retries, skips or suppressions were added.

## Validation

Commands used the existing root `.venv`, remote dependency include/library paths,
rpath-enabled `CC`, and `YTNOVA_TEST_BIN=$PWD/build/ytnova`.

- Focused pre-edit replay of the two reported cases: **1 failed, 1 passed in
  1.12s** (`/tmp/ytnova-test-contract-red.log`). The relog assertion reproduced;
  the decoder completed normally in this standalone replay. Its full-run failure
  is the lifecycle evidence; a deterministic standalone decoder failure is not
  claimed.
- Same two cases after correction: **2 passed in 1.18s**
  (`/tmp/ytnova-test-contract-green.log`).
- Entire `test_terminal_input_protocol.py`, `test_relog_state.py`,
  `test_relog_unbound_peer.py`, plus the corrected archive-exit relog case:
  **27 passed in 71.36s** (`/tmp/ytnova-test-contract-focused.log`).
- Test-contract resilience regeneration and validation: PASS. All **1373**
  existing records retain identical non-location evidence, ownership,
  dispositions, reasons and removal conditions; only IDs/lines shifted.
- `git diff --check`: PASS. The command SHA256 remained identical afterward.

A new full integrated run remains the coordinator's gate. Focused results do not
replace it or approve merge, publication, or native-platform compatibility.
