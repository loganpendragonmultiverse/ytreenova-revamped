# Release scope and remaining work

## Three release waves

| Release | Scope |
| --- | --- |
| 3.0.0 | Safe archive creation and direct navigation. Suggest an available archive name, retain its format suffix within the filesystem limit, keep existing archives intact after an interrupted write, and log a recognized archive with Enter. |
| 3.2.0 | Panel state, navigation, and transfer parity. Improve switching large logged volumes and restore split/preview state across refresh, watcher, relog and unlog events. Add Git ignore filtering, directory sorting, breadcrumbs and directory tagging/batch navigation. Exercise nested, read-only and multiple-source archive routes. |
| 3.5.0 | Advanced operations and interface completion. Add configurable keys, per-item generated names at copy/move conflicts, preview-first batch rename and safe directory sync. Finish helper limits, translation coverage and supported helper themes. |

| Original handoff | Included code | Work left for a later thread |
| --- | --- | --- |
| Built-in comparison | Read-only aligned J view, change jumps, wide/stacked layouts, selection return, bounded input/provider handling and external/archive fallback. | Broader helper-boundary validation. |
| Dual F7/F8 preview | Independent panel targets, scroll/cache/refresh/focus, both entry orders, swaps and layered exits. | Bounded F7 preparation and the separately held cross-volume close correction. |
| Split state and redraw | Current-volume relog anchors, pure file projections, selection ownership and the existing directory-creation flicker fix. | Watcher/F5/lazy-scan transactions, reentry/failure ordering, complete F8 ownership metadata and the full release/rebuild/visibility/navigation matrix. |
| Files and archives | Available editable names for archive creation, staged publication, and Enter-to-log from disk files. Applied-only move deletion, skip/cancel preservation, overwrite comparison and tagged archive moves. | Per-item copy/move conflict naming and parity across nested/read-only archive routes and multiple selected directories. |
| Filters and navigation | Existing filespec and pane-local filters retained; targeted unlogging and navigation regressions covered. | Held gitignore integration; directory sorting, breadcrumbs, volume identity, directory tagging/batch and complete expansion/parent-jump coverage. |
| Interface and help | Notifications reflow on resize and use the active theme's severity colors. German Log controls, Unicode command fitting and contextual main-view F1 keys are available. | Broader translation and theme coverage, including supported external helpers. |
| Longer-term engineering | Audited captured-provider lifecycle and FileInfo summary preparation ownership. | Bounded F7/F9 interfaces, broader event/state ordering, complete configurable keymaps, advanced batch rename and sync preview/conflict/recovery. |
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
