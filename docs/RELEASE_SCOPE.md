# Release scope and remaining work

Version 2.7.0 includes the verified comparison, pane-preview, transfer,
help and installation work. It does not claim completion of the original
roadmap. Implementation, local tests and passing release gates are separate.

| Original handoff | Included code | Work left for a later thread |
| --- | --- | --- |
| Built-in comparison | Read-only aligned J view, change jumps, wide/stacked layouts, selection return, bounded input/provider handling and external/archive fallback. | Final native platform coverage and broader helper-boundary validation. |
| Dual F7/F8 preview | Independent panel targets, scroll/cache/refresh/focus, both entry orders, swaps and layered exits. | Bounded F7 preparation and the separately held cross-volume close correction. |
| Split state and redraw | Current-volume relog anchors, pure file projections, selection ownership and the existing directory-creation flicker fix. | Watcher/F5/lazy-scan transactions, reentry/failure ordering, complete F8 ownership metadata and the full release/rebuild/visibility/navigation matrix. |
| Files and archives | Applied-only move deletion, skip/cancel preservation, overwrite comparison/time facts, tagged archive moves, nested destinations and cache replacement. | Capacity-safe/generated names and complete parity evidence for nested/read-only archives, multiple selected directories, editable names and Enter-to-log. |
| Filters and navigation | Existing filespec and pane-local filters retained; targeted unlogging and navigation regressions covered. | Held gitignore integration; directory sorting, breadcrumbs, volume identity, directory tagging/batch and complete expansion/parent-jump coverage. |
| Interface and help | Consistent Ctrl hints, Unicode command fitting and contextual main-view F1 keys from the footer binding model, with English/German slot parity. | The held notification-formatting candidate, notification resize/readability closure, complete translations and independent theme coverage. Fixed controls outside the modeled action set remain authored. |
| Longer-term engineering | Audited captured-provider lifecycle and FileInfo summary preparation ownership. | Bounded F7/F9 interfaces, broader event/state ordering, complete configurable keymaps, advanced batch rename and sync preview/conflict/recovery. |
| Distribution | Correct catalog installation, owned-file uninstall, staged/source-export checks and packaging guidance. | Final native packaging, a selected target package/toolchain/Maintainer/dependency baseline, and third-party distribution acceptance. The Debian-style readiness packet is an isolated draft, not a shipped package. |

The gitignore, watcher/scan, generated-name and preview-owner work remains in
separate held branches or proposals. It is not silently included in this
release. Previously blocked operations were not resumed. Existing authorship,
license, the `ytnova` command and the 2.0.0 release are preserved.

## Platform and release gates

The [README limitations](../README.md#known-limitations) describe the inherited
late-terminal-reply startup issue and exact native qualifications. Earlier
FreeBSD evidence is retained; it does not certify the final composition or all
BSD systems. OmniOS remains unverified. No native binary/distribution package is
advertised.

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
