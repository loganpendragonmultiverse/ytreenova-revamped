# Release scope and remaining work

## Shipped waves

| Release | Scope |
| --- | --- |
| 3.0.0 | Safe archive creation and direct navigation. Suggest an available archive name, retain its format suffix within the filesystem limit, keep existing archives intact after an interrupted write, and log a recognized archive with Enter. |
| 3.2.0 | Preserve inactive tree selection on shared-volume refresh and reuse terminal windows on volume switches. Add opt-in Git ignore filtering, reverse sibling sort, direct parent navigation and branch tag fixes. Preserve relative paths in multi-source archives and verify nested, read-only transfers. |
| 3.5.0 | Add rsync-backed local directory updates with preview and no destination-only deletions, per-item generated names for supported filesystem copy and move conflicts, preview-first Linux batch rename, and improvements to contextual command bindings. |
| 3.7.0 | Recheck sync source checksums, preserve explicitly unlogged directories through manual refresh and watcher events, fix separate tree and file view settings, and verify comparison fallback and footer restoration. |
| 3.9.0 | Add editable alternate names for supported archive destinations, batch rename rules, conditional FreeBSD exclusive rename, both split archive roots, pinned sync destinations, remembered compare options, command argument completion, visual breadcrumbs and case-aware file sorting. |
| 4.0.0 | Add bounded F7 renderers, tracked F9 presets, built-in comparison aliases and optional editor and pager theming. |
| 4.3.0 | Combined reliability and file operations release with link creation, Output Catalog, alternate extraction names, adjustable columns, preview and split restoration, comparison tag retention and shell completion fixes. [Verification and report results](RELEASE_VERIFICATION_4_3.md). |
| 4.5.0 | Keep the tree highlight, selected directory and file summary together when returning from Showall in a split view. Keep the other panel’s filter and directory projection independent. |
| 4.8.0 | Customize volume and history actions in [VOLUME] and [HISTORY]. The footer and English and German F1 help show the configured keys. |
| 4.9.0 | Press B in a filesystem tree to review, copy or archive multiple directories with paths relative to the logged root. Overlapping selections are traversed once. |
| 5.6.0 | Optional Python workspace navigator with scan checkpoints and read-only batch copy planning and receipt comparison. |
| 5.5.0 | Preview archive members with bounded input, stop background presets and configure the optional F12 terminator. Use Y for a one-way sync preview. Enter retains destination-only files. On supported Linux systems, D separately reviews one file for recovery and R restores a file. |

## Remaining work after 4.0

The following table reconciles the original work packages with the release waves. Earlier scheduling labels are retained for traceability. The [upstream wishlist](ROADMAP.md) remains separate.

| Package | Delivery and evidence | Limits |
| --- | --- | --- |
| R41-01 | The 4.3 hosted static gate passed with the comparison help compatibility change. | Recheck with each toolchain change. |
| R41-02 | 4.5 covers cross-volume preview reentry with two scan depths, watch and manual refresh. See test_preview_reentry, test_relog_state, test_relog_unbound_peer, test_panel_isolation, test_volume_refresh_identity and test_dual_preview. | Live inotify tests require Linux. |
| R41-03 | 4.3 added manual sizing. 4.8 aligns the viewer frame, fits Unicode and clips modal shadows. See test_modal_windows and test_modal_shadow. | Terminal font widths can differ. |
| R41-04, R41-05 | 4.8 adds [history and volume bindings](MODAL_COMMANDS.md), including collision tests, bilingual F1 and resize handling. The progress, cancellation and watcher tests exercise return to the owning view. | Original keys remain available. |
| R43-01, R43-02 | 4.3 added Shift+N links and Output Catalog for files and archives. | Hard links require filesystem support. |
| R43-03, R43-04 | 4.9 adds [directory batches and relative path copies](TRANSFERS.md). See test_directory_batch for overlapping roots, partial results, archive Move collisions and unsupported rename. | No unsafe rename fallback. |
| R43-05 | 4.3 preserves recursive comparison tags and manual quoting. Compare actions, normal return and archive traversal have terminal coverage. | Commands retain shell semantics. |
| R45-01 | 5.5 adds [individual recovery moves](SYNC_RECOVERY.md). See test_sync_recovery for stale files, cancellation, interruption and restoration. | No bulk removal, directory removal or permanent erase. |
| R45-02, R45-03 | 5.5 adds [bounded providers](PROVIDERS.md), archive preview, tracked job cancellation, tagged viewer controls and opt-in F12. See test_bounded_providers and test_command_terminator. | Keep F12 off on terminals without bracketed paste. |
| R45-04, R45-05 | Each protected release has a source-only packaging workflow, build and install checks, and its own changelog. See TESTING.md and the public CI receipts. | Native platform qualifications below still apply. |

### Rob Kam's six reports

See the [4.3 reproduction and 4.5 fixes](RELEASE_VERIFICATION_4_3.md). The Linux fixtures cover Esc, directory creation, independent filters, Showall isolation, tree highlight and command return. No timing in that report represents WSL.

## Platform and release gates

The [README limitations](../README.md#known-limitations) describe the native platform qualifications. Earlier
FreeBSD evidence is retained; it does not certify the final composition or all
BSD systems. OmniOS remains unverified. GitHub release assets are limited to the source archive and its checksum. Native binaries, installers, and distribution packages are outside this project’s release scope.

The maintainer authorizes publication. Open a release PR into `main`, verify
branch freshness and the project's required GitHub checks, and use squash
merge, as in Tabitha Workspaces. GitHub requires zero approving reviews,
resolved review conversations, and linear history. Run the source build,
installed-command checks, and applicable test gates against the release
candidate.

Tag the resulting protected-main commit. Verify the downloaded source
archive and checksum, then reconcile the GitHub release with the Forge
listing and information page.

See the [historical ledger](checkpoints/remote-release.md) and the [current changelog](../CHANGELOG.md).
