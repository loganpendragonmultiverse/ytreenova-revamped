# Release scope and remaining work

## Shipped waves

| Release | Scope |
| --- | --- |
| 3.0.0 | Safe archive creation and direct navigation. Suggest an available archive name, retain its format suffix within the filesystem limit, keep existing archives intact after an interrupted write, and log a recognized archive with Enter. |
| 3.2.0 | Preserve inactive tree selection on shared-volume refresh and reuse terminal windows on volume switches. Add opt-in Git ignore filtering, reverse sibling sort, direct parent navigation and branch tag fixes. Preserve relative paths in multi-source archives and verify nested, read-only transfers. |
| 3.5.0 | Add rsync-backed local directory updates with preview and no destination-only deletions, per-item generated names for supported filesystem copy and move conflicts, preview-first Linux batch rename, and improvements to contextual command bindings. |
| 3.7.0 | Recheck sync source checksums, preserve explicitly unlogged directories through manual refresh and watcher events, fix separate tree and file view settings, and verify comparison fallback and footer restoration. |
| 3.9.0 | Add editable alternate names for supported archive destinations, batch rename rules, conditional FreeBSD exclusive rename, both split archive roots, pinned sync destinations, remembered compare options, command argument completion, visual breadcrumbs and case-aware file sorting. |

| Original handoff | Included code | Remaining work |
| --- | --- | --- |
| Built-in comparison | Read-only aligned J view, change jumps, wide/stacked layouts, selection return, bounded input/provider handling and external/archive fallback. | Broader helper-boundary validation. |
| Dual F7/F8 preview | Independent panel targets, scroll/cache/refresh/focus, both entry orders, swaps and layered exits. | Bounded F7 preparation and broader cross-volume restore coverage. |
| Split state and redraw | Current-volume relog anchors, pure file projections and selection ownership. Restore the inactive directory by identity and keep explicitly unlogged branches unlogged after a shared-volume refresh. | Broader cross-volume reentry, lazy-scan and failure-ordering cases. |
| Files and archives | Available archive names, staged publication, and relative paths for multi-source creation. Supported filesystem and writable archive destinations offer safe alternate names. Tagged regular-file renames have a preview on Linux and supporting FreeBSD systems. | Archive-to-filesystem alternate names, portable batch rename on platforms without a native no-replace API and arbitrary directory batches beyond the two split selections. |
| Filters and navigation | Pane-local patterns, Git-aware filtering, case-aware file sorting, sibling order, breadcrumbs and visible-branch tagging. | Broader directory batch actions. |
| Interface and help | Notifications reflow on resize and use the active theme's severity colors. German Log controls, Unicode command fitting and contextual main-view F1 keys are available. | Broader translation and theme coverage, including supported external helpers. |
| Longer-term engineering | Audited captured-provider lifecycle, contextual command remapping and bounded rsync previews. Local sync recalls and pins destinations, rechecks the preview and keeps destination-only files. | Optional deletion and recovery, full modal keymap coverage and bounded F7/F9 extension interfaces. |
| Source portability | Correct catalog installation, owned-file uninstall and staged Linux source checks. | Collect native BSD and illumos reports from users. |

## Remaining release waves

| Release | Priority | Work and completion checks |
| --- | --- | --- |
| 4.0.0 | Extensions and workflow completion | Finish modal keymap and contextual help coverage. Add the bounded F7/F9 external-provider contract, shared runtime, safe fallback and optional background app execution. Expand terminal-helper theming, translation coverage and layout polish. Evaluate opt-in sync deletion only with a separately reviewable plan and recovery behavior. Check source portability from available user reports. |

The numbered reports in [BUGS.md](BUGS.md) have historical dispositions. The
table above tracks the current release work, including regression scenarios
that have no confirmed failure and features that are only partially delivered.
The [upstream roadmap](ROADMAP.md) carries design details. Use its numbered
tasks as references for remaining acceptance checks, and close already-shipped
subitems against the current code and tests.

- **3.7.0** covers Tasks 1, 5–6, 10–20, 23, 28, 37, and 39–40. Verify
  the implemented state, redraw, preview and progress contracts, then resolve
  remaining watcher, overlay, guard and measured performance issues.
- **3.9.0** covers Tasks 2, 7–9, 21–22, 27, and 29–30. Include link creation,
  catalog export, compare presets and recursive compare, case-aware sort,
  command completion and nested archive work alongside the transfer backlog.
- **4.0.0** covers Tasks 3–4, 24–26, 31–36, and 38. Include file and preview
  column sizing, remaining viewer and execution ergonomics, and modal polish.

The upstream experimental wishlist is separate from this plan. Link creation and catalog export remain open. The two split-panel selections cover multi-root archives within that workflow. Arbitrary directory batches and further copy-option consolidation remain open.

## Platform and release gates

The [README limitations](../README.md#known-limitations) describe the native platform qualifications. Earlier
FreeBSD evidence is retained; it does not certify the final composition or all
BSD systems. OmniOS remains unverified. GitHub release assets are limited to the source archive and its checksum. Native binaries, installers, and distribution packages are outside this project’s release scope.

Publishing requires a clean build and installed-command checks, the applicable
security/static/runtime/sanitizer/deep-runtime checks, complete pytest and the
required hosted Linux matrix, branch freshness and a human maintainer approval.
The exact protected-main commit must then be tagged, its source archive and
checksum verified after download, and its GitHub release reconciled with the
Forge listing and information page. A candidate artifact or branch push does
not establish that those gates passed.

The detailed commit/test provenance is in the
[release checkpoint ledger](checkpoints/remote-release.md). Unfinished items
above are handed off rather than represented as release-complete features.
