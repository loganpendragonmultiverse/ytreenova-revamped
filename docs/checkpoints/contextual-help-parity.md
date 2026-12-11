# Contextual help and effective keys

## Inventory and behavioral contract

Footer and contextual F1 describe the effective commands of the invoking pane,
including remapped keys and capability-specific preview chords. Input precedence
and command dispatch remain unchanged.

The current legacy F7 footer advertises Ctrl+N for tagged Move although that chord
scrolls the preview. The enhanced protocol Ctrl+M still dispatches tagged Move.
A read-only entrypoint reproduction was one failure and two passes.

Affected surfaces: display.c ResolveFooterCommandSpec and help label overrides;
runtime_help.c authored text parsing/command availability; UI help contracts;
authored English/German contextual topics and generated projections.
Regression surfaces: disk/archive, read-only archives, legacy/enhanced protocol,
remapped builtins and custom commands, translated/narrow help, return selection.
The initial preview correction suppresses only the unavailable secondary hint;
primary Move and all actual input behavior remain as before.

Dynamic authored action-key slots, shared-topic default wording and validation
are pending a separate concrete parser design. No global text substitution or
retired generated command list will be introduced.

## Preview hint checkpoint

Regression test: `tests/test_preview_hint_dispatch.py`. On unchanged root
entrypoint binary, the missing-hint contract failed while legacy scroll and
enhanced tagged Move passed: **one failed, two passed in 2.12 seconds**
(`/tmp/ytnova-preview-hint-current-red.log`). The fix clears only the secondary
Move hint for a legacy preview; primary Move and every input path are unchanged.
After a clean build, preview/Control/footer/protocol tests passed **48 tests in
23.11 seconds** (`/tmp/ytnova-preview-hint-focused.log`). The exact three
regressions passed again in **2.16 seconds**. Full code-quality and unchanged
resilience classifications passed, with no new allowances.

Dynamic F1 key parity and the wider UI/help family remain open. No release or
full-suite readiness is claimed by this small, independently reviewable fix.
