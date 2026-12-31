# Changelog

## 5.6.0

- Resume named root sets, directory scans, panel selections and filters using the optional keyboard workspace companion.
- Preview copy conflicts and space requirements. Compare private receipts with current files before manual recovery.
- Use literal prompt formats for link and print labels and publish theme samples atomically.

## 5.5.0

- Use Y for a one-way sync preview. Enter retains destination-only files. On supported Linux systems, D separately reviews one file for recovery and R restores a file.
- Require the exact relative file name twice. Recheck file identity and preserve a late replacement instead of overwriting it.
- Verify source builds, command handling, preview cleanup and recovery after interruption.
- Use the F7 preview helper on regular archive members through a private temporary file with a 64 MiB limit. Keep the built-in fallback.
- Press S in F9 to stop the active background preset. Tagged viewers respect internal-viewer and helper-theme settings.
- Optionally set COMMAND_TERMINATOR=F12 for Execute and Pipe prompts in supported terminals. Enter still works.

## 4.9.0

- Update the Python test requirements for certifi and pyasn1.

- Press B in a filesystem tree to review, copy or archive multiple directories with paths relative to the logged root. Overlapping selections are traversed once.
- Use Ctrl+Y to preserve ancestor paths. Explicitly unlogged branches stay excluded unless selected directly.
- Use G on supported archive copy and move conflicts. Preserve the source on failed publication and refuse unsupported exclusive renames.

## 4.8.0

- Customize volume and history actions in [VOLUME] and [HISTORY]. The footer and English and German F1 help show the configured keys.
- Keep the selected volume across resize and watcher updates, and fit dialog shadows to the available space.
- Fit Unicode paths and status text to the active viewer, including narrow terminals and independent split views.

## 4.5.0

- Keep the tree highlight, selected directory and file summary together when returning from Showall in a split view. Keep the other panel’s filter and directory projection independent.
- Avoid redundant recursive scans after creating a directory or running a simple df query. File-changing commands, redirected output and unrelated watcher events still refresh the view.
- Check split preview reentry across logged volumes and propagate sanitizer test failures through the CI logging pipeline.

## 4.3.0

- Press F3 in Output to select Catalog. Export the selected file name, matching tagged paths, or the logged directory hierarchy to a file or printer command.
- Press Shift+N to create a symbolic or hard link in the tree or file view. In Showall and Global, the highlighted file's directory is the destination.
- Press `G` when copying a regular archive member to an existing filesystem filename to choose another name. If that new name is taken before publication, the conflict prompt returns with both existing entries intact.
- Use `[` and `]` to change Compact file column widths and single-pane F7 file-list width. Reset Compact columns with `{` or `}` and the F7 list with `0`.
- Keep the inactive F7 target after a shared-volume refresh, and select a surviving file if the previous target disappears. Follow the focused directory with the filesystem watcher when changing F7 panes.
- Keep the focused volume and selection when closing F8 split view from the right pane while the two panes show different logged volumes.
- Keep F1 working for comparison help while restoring compatibility with Cppcheck 2.13.
- Keep recursive directory-comparison tags visible and associated with the active pane after refresh.
- Preserve manually typed quotes, escapes, and shell operators when Tab is pressed in an Execute or Pipe command.

## 4.0.0

- Set `PREVIEW_HELPER` to an executable path for bounded, pane-local F7 text rendering. The built-in preview remains available when the helper cannot render a file.
- Press B in Applications to run one tracked background preset with literal arguments and a time limit. Reopen F9 to see its status.
- Add `[COMPARE]` bindings in `commands.conf` for common actions in the built-in comparison. The footer and F1 help show the active keys.
- Set `HELPER_THEME=1` to pass the active theme's light or dark background to Vim and Neovim and its search highlight colors to less.

## 3.9.0

- Recall recent directory-sync destinations with Up and pin favorites with P. Each run opens a fresh preview before files are copied.
- Press B in the split-tree archive prompt to include both selected directories. Store their contents relative to their common ancestor.
- Keep both files in supported writable archive transfers by editing an available member name. Refuse a conflicting member before publishing the staged archive.
- Preview tagged rename rules for literal replacement and for keeping or removing the first nonempty match of a POSIX extended regular expression. Use native no-replace rename on supporting FreeBSD versions as well as Linux.
- Set `COMPARE_REMEMBER_OPTIONS=1` to retain the last accepted directory compare scope, basis and result tag across restarts.
- Complete the current path argument in a simple command line with Tab while preserving the other arguments.
- Show optional path breadcrumbs in the header and switch between case-sensitive and case-insensitive file sorting.

## 3.7.0

- Recheck source-file checksums before applying a directory sync. An edit that preserves the file size and timestamp now requires a fresh preview.
- Rebuild the logged directory list once after collapsing or unlogging a branch.
- Keep explicitly unlogged directories unlogged across manual and watched refreshes, including when an inactive split panel is anchored there.
- Honor the profile setting that keeps the directory and file views independent.
- Verify that a missing external comparison helper returns to the same pending Move decision and that canceling restores the footer without changing either file.

## 3.5.0

- Preview one-way directory sync before applying it with rsync. Recheck the plan before copying and keep destination-only files. In the filesystem tree, `Y` opens sync and `Ctrl+Y` opens Pathcopy.
- Review tagged regular-file renames before applying them on Linux. Choose individual files or apply the rest, with optional numbering and ASCII case changes.
- Press `G` on a supported filesystem copy or move conflict to edit a suggested available name. The alternate destination never overwrites a file.
- Make contextual `commands.conf` bindings dispatch their named action and show the configured keys in the command footer and contextual help.

## 3.2.0

- Keep the inactive panel anchored to its directory when a shared-volume refresh inserts or removes earlier entries in the tree.
- Reuse terminal windows when switching between logged volumes and avoid rewriting unchanged directory totals. Recount tagged files without adding the previous totals.
- Prefix a filter with `git:` to hide ignored, untracked files using Git's rules, including nested ignore files and negation. Combine it with an existing pattern such as `git:*.c`.
- Set `TREE_SORT=descending` to reverse sibling order in the tree and directory picker. Use Backslash in the filesystem tree to jump directly to the parent.
- Make tree-wide Tag and Untag respect the active filter and hidden directories, and credit each tagged file to its own logged directory.
- Preserve directory paths in multi-source archives, so files with identical names remain distinct. Write overlapping selections once.

## 3.0.0

- Suggest the first available archive name for a single directory, such as `project.tar`, `project.1.tar`, or `project.2.tar`. Keep the suggestion editable and retain the full archive suffix when shortening a long name.
- Write new archives to a temporary file before publishing them. Canceling leaves an existing archive intact, and a file created by another process during the write keeps its name and contents.
- Press Enter on a recognized archive in the disk file list to log it directly. Archive detection uses file contents, so the action also works when the filename has an unfamiliar extension.

## 2.8.0

- Keep information, warning, and error dialogs open when the terminal is resized. Reflow the message and center its dismissal hint inside the frame.
- Wrap notification text by terminal column so accented characters and wide filenames fit without breaking a character. Keep long status messages on their own footer row.
- Use the active theme's information and error colors for status messages.
- Translate the Log prompt's path label, scan methods, and completion hint into German. Use an available UTF-8 character locale when the requested locale is missing.

## 2.7.0

- Keep delayed keyboard negotiation replies out of command input so F1 opens contextual help on startup.
- Display the version at the foot of the right statistics pane when there is room.
- Choose root-only logging with F2 in the Log prompt. Use F3 to browse and Tab to complete paths regardless of case.
- Redraw only the focused F7 preview when scrolling it and reuse the available directory index when switching to a logged volume.
- Compare text files with the built-in, read-only `J` view. See aligned changes, jump between them, and use side-by-side or stacked layouts as the terminal width changes. Keep the configured external comparison command when it is needed.
- Use F7 previews in both F8 panels, with each panel keeping its own file, scroll position, refresh state and focus. Keep Shift+F8 panel swapping.
- Keep pane selection and tags anchored during current-volume relogging and restore the frame after file operations.
- Keep move sources when an overwrite is skipped or canceled. Compare pending overwrite endpoints and update accepted archive replacements without duplicating cached members.
- Show the active action keys in contextual F1 help for the directory, file and archive views. Keep English and German help slots together, use consistent Ctrl notation, and fit translated command labels by terminal width.
- Install translation catalogs in the correct language directory. Source uninstall removes its own assets and preserves unrelated presets and catalogs.
- Strengthen terminal regression capture and wait for the actual view or picker state before checking it.

See [release scope and unfinished work](docs/RELEASE_SCOPE.md) for the remaining items and [known limitations](README.md#known-limitations) for platform and startup qualifications. No native binary or distribution package is included.

## 2.0.0

- Swap split-panel positions with Shift+F8 while keeping focus, selection, and filters with their panels.
- Keep the inactive panel’s file list and tags visible when the other panel creates a directory on the same volume.
- Suggest an editable archive name for a selected directory.
- Restore the directory command footer after canceling archive creation.
- View files in archive subdirectories with the built-in viewer. Compare disk files with members of a logged archive using the configured file comparison helper.
- Refresh the file list and restore the full frame after running a command on tagged files.
- Carry forward the split-panel, filtering, output, and archive fixes from the 1.5.0 candidate.

## 1.5.0

- Add optional two-path F8 headers and a setting to use the built-in viewer for single and tagged files.
- Replace the prefilled filter when typing starts and report attempts to copy a file onto itself.
- Offer the selected directory name when only an archive suffix is entered. Skip the recursion prompt for directories without subdirectories.
- Show tagged-viewer search shortcuts only when they can move to a hit in the current file.
- View files in archive subdirectories and use files from logged archives as targets for external file comparison.
- Identify whether Output exports a directory listing, a selected file, or the matching tagged files. Read tagged files from their own disk or archive and keep hardcopy output raw.
- Show path completion in Compare and Create Archive. Create Archive can browse for a parent directory while keeping archive filename history.
- Preserve the main frame and command footer when a copy or move prompt is canceled, a transfer finishes, or a modal closes.
- Render statistics together from one panel projection and stage the entire frame before refreshing the terminal.

## 1.3.0

Bug-fix release candidate for YtreeNova Revamped. It includes the fixes from the 1.0.0 initial-launch candidate.

- Release a directory's logged files with the first `-` and collapse its visible children with the second.
- Keep file focus, selection, and zoom when jumping to a file's owner from Showall or Global. Use the active panel's filter when opening aggregate file lists.
- Keep command hints visible during `/` jumps and stop recursive scans with one `Esc`.
- Stop internal text and binary previews at the last page. Clip long tree and file rows at their visible width and preserve both ends of filenames in Attributes.
- Confirm the result of recursive directory copy and move, and restore the frame after the operation.
- Show where relative Export paths will be written and provide separate F1 help for file and printer output. Allow tagged archive output and report read or extraction failures.
- Draw the activity indicator in the header. Render volume, selection, and attributes statistics together during frame refresh.
- Give one-level and recursive expansion actions distinct names in the code and action registry.

## 1.0.0

Initial launch candidate for YtreeNova Revamped, based on Rob Kam's YtreeNova beta and Werner Bregulla's Ytree. It carries forward the keyboard-first tree and file views, selective logging of directories and archives, F7 preview, and F8 split mode.

- Restore the Linux build.
- Keep each F8 panel's filters independent, even on a shared logged volume, and restore them after volume cycling.
- Use the shared temporary-file policy when copying files out of archives.
- State that directory copy includes subdirectories at the copy prompt.

[Upstream YtreeNova and Ytree release history](docs/CHANGELOG.md)
