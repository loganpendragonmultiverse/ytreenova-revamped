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

Explicit authored action-key slots share the existing footer resolver. They do
not substitute arbitrary prose or restore the retired generated command list.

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

That preview-only checkpoint did not claim dynamic F1 parity or full-suite
readiness. The contextual slot unit is recorded below.

## Authored action-key slots

The current unit uses explicit `{key:context:ACTION_ID}` slots inside authored
inline-code spans. Action IDs come from the existing command model. They are
validated during generation; user-provided shown-key text is inserted literally
once, before wrapping, without Markdown or recursive template interpretation.
Primary and secondary bindings have separate availability: hiding an unavailable
tagged Move line must leave primary Move visible.

Each slot identifies `dir`, `file`, `archive_dir`, `archive_file` or `inherit`.
A topic uses one context. Shared explainers inherit the captured invoking
context; without one, the validated shared actions use their common defaults. A foreign-mode topic uses its own default command-model keys and an
explicit localized defaults notice, instead of applying a FILE remap to a
Directory page. Static function keys and view-number ranges stay authored until
the action resolver actually owns them. The old authored-label override API and
retired contextual-list behavior remain compatible.

The implementation inventory is: generator metadata/schema and action-ID
validation; generated topic context; immutable invocation binding records built
with the existing footer resolver; bounded literal slot insertion and unavailable
leading-row handling in the Markdown parser; English/German topic rows; generated
assets. Tests must cover remapped builtins plus custom-command precedence,
capability-dependent secondary keys, read-only archives, foreign-topic defaults,
link/code/UTF-8 integrity, narrow wrapping/resize, and original selection on exit.

## Effective binding migration inventory

The preserved WIP provides explicit key slots, footer binding snapshots and literal insertion. Its Copy-only entrypoint test passed; a second real FILE case remapped Move to B and assigned the old M key to a custom command. Footer and dispatch opened Move with B, but F1 still advertised M: **1 failed, 1 passed in 11.84s** (`/tmp/ytnova-help-remaining-red.log`). This establishes the authored-hint gap without changing input dispatch.

The bounded migration covers model-owned primary hints in directory/file/archive-directory/archive-file topics, tagged Copy/Move in FILE, and the inherited List Jump explainer. English/German meaning and links stay aligned. Archive writing actions have separate leading rows so the existing capability resolver can withhold unavailable hints. Function keys, view numbers, non-model fixed chords and prompt-local controls stay authored because commands.conf cannot remap them. No command model or binding is added. The default-key notice gains its German catalog entry.

Adjacent verification inventory: remapped/custom precedence on the actual main entrypoint; directory and writable/read-only archive contexts; legacy/enhanced preview secondary Move availability; foreign-topic default scope; literal Markdown-like/UTF-8 shown keys, schema failures, links and narrow wrapping; popup exit selection, terminal widths, translated source/catalog and generated drift. The authored schema documents the existing slot syntax.

Closure inventory: all **78** model action/context pairs are slotted in the four main pages (DIR 22, FILE 23, ARCHIVE_DIR 17, ARCHIVE_FILE 16). Fixed function keys, view numbers and actions outside the command model remain authored; no unsupported key model or capability was added. The existing custom-command precedence and selected-file input path are unchanged. Archive rows retain selected-file versus directory tagging scope.

Additional REDs: locale action ownership drift was accepted before validation (**1 failed in 0.04s**, `/tmp/ytnova-help-locale-slot-red.log`); a shared inherited slot with no captured binding context rendered a blank key (**1 failed in 0.68s**, `/tmp/ytnova-help-common-default-red.log`). Locale projection now compares slot ownership/multiplicity, and the bounded runtime fallback uses only the validated common defaults and an explicit localized notice. Final slot/schema checks passed 25 cases in 6.04s. The first four-context test run had a test-only footer regex miss: ARCHIVE_FILE correctly included its secondary Ctrl+C chord; allowing that documented chord corrected the assertion without changing product behavior.

## Final verification and reconciliation

Clean build used make clean followed by make-j2 with the remote include/library/rpath dependencies. The complete touched family passed **119 tests in 149.44s** (`/tmp/ytnova-help-final-focused.log`): effective bindings, slot parsing/rendering, generator/schema, contextual topic navigation and narrow resize, preview hints, footer inventory, translations, Control notation and command-strip width. Generated help drift passed (`/tmp/ytnova-help-final-assets.log`).

Quality initially rejected three new incidental-prose assertions. The final tests retain direct remapped-key and capability-row behavior, use a single key token for the synthetic inherited-slot fixture, and leave branding checks to the existing footer inventory. No test exception, skip, xfail, suppression or baseline classification changed. The final affected tests passed **31 in 27.98s** (`/tmp/ytnova-help-final-contracts.log`); full code quality passed (`/tmp/ytnova-help-final-quality-reconciled.log`), including unchanged resilience reconciliation.

The final authored projection was rebuilt after reconciling archive tagging wording. Normal make install with PREFIX=/usr/local and temporary DESTDIR `/tmp/ytnova-help-stage.5GFJTM` succeeded. Its installed `usr/local/bin/ytnova` passed all **six effective-binding entrypoint cases in 23.17s** (`/tmp/ytnova-help-staged-entrypoint.log`). These exercise remapped Copy/Move plus custom-key precedence, directory/archive invocation contexts, read-only writing-row availability and returning from help. The German catalog compiled successfully.

Independent audit reviewed all fourteen files and the primary/secondary, capability, foreign/common-default, literal-bound, English/German and existing-model scope. Its **31 tests passed in 29.39s** with no concrete remaining finding. The subsequent test-only incidental-prose reconciliation leaves its product-source gate unchanged.

Exact hosted cppcheck2.13 used unchanged Makefile flags/suppressions on runtime_help.c and display.c. It found no C diagnostic, but exited1 solely for the existing unmatched scoped checkLevelNormal suppression (`/tmp/ytnova-help-owned-cppcheck.log`); this is not a whole-tree static PASS. Composed full-suite/static/hosted checks and protected-branch approval belong to the coordinating release gate. No native BSD/illumos execution, publication or full UI-roadmap closure is claimed by this help unit.

Inventory disposition: the four main command-model contexts and selected shared Jump hint are addressed; primary/secondary availability, foreign/common defaults, schema, locale projection, source authoring guidance and generated assets are addressed. Fixed controls and non-model actions are intentionally unchanged because their existing input owners do not expose remapping. Other roadmap features are outside this frozen help unit.
