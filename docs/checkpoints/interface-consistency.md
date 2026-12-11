# Interface consistency inventory

Base: `5109bb72466fa123d534ef4d00c9432f41bbbd50`, isolated branch
`forge/remote-interface`. Root combined tests run on the unchanged base.

Behavioral contract: footer and contextual help describe the active controls;
visible Control shortcuts use `Ctrl+<key>` consistently while accepted config
syntax and actual input remain compatible. Width fitting, localized labels,
and separate semantic key/label roles remain authoritative.

The requested standardization resolves the existing mixture of C-, caret and
Ctrl+ forms. The recommended visible form is Ctrl+ with an uppercase letter,
which states the modifier directly. Legacy config tokens remain accepted.

## Owned boundaries and verification

- `display_utils.c`: command-strip measurement, plain-text formatting, ncurses
  rendering, mnemonic placement and adaptive packing must use the same visible
  key token. Test narrow/wide output, mixed layouts, remapped keys and UTF-8.
- `display.c`: footer action/capability resolver and contextual help label
  override share actual action bindings. Audit disk directory/file, Showall,
  Global, writable/read-only archive, F7, F8 and dual preview.
- `runtime_help.c`, help popup and generated help: preserve authored-topic
  ownership and return identity. F1 navigation and picker/prompt/F9/F10 controls
  must match their actual surface. Do not re-enable retired generated lists.
- Authored `etc/help/f1.en.md`, `f1.de.md`, `man.en.md`: synchronize notation and
  current preview composition; regenerate all help projections, then drift-check.
- `error.c` and message/key owners: separately reproduce long/UTF-8 notice and
  error readability during resize, progress completion and modal cancellation.
- `cmd/theme.c`, semantic roles and existing tests: prove help/footer/picker/
  compare/preview styling and restoration independently, including no-color.
- `po/ytnova.pot`, `po/de.po`, extraction/build/install: inventory actual missing,
  fuzzy and placeholder mismatches after new feature diagnostics settle. Raw
  catalog counts alone cannot establish translation coverage.

Tests include footer command inventory, command-strip runtime, contextual help,
help schema/generator, theme contracts/config/catalog, i18n runtime, comparison,
dual preview, notification tests and terminal-width output contracts. Each
subfamily has a distinct focused validation path; none is closed by notation
alone. Existing input/config parser tokens, default actions and user commands
are intentionally unchanged by the display normalization.

## Control hints and localized fitting: frozen local evidence

Implemented in this wave: visible key normalization is shared by measurement,
plain formatting and ncurses rendering. Recognized Control aliases become
`Ctrl+` with an uppercase key; input parsing, action bindings and literal label
text are unchanged. Paired mnemonic labels retain the complete word followed
by the Control shortcut. Existing footer capability assertions use the new
visible spelling without removing their action-presence/absence checks.

Localized mnemonic prefixes now render as multibyte spans. Nonspacing marks
stay with their preceding character when fitting a span. A clipped wide prefix
cannot allow a later styled fragment to appear ahead of it. Bounded formatted
output retains complete multibyte characters, and truncation stops subsequent
fragments. NULL/zero-capacity formatting returns an empty result without
reading or writing the destination. The authored English/German help and
manpage use the same visible modifier notation; the obsolete preview/split
exclusion in the specification is corrected to the shipped composition model.

Red evidence: three directory/file/preview terminal cases failed on the original
caret hints (1.84 seconds). Five localized-prefix cases failed before the span
repair; the exact original `5109bb7` renderer also produced ` ~Copy` for
`ÄCopy`, proving the prefix defect was inherited. A zero-capacity case returned
three for untouched `xyz` instead of zero. One clipping case skipped a wide
prefix and drew its following shortcut. Five every-capacity cases exposed
partial multibyte formatting. All reproductions are preserved in the test
module/driver and `/tmp/ytnova-control-*.log`; no skips or allowances were added.

Final clean build passed with the documented extracted dependency include,
library and rpath flags. Final executable SHA256:
`a839d87439576a5fd2f5524bf54176cd3b339f089b19ac0128f033d3acb4e1ad`.

- Earlier contextual help/generator/footer/i18n/theme-doc suite: 83 passed in
  111.66 seconds before the final bounded-output repair.
- Final formatter/footer/narrow-command/display/dialog/small-window suite:
  52 passed in 37.94 seconds. Sixteen direct ncurses cases check all layouts,
  Control aliases, literal labels, UTF-8 prefixes/combining characters, zero/one
  capacity, every output capacity and every smaller render width, complete-key
  highlighting and unchanged following rows. Layouts use named enum constants.
- Final staged command (`make install DESTDIR=/tmp/ytnova-interface-stage
  PREFIX=/usr/local`): 66 comparison/dual-preview/Control cases passed in
  64.00 seconds. The staged binary matches the final build hash.
- `make qa-code-quality`, help generation/drift and diff checks passed. All
  1373 existing resilience classifications retain their non-location metadata.

The final scoped independent code audit passed; integrated whole-tree and
full-suite gates remain required. This is the Control-hint/fitting unit, not closure of the entire
interface handoff. Remaining distinct owners: active remapped-key/F1 token
parity (including legacy preview Control-key availability), long/UTF-8 notice
readability, independent semantic-color runtime proof, and complete supported
locale extraction/translation after feature diagnostics settle. Those remain
required work; no partial version release is proposed.

## Final mnemonic-boundary audit correction

Independent review of `34b2af3` passed 35 cases but found a remaining combining
mark on the shortcut itself: a one-cell `Ć` mnemonic lost its accent at the
right edge. Two new exact-fit cases failed before the correction. Mnemonic,
compact-prefix and alternate-layout formatting now treat the base key and its
nonspacing suffix as one styled/clipped unit. ASCII shortcuts retain their
allocation-free path. Truncated output cannot separate the suffix from the
base, and each completed shortcut retains key styling. No input bindings or
canonical view state changed.

The driver now verifies whole nonspacing prefixes at every byte capacity and
every smaller window width, including combining marks on the shortcut itself.
Twenty-one formatter cases plus three actual terminal cases passed in 8.28
seconds. The broader width/context run passed 58 tests in 90.08 seconds before
a behavior-preserving private helper signature cleanup required by the existing
seven-parameter budget. No budget or allowance changed.

Final clean build and staged executable both have SHA256
`6e37006f0eabffdc8596a8e5b8d8491f7ffae2d63338bac3d061f4d34de5623a`.
The final staged comparison/dual-preview/Control matrix passed **71 tests in
66.18 seconds**. Full code quality and generated-help drift checks passed.
This supersedes the earlier executable hash and staged counts above. Independent review of the amended source passed **40 tests in 15.71
seconds** on exact source commit `8644f3357df4fe43c9aead65aa420a44f0f137cc`,
with no remaining scoped findings. Only this audit receipt changed afterward;
production code, tests and executable are identical. Integrated release gates
remain required.
