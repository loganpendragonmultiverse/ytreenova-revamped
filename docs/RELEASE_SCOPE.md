# Release scope and remaining work

## Three release waves

| Release | Scope |
| --- | --- |
| 3.0.0 | Safe archive creation and direct navigation. Suggest an available archive name, retain its format suffix within the filesystem limit, keep existing archives intact after an interrupted write, and log a recognized archive with Enter. |
| 3.2.0 | Preserve inactive tree selection on shared-volume refresh and reuse terminal windows on volume switches. Add opt-in Git ignore filtering, reverse sibling sort, direct parent navigation and branch tag fixes. Preserve relative paths in multi-source archives and verify nested, read-only transfers. |
| 3.5.0 | Add rsync-backed local directory updates with preview and no destination-only deletions, per-item generated names for supported filesystem copy and move conflicts, preview-first Linux batch rename, and improvements to contextual command bindings. |

| Original handoff | Included code | Work left for a later thread |
| --- | --- | --- |
| Built-in comparison | Read-only aligned J view, change jumps, wide/stacked layouts, selection return, bounded input/provider handling and external/archive fallback. | Broader helper-boundary validation. |
| Dual F7/F8 preview | Independent panel targets, scroll/cache/refresh/focus, both entry orders, swaps and layered exits. | Bounded F7 preparation and broader cross-volume restore coverage. |
| Split state and redraw | Current-volume relog anchors, pure file projections and selection ownership. Restore the inactive directory by identity after a shared-volume refresh. | Complete unlog and lazy-scan coverage, alongside broader reentry and failure-ordering cases. |
| Files and archives | Available archive names, staged publication, and relative paths for multi-source creation. Supported filesystem copy and move conflicts offer safe alternate names. Tagged regular-file renames have a preview on Linux. | Generated names for archive members, portable batch rename support and direct selection of multiple directory roots in the tree. |
| Filters and navigation | Pane-local patterns, Git-aware filesystem filters, sibling sorting, direct parent navigation and visible-branch tagging. | Visual breadcrumbs and broader directory batch actions. |
| Interface and help | Notifications reflow on resize and use the active theme's severity colors. German Log controls, Unicode command fitting and contextual main-view F1 keys are available. | Broader translation and theme coverage, including supported external helpers. |
| Longer-term engineering | Audited captured-provider lifecycle, contextual command remapping and bounded rsync previews. Local sync rechecks the preview and keeps destination-only files. | Sync presets, optional deletion and recovery, richer rename operations, full modal keymap coverage and bounded F7/F9 extension interfaces. |
| Source portability | Correct catalog installation, owned-file uninstall and staged Linux source checks. | Collect native BSD and illumos reports from users. |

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
