# YtreeNova manpage and USAGE help source (English)

Edit this file to improve manpage and USAGE reference text. It is the authored source for the manpage and generated `docs/USAGE.md`, kept distinct from contextual `F1` help.

## Topic-block schema

Every topic block in this file follows the same parser-facing contract:

1. The block starts with a level-2 heading in the exact form `## topic:<topic-id>`.
2. The heading is followed immediately by a fenced metadata block labelled `ytnova-help-meta`.
3. The metadata block contains exactly these keys, in this order:
   * `title:` — plain-text topic title.
   * `contexts:` — comma-separated stable runtime context/prompt IDs, or the literal `none` for link-only explainer pages.
4. One or more level-4 reference subsections (`#### ...`) follow directly. Their order is preserved as-authored for later projection.

Keep cross-references sparse. This source is the fuller reference path; runtime F1 help is authored separately in `f1.en.md`.

## topic:index

```ytnova-help-meta
title: Contents
contexts: none
```

#### Overview

This manual is the fuller reference path for ytnova modes, commands, prompts, and support topics.

#### Purpose

Use this reference for detailed mode, command, prompt, and support information.

#### Contents

* **Modes and navigation**: `Directory`, `File`, `Archive-Dir`, `Archive-File`, `Showall`, `Global`, `F7 Preview`, and `F8 Split` explain what each runtime surface owns.
* **Shared operator rules**: `Navigation`, `Tagged`, `Shared Commands`, `Command-line Editing`, `Vi Keys`, `F10 Config`, and `Theming` collect cross-surface behavior once instead of repeating it in every mode page.
* **Prompt references**: `List Jump`, `Copy/Move Targets`, `Filter`, `Compare`, `Output`, `Execute`, `Create Archive`, and `Date Change` document syntax, scope, and decision points.
* **Chooser and support surfaces**: `History`, `Volume`, `Applications`, and the `F2 Picker` cover the reusable helper dialogs and menus.

## topic:navigation

```ytnova-help-meta
title: Navigation
contexts: none
```

#### Control-key notation

`Ctrl+<key>` means hold the Control key while typing that key. For example, `Ctrl+F` means hold Control and type `f`.

## topic:enhanced-keyboard-input

```ytnova-help-meta
title: Kitty Keyboard Protocol
contexts: none
```

#### Optional Kitty keyboard protocol

YtreeNova uses the kitty keyboard protocol when the active terminal path supports it. This lets YtreeNova tell `Ctrl+M` from Enter, so `Ctrl+M` moves tagged files.

To enable this in Kitty, add `keyboard_protocol kitty` to `~/.config/kitty/kitty.conf` and restart Kitty. Other terminals that support the protocol work too. If you use a multiplexer or remote session, it must pass the protocol through unchanged.

Without protocol support, YtreeNova silently uses `Ctrl+N` to move tagged files.

## topic:list-jump

```ytnova-help-meta
title: List Jump
contexts: none
```

#### Overview

`/` is ytnova's in-list name jump.
It remains scoped to the current runtime list.

#### Jump model

`/` moves the selection as you type in the current visible list. Enter keeps the selection and Esc restores the original selection.
Tree/directory views jump among visible directory names, while file-oriented views jump among the visible file rows for that surface.

#### Acceptance and cancel

* **Type text**: Move immediately to the best current match as you type.
* **Enter**: Keep the current match and stay there.
* **Esc**: Cancel the jump and restore the original selection.
* **Scope changes**: Filtering, Showall/Global projection, archives, and split mode all change which visible list `/` searches, but they do not change the jump keys themselves.

## topic:shared-commands

```ytnova-help-meta
title: Shared Commands
contexts: none
```

#### Overview

These function keys keep their high-level meaning across modes.
Surface-specific details still belong to the relevant mode or prompt topic.

#### Shared function keys

* **F1**: Open contextual help for the active surface.
* **F5**: Refresh the current view.
* **F6**: Change the stats/details presentation for the active view.
* **F7**: Toggle preview for the active file context.
* **F8**: Toggle split-screen mode.
  Set `SPLIT_HEADER_PATHS=both` in the profile to show both directory paths in
  the split header. An asterisk marks the active panel. The default `active`
  shows only the active path.
* **F9**: Open the Applications menu.
* **F10**: Open the configuration command surface.
* **Esc**: Back out of the current overlay, prompt, or popup.

#### Footer space

The footer is authoritative for the active command map. `commands.conf` may change bindings and labels, so use the footer for the exact active keys.
When the footer is truncated in small terminal windows, use `Ctrl+-` to reduce the terminal text size or `Ctrl++` to increase it.

## topic:tagged

```ytnova-help-meta
title: Tagged
contexts: none
```

#### Overview

Tagged files form a working set for bulk actions, narrowed views, searches, and archive/export flows.
Tag-driven behavior is central to ytnova command workflow.

#### Tagged basics

Tags are a working set. They are not a second clipboard and not a saved search.
You can build a set, act on it, narrow it, then clear or invert it.

#### Common tagged flows

* **Tag** and **Untag**: Add or remove the current row from the working set.
* **`I` / Invert Tags**: Flip tag state only for matching visible rows in the active list. Directory mode limits the action to the selected directory; Showall and Global limit it to their current result sets.
* **Filter**: Press `F`, then `Tab` to switch the current file-list scope between all rows and tagged-only rows without changing tag state.
* **Copy tagged** and **Move tagged**: Send the whole tagged set to one destination. Move tagged uses `Ctrl+M` when the protocol is available and `Ctrl+N` otherwise.
* **View tagged**: Open the tagged files one after another. In the internal viewer, `n`/`p` change file, `Space`/page keys scroll only the current file, and `/`/`?` move between tagged-search hits in that file. `TAGGEDVIEWER=external` keeps pager-native search and hit navigation.
* **Search tagged**: Search only the tagged files, then untag non-matches.
* **Archive**: Archive the tagged set first. When nothing is tagged, archive falls back to the current selection.

## topic:tagged-viewer

```ytnova-help-meta
title: Tagged Viewer
contexts: viewer.tagged
```

#### Overview

Use `n` and `p` for files, page keys and `Space` within the current file, and `/` or `?` for tagged-search hits. `Ctrl+S` searches the tagged list outside the viewer.

#### Navigation scopes

The internal tagged viewer keeps file, page, and search-hit navigation separate. An external tagged viewer leaves search and hit navigation to the configured pager.

## topic:command-line-editing

```ytnova-help-meta
title: Command-line Editing
contexts: none
```

#### Overview

Most prompts share the same editing keys.
Prompt-specific syntax and scope rules belong to the relevant command topic.

#### Editing keys

* **Left/Right**: Move inside the current prompt text.
* **Home/End**: Jump to the start or end of the prompt text.
* **Backspace/Delete**: Delete the character to the left or right of the cursor.
* **Enter**: Accept the current value.
* **Esc**: Cancel without committing the prompt.

#### Shared helpers

* **Up**: Open or cycle prompt history when that prompt keeps history.
* **Tab**: In Execute and Pipe, complete a plain path argument at the cursor and quote the result when needed. If you enter quotes, backslash escapes, or shell operators, Tab leaves the command text as typed.
* **F2**: Open a browser or picker when the current prompt supports browsing. In `Log Path:`, `F2` switches between configured tree depth and Root only. Use `F3` to browse and `Tab` to complete the current path component without matching case.
* **F1**: Show syntax or scope rules that matter only to the current prompt.

## topic:copy-move-targets

```ytnova-help-meta
title: Copy/Move Targets
contexts: none
```

#### Overview

Copy, move, and pathcopy use two explicit prompts.
First choose the replacement name or wildcard rename pattern.
Then choose the destination directory.
The split stays intentional because name/pattern and destination are separate decisions.
Merging them would hide meaning instead of removing friction.
Set `COMPARE_REMEMBER_OPTIONS=1` to retain the last accepted directory compare scope, basis and result tag. Each run still asks for a target.

Overwrite conflicts compare size/time so you can judge newer/older and bigger/smaller.
When copying or moving a regular archive member to a filesystem directory, press `G` at the conflict prompt to choose another name. If that name is taken before the copy finishes, choose a different name.

#### Target forms

Use a directory path when you want the original names preserved under another directory.
Use one full replacement name when you want one selected item to land under a new explicit name.
Use a wildcard pattern such as `*.bak` or `copy-*` when you want ytnova to rewrite each selected basename by pattern.

#### Shared rules

Tagged copy/move uses the same target syntax as single-item copy/move.
Pathcopy uses the same two-prompt target flow while preserving the selected file's path relative to the current volume root.
Split mode may seed the inactive-panel directory as the default target, but you can still replace that default before the operation starts.
Archive-backed copy/move keeps the same destination model even when extraction or archive-aware paths are involved. Regular files can be copied or moved into writable archives whether logged or unlogged; append a member-directory path to target a nested location. Read-only or invalid archive destinations are rejected before overwrite decisions.
Only real safety prompts may follow the name and destination prompts, such as overwrite/replace conflicts or creating a missing destination directory.
Overwrite/replace conflicts show source and destination size/time facts when available so you can see whether the destination is newer/older or bigger/smaller before answering.
These facts describe the original files or archive members. `Y` replaces one file, `N` skips it, `A` replaces all conflicts in the current batch, and `Q` or `Esc` aborts. `J` compares the exact pending pair and returns to the same unresolved decision, preserving names and tagged selection.
For supported regular-file Copy and Move conflicts, `G` suggests an editable alternate name such as `name.1.ext`. The existing file keeps its name. Esc returns to the conflict. Filesystem destinations require hard-link support. Writable archive destinations check the new basename inside the same member directory before publishing the updated archive.
Directory copy/move starts after the destination is accepted; there is no extra copy-now or move-now confirmation.

## topic:vi-keys

```ytnova-help-meta
title: Vi Keys
contexts: none
```

#### Overview

When `VI_KEYS=1`, lowercase vi navigation is reserved.
Conflicting commands move to uppercase or another safe key.

#### Navigation remap

With `VI_KEYS=1`, lowercase `h`, `j`, `k`, and `l` become `Left`, `Down`, `Up`, and `Right`.
`Ctrl+U` and `Ctrl+D` become page up and page down.

#### Command collisions

Commands that would steal those lowercase keys move out of the way.
Examples include `J compare`, `K volume`, `D delete tagged`, and `U untag all` where those actions exist.

## topic:f10

```ytnova-help-meta
title: F10 Config Help
contexts: none
```

#### Overview

F10 owns configuration-related actions, including profile editing, command editing, theme editing, and reload.
It is the setup surface rather than an ordinary file-management command.

#### Config surface

Use `F10` when you want to change persistent behavior instead of doing one one-off file or directory action.
Profile settings, command labels, themes, and reload all live here.

#### Related files

`ytnova.conf` owns profile settings.
`commands.conf` owns user command labels and bindings. For example, add `F11 | F11 | Compare | ACTION_COMPARE_FILE |` under `[FILE]` to bind F11 to Compare.
`themes.conf` owns theme selection and theme-role overrides.

## topic:theming

```ytnova-help-meta
title: Theming
contexts: none
```

#### Overview

Themes style semantic UI roles and file-type palettes.
Theme edits belong in the config/theme files, not in per-screen hard-coded colors.

#### Theme model

Themes set semantic roles such as `footer`, `help`, `help_footer`, `help_heading`, `help_topic`, `help_attention`, `help_alert`, `help_keybind`, `help_link`, `help_link_selection`, `selection`, `picker`, and `warning`.
`footer` owns the always-visible main-app footer, while `help` owns the F1 reading body, `help_footer` owns the popup strip, and `help_box_lines` owns the popup frame.
Headings/titles use `help_heading`, term-style labels use `help_topic`, bounded callouts use `help_attention`, and any future stronger urgency tier can use `help_alert`, so help pages stay readable without hard-coded colors.

#### Editing path

Use `F10` to open the theme or config editing path.
Keep high-frequency navigation surfaces readable first: selection, picker, footer, and help.

## topic:dir

```ytnova-help-meta
title: Directory Help
contexts: main.dir
```

#### Overview

Directory mode is the logged tree view.
It owns directory navigation, tree expansion, and directory-scoped commands.

#### Directory navigation

* **Enter / Right / Left**: `Enter` opens the file window and finishes logging when the selected directory is not expanded yet. `Right` expands first and then descends. `Left` collapses the current node or climbs to its parent.
* **Backslash**: Jump directly to the parent in the filesystem tree. Set `TREE_SORT=descending` in the profile for reverse sibling order in the tree and directory picker. Set `PATH_BREADCRUMBS=1` to show path components separately in the header, including when both split-panel paths are shown.
* **Logging controls**: `+` logs or reveals one level without moving. `*` expands recursively. `-` collapses the branch, and a second `-` on a collapsed logged node releases it back to an unlogged state.
* **Tree ownership**: Directory Mode owns branch shape and logged-tree coverage. File lists, Showall, and Global only project files from the tree you have already logged.

#### Directory command families

* **Presentation and scope**: `1..9 view` changes the panel presentation. `0` does nothing on filesystem volumes. `Filter`, `Showall`, `Global`, and `Jump` change which projected file set or visible subset you are inspecting.
* **Filesystem changes**: `Attributes`, `Rename`, `Delete`, `Makedir`, and `New File` change metadata or create/remove entries. `Log` adds or reloads a logged root.
* **Create Link**: Press `N` to create a symbolic or hard link. The target starts with the selected directory or file. Press `s` or `h` before editing to choose a type, or `F3` at any time while entering the target. Use `Ctrl+U` to clear the prefilled path. Press Enter and provide a new name in the selected directory. In File, Showall and Global views, the link is created in the highlighted file’s directory. Relative targets are resolved from that directory. A destination that already exists is preserved. Lowercase `n` still creates an empty file.
* **Working-set control**: `Tag`, `Untag`, and `I` / `Invert Tags` define the set that later bulk commands consume. `I` flips tags only on filter-matching visible files in the selected directory.
* **Transfer and export**: `Copy`, `MoveDir`, `Output`, `Pipe`, and `Archive` act on the selected branch or on the tagged set, depending on the command. For a single directory, `Archive` suggests an editable `directory.tar` filename.
* **Batch (directory batches)**. Press B in a filesystem tree. Add roots with A or browse with F2 in the prompt. Review with P and N, remove with R, then copy with C or create an archive with Z. Esc cancels. Relative paths start at the logged root. Overlaps are traversed once. Hidden files are included. Unlogged branches are skipped unless selected explicitly. Completed copies remain after a failure.
* **Sync and Pathcopy**. `Y` previews a one-way directory update to an existing local destination using optional rsync. Review the plan and press Enter to apply or Esc to cancel. The directories must be distinct and neither can contain the other. Press Up in the destination prompt to recall a recent path and P in the history list to pin it. Enter keeps destination-only files. On Linux, D reviews one regular file for a move into a private recovery folder next to the destination. R restores one file. Type the exact relative path twice. Neither action overwrites a file. `Ctrl+Y` copies the directory with its path relative to the logged root.
* **Cross-surface actions**: `Compare` hands off to the compare flow, `Execute` runs a shell command with the current path, `Volume` switches logged volumes, `Dotfiles` toggles hidden entries, and `Quit` leaves ytnova.

## topic:file

```ytnova-help-meta
title: File Help
contexts: main.file
```

#### Overview

File mode is the main file-list view.
It owns file navigation, file-scoped commands, tagged actions, and export entry points.

#### File navigation

* **Presentation**: `1..9 view` stays in file mode and changes Name, Attributes, Owner, and Times plus Compact, size units, Mini preview, File detail, and the Git band where they apply. `0` does nothing on filesystem volumes.
* **Enter**: Log the selected archive from the disk file list. For ordinary files, switch between the embedded file window and full-screen file mode.
* **Columns**: `Left` and `Right` move across visible file columns. In single-column layouts they page backward and forward through the same list. In Compact file lists, [ narrows the columns, ] widens them, and { or } returns to automatic sizing.

#### File command families

* **Inspection**: `View`, `Hex`, and `Edit` open the selected file through the configured pager, hex viewer, or editor.
  Set `FORCE_INTERNAL_VIEWER=1` in the profile to use the built-in text viewer
  for both `V` (View) and `Ctrl+V` (View tagged). This setting takes precedence
  over `PAGER` and `TAGGEDVIEWER` for those commands.
* **Transfer**: `Copy`, `Move`, and `Pathcopy` operate on the selected file. `Copy tagged` and `Move tagged` apply the same target rules to the tagged set.
* **Tagged rename**. `Ctrl+R` previews changes to regular files on Linux and supported FreeBSD systems when native atomic no-replace is available. Use the usual wildcard pattern, `@number:item-#.*` for numbering, or `@lower:*` and `@upper:*` for ASCII case changes. Use `@replace:old:new` for literal replacement, `@keep:regex` to keep the first nonempty POSIX extended regex match, or `@remove:regex` to remove it. Unmatched filenames stay unchanged. Press Y to apply, N to skip, A to apply the remaining changes, or Esc to stop.
* **Working-set control**: `Tag`, `Untag`, `Tag all`, `Untag all`, and `I` / `Invert Tags` build or clear the set that later bulk commands consume. `I` flips tags only on matching visible files in the active list; Showall and Global limit it to their current result sets.
* **List control**: `Filter`, `Sort`, `Jump`, and `Dotfiles` change how the current file list is projected. The filter prompt still owns the tagged-only scope toggle on `Tab`. In the Sort prompt, use `I` to switch whether case matters and `O` to switch direction. Set `SORT_CASE_SENSITIVE=1` for case-sensitive sorting on newly logged volumes.
* **Metadata and creation**: `Attributes`, `Rename`, `Delete`, `New File`, and `Create Link` edit file state. `Log` opens `Log Path:` prefilled with the selected path; it accepts directories and recognized archive files only.
* **Output and shell handoff**: `Output`, `Pipe`, `Execute`, and `Archive` export the current file or tagged set. `Execute` expands the prefilled `{}` path, and `Ctrl+X` reruns the command once per tagged file.
* **Cross-surface actions**: `Compare` enters the compare flow, `Search tagged` narrows the tagged set by content, `Volume` switches logged volumes, and `Quit` exits ytnova.

## topic:archive-dir

```ytnova-help-meta
title: Archive Directory Help
contexts: main.archive-dir
```

#### Overview

Archive-Dir mode is the tree-style view inside a logged archive.
It mirrors directory work where the archive format permits it.

#### Archive directory navigation

* **Enter / Left / Right**: Navigate the virtual tree the same way as ordinary Directory Mode, but only within the currently opened archive.
* **Root handling**: `\` jumps to archive root from deeper nodes, and leaves the archive entirely when you are already at that root.
* **Archive scope**: Expansion state is virtual. It reflects archive contents, not a live writable filesystem tree.

#### Archive directory command families

* **Presentation and scope**: `1..0 view` selects the archive presentation; `9` stays inert in archives. `0` toggles Size, Packed, and Ratio for archive file rows. `Filter`, `Showall`, `Global`, and `Jump` still operate on the archive-backed visible set.
* **Archive-aware transfers and edits**: `Copy` and `Pathcopy` remain available when the archive supports copy-out. `MoveDir`, `Delete`, `Rename`, and `Makedir` appear only when the current archive format and access path support the required write-back operation. Directory transfers are recursive and reject a destination inside the source subtree. Common writable formats include `.tar`, `.tar.gz`, `.tar.bz2`, `.tar.xz`, and `.zip`; actual availability depends on the installed libarchive and archive properties.
* **Working-set control**: `Tag`, `Untag`, and `I` / `Invert Tags` operate on the current virtual directory scope. `I` flips tags only on filter-matching visible entries in the selected archive directory.
* **Transfers and export**: `Output`, `Pipe`, and `Compare` use archive-backed paths. `Log` and `Volume` switch away to other logged roots or volumes when needed.
* **Session controls**: `Dotfiles` toggles hidden archive entries where the format exposes them, and `Quit` exits ytnova.

## topic:archive-file

```ytnova-help-meta
title: Archive File Help
contexts: main.archive-file
```

#### Overview

Archive-File mode is the file-list view for archive-backed content.
Some filesystem commands are unavailable or become archive-aware here.

#### Archive file navigation

* **Presentation**: `1..8` keeps the usual file-view bands, while `9` remains a no-op because archive entries do not expose the Git band surface. `0` toggles Size, Packed, and Ratio for archive file rows.
* **Enter**: Return to Archive Directory Mode for the same archive.
* **List control**: `Jump`, `Filter`, and `Sort` still operate on the archive-backed visible file list.

#### Archive file command families

* **Inspection**: `View` and `Hex` open the selected archive entry without first moving you into an ordinary file-mode session.
* **Transfer**: `Copy` and `Pathcopy` use archive-aware copy-out paths and remain available on readable archives. `Move` appears only with archive write-back support. `Copy tagged` and `Move tagged` apply the same capability rules to the tagged archive set.
* **Working-set control**: `Tag`, `Untag`, and `I` / `Invert Tags` manage the current archive-backed working set. `I` flips tags only on matching visible entries in the current archive directory.
* **Mutation limits**: `Move`, `Delete`, and `Rename` exist only where the archive path supports write-back. `Execute` is not available in archive file mode.
* **Output and comparison**: `Output`, `Pipe`, `Compare`, `Search tagged`, and `View tagged` all stay scoped to the archive-backed list rather than a normal filesystem directory.
* **Log**: `Log` loads the selected archive entry as another archive when it is a supported archive format.
* **Session controls**: `Log`, `Volume`, `Dotfiles`, and `Quit` behave like their file-mode counterparts, but they may take you out of the current archive session.

## topic:filter

```ytnova-help-meta
title: Filter Help
contexts: prompt.filter,prompt.filter-tagged
```

#### Overview

Filters apply glob, exclusion, attribute, date, and size selectors to the current file-list family.
The prompt starts with `*`, which means all files.
Terms can be stacked by separating them with commas.

#### Syntax

* **Glob selectors**: `*` shows everything. `*.c` matches one pattern. `*.c,*.h` stacks multiple include terms.
* **Exclusions**: Prefix a term with `-`, for example `-*.o`, to subtract matching rows after the include terms.
* **Git ignores**: Prefix the filespec with `git:`, for example `git:*.c`, to omit ignored, untracked files. Use `git:` alone for no extra filename pattern. This requires Git and a logged path inside a worktree. Press `F5` to reread changed ignore rules.
* **Extended selectors**: Attribute tests such as `:r` or `:x`, date tests such as `>2023-01-01`, and size tests such as `>1M` can be mixed with glob terms.
* **Combinations**: `*.c,-*.tmp`, `*.c,*.h,>1M`, `:r,*.sh`, and `*.log,>2024-01-01,-debug*` are all valid compound filters.
Use normal glob-like patterns such as `*.c`, comma-separated unions such as `*.c,*.h`, exclusions such as `-*.o`, and extended selectors such as `:r`, `:x`, `>2023-01-01`, or `>1M`.
If your shell would expand the pattern before ytnova sees it, quote it at the shell prompt.

#### Scope

The filter always applies to the current file-list family: a normal file list, an archive file list, Showall, or Global.
`Tab` switches between all rows and tagged-only rows for that same visible family.
The tagged-only toggle is offered only when tags already exist in the current scope, and the prompt changes to `FILTER [tagged only]:` when it is active.

## topic:compare

```ytnova-help-meta
title: Compare Help
contexts: none
```

#### Overview

Compare covers diff-style viewing, target selection, scope selection, basis selection, and result handling.
Use the related compare topics for the prompt-by-prompt details.

#### Compare flow

Choose the target first.
Then choose the compare scope when the source is a directory.
Then choose the compare basis when the runtime offers more than one basis.
Finally choose which result class to tag on the source side.

#### Compare rules

* Logged-tree compare uses logged content only. It does not auto-log unopened `+` subdirectories.
* `FILEDIFF=internal` (default) opens an aligned read-only text comparison. Use `n`/`p` for differences, arrows and Home/End to scroll, `o` for side-by-side/stacked orientation, `F1` for help, and `Esc`/`q` to return. Narrow terminals require choosing a fitting orientation.
* Built-in comparison uses system `diff` on snapshots of regular text files up to 1 MiB and 32768 lines each. Binary/NUL input is rejected. Provider output is limited to 5 MiB and runtime to ten seconds; `Esc` cancels the provider.
* Set `FILEDIFF` to an external command to use that helper. `%1` and `%2` expand the two paths. When those placeholders are missing, ytnova appends source and target paths.
* From a filesystem file, enter the path to a member of a logged archive to compare its contents. Comparison receives a temporary copy, and changes to that copy do not change the archive.
* External directory/tree compare launches `DIRDIFF` or `TREEDIFF` instead of tagging runtime results.
* At an overwrite conflict, `J` compares the exact pending source and destination without another target prompt, then returns to that decision. Both inputs are temporary snapshots even for external `FILEDIFF` helpers.
* There is no separate compare-tagged-files mode. During tagged copy/move, conflict comparison covers only the current item.

The `[COMPARE]` section in `commands.conf` accepts aliases for the built-in comparison's next change, previous change, layout, help and quit actions. For example, `B | B | Next change | ACTION_COMPARE_NEXT_CHANGE |` adds B. Use the footer or F1 to check the active key.

## topic:compare-target

```ytnova-help-meta
title: Compare Target Help
contexts: prompt.compare-target
```

#### Overview

The compare target prompt selects the other file, directory, panel, or external viewer target.
Available choices depend on the active compare mode.

#### Target rules

Use `Tab` to complete the target path and `F2` to browse directories.

Enter one path.
The compare scope decides whether that one path is treated as a file target, a directory target, or a logged-tree target.

## topic:change-date

```ytnova-help-meta
title: Date Change Help
contexts: prompt.change-date
```

#### Overview

The date prompt accepts `YYYY-MM-DD` and optional `HH:MM[:SS]` time input for attribute edits.
`F3` cycles whether the entered value updates the modified time, accessed time, or both.

#### Scope choices

Use `modified` to change only the last-modified timestamp.
Use `accessed` to change only the access timestamp.
Use `both` to write the entered value to both timestamps.

#### Format rules

If you omit the time portion, ytnova keeps the current hour, minute, and second.
Tagged date edits use the same prompt and scope cycle.

## topic:compare-scope

```ytnova-help-meta
title: Compare Scope Help
contexts: none
```

#### Overview

The compare scope prompt chooses single-item, tagged-set, current-directory, or wider list-family comparison scope.
The exact options depend on the active surface.

#### Scope choices

Use `Directory` for one level.
Use `Logged tree` for the currently logged recursive tree.
Use `External viewer` when you want an external diff tool instead of tagged compare results inside ytnova.

## topic:compare-basis

```ytnova-help-meta
title: Compare Basis Help
contexts: none
```

#### Overview

The compare basis prompt chooses the matching criteria used for the current compare run.
Typical bases include name, size, time, and content-oriented comparisons.

#### Basis choices

Choose the cheapest basis that answers the question you actually have.
Use `Hash` only when metadata is not trustworthy enough.

## topic:compare-results

```ytnova-help-meta
title: Compare Result Help
contexts: none
```

#### Overview

Compare results can be displayed, filtered, and converted into a tagged working set for follow-up commands.
This topic covers the result-handling side of compare.

#### Result tagging

The compare command never rewrites files.
It marks the chosen result class on the active/source side so you can inspect, copy, move, or archive that subset next.

## topic:execute-file

```ytnova-help-meta
title: Execute File Help
contexts: prompt.execute-file
```

#### Overview

The file execute prompt starts with `{}` for the selected file path. Type the command before it and any following shell syntax after it.

#### Placeholder rules

`{}` stands for one selected file path, such as `mv {} /tmp` or `wc {} > count`.
When you use the tagged rerun path, the same command is repeated once per tagged file.

## topic:execute-dir

```ytnova-help-meta
title: Execute Directory Help
contexts: prompt.execute-dir
```

#### Overview

The directory execute prompt starts with `{}` for the current directory path. Type the command before it and any following shell syntax after it.

#### Placeholder rules

`{}` stands for the current directory path, such as `tar -cf archive.tar {}`.
The tagged rerun path still walks tagged files from the active list, not tagged directories from somewhere else.

## topic:search-tagged

```ytnova-help-meta
title: Search Tagged Help
contexts: prompt.search-tagged
```

#### Overview

Search tagged runs a text search over the tagged set and removes tags from non-matching files.
It is a narrowing operation on an existing working set.

#### Tagged search rules

Start by tagging a working set.
Then search only that set. The result is another, narrower tagged set because files that do not match lose their tags.

## topic:create-archive

```ytnova-help-meta
title: Create Archive Help
contexts: prompt.create-archive
```

#### Overview

Create archive builds a new archive from the tagged set first, or from the current selection when nothing is tagged. In a split filesystem tree, press B at the recursion prompt to archive both selected directories recursively. Their members keep paths relative to the common ancestor.
Archive format support depends on the chosen suffix.

#### Archive creation rules

Use `Tab` to complete the path or `F2` to choose a parent directory. Enter the archive filename after choosing the directory.

When the selected directory contains subdirectories, choose whether to include them. For a single selected directory, press `Enter` to accept the first available name, such as `directory.tar` or `directory.1.tar`. Type a replacement or move the cursor to edit the suggestion. Entering only a supported suffix finds an available name in that format.
Archive creation picks the tagged set first because tagging is the normal way to build a custom archive batch.

## topic:output

```ytnova-help-meta
title: Output Help
contexts: none
```

#### Overview

Output exports file contents or a catalog of names to a file or printer command.
The related output topics cover format, separator, and destination prompts.

#### Output model

`Output` is a batch export flow, not a viewer.
Ordinary directory output lists matching names in the current directory. In `Catalog` mode, directory output lists sorted paths relative to the current directory, using only logged contents on disk or in an archive. A trailing `/` marks a directory. File and tagged catalogs list names from the selection instead of reading the files.

#### Output order

Choose the destination class first: file path or Hardcopy.
When the destination is a file, `F3` cycles `Raw`, `Framed`, `Page break`, and `Catalog` before the final path is accepted.
Framed output asks for the separator string. Page break asks for a separator when exporting multiple files.
When the destination is Hardcopy, `F3` switches between `Raw` and `Catalog` before you accept the printer command.

## topic:output-format

```ytnova-help-meta
title: Output Format Help
contexts: none
```

#### Overview

Output format chooses how each exported file is framed in the batch.
Catalog writes one name per line in byte order.

#### Format choices

Use `Raw` when another tool will parse the output.
Use `Framed` or `Page break` when a human will read the exported batch.

## topic:output-destination

```ytnova-help-meta
title: Output Destination Help
contexts: prompt.output-destination
```

#### Overview

Output destination chooses file output versus Hardcopy first, then collects the final destination value.
For file output, `CWD` is the current working directory for bare filenames.
Press `F3` at the path or printer-command prompt to change the available format.
Framed output asks for a separator. Page break asks for a separator when exporting multiple files.
Hardcopy sends the chosen output to a shell printer command such as `lpr`, `lp`, or `cat > /dev/lp1`.

#### Destination choices

File output writes exported text to a path.
Hardcopy sends the exported data to the chosen printer command.

## topic:output-separator

```ytnova-help-meta
title: Output Separator Help
contexts: prompt.output-separator
```

#### Overview

Output separator appears for Framed output and for Page break output with multiple files.
Raw output bypasses this prompt.

#### Separator rules

The separator is reused between files for the current framed or page-break export.
It is not appended after the last file.

## topic:showall

```ytnova-help-meta
title: Showall Help
contexts: main.showall
```

#### Overview

Showall lists every file inside the current logged volume in one aggregated file list.
It keeps single-volume scope while flattening directory boundaries.

#### Showall behavior

* **Scope**: Showall flattens one logged volume into one file list. It never crosses into other logged volume roots.
* **Return path**: `Esc` returns to the directory you came from, and `\` jumps to the selected file's directory in that volume and keeps file focus.
* **List control**: `Sort`, `Filter`, `Jump`, and `Dotfiles` apply to the aggregated Showall result set rather than to each directory separately. The filter prompt still provides the tagged-only toggle on `Tab`.
* **Command family**: Showall reuses the File Mode command surface: `Attributes`, `Copy`, `Delete`, `Edit`, `Filter`, `Hex`, `Invert Tags`, `Compare`, `Volume`, `Log`, `Move`, `New File`, `Create Link`, `Pipe`, `Quit`, `Rename`, `Sort`, `Tag`, `Untag`, `View`, `Output`, `Execute`, `Pathcopy`, `Archive`, `Jump`, and `Dotfiles`. The difference is only the flattened single-volume scope.

## topic:global

```ytnova-help-meta
title: Global Help
contexts: main.global
```

#### Overview

Global lists files from every logged volume in one aggregated file list.
It keeps multi-volume scope while flattening directory boundaries.

#### Global behavior

* **Scope**: Global flattens every logged volume into one file list.
* **Return path**: `Esc` returns to the prior directory surface, and `\` jumps to the owner directory, including across logged volumes, and keeps file focus.
* **List control**: `Filter`, `Jump`, `Dotfiles`, and `Sort` operate on the aggregated Global result set. Repeating `G` is a no-op because you are already in Global.
* **Command family**: Global reuses the File Mode command surface: `Attributes`, `Copy`, `Delete`, `Edit`, `Filter`, `Hex`, `Invert Tags`, `Compare`, `Volume`, `Log`, `Move`, `New File`, `Create Link`, `Pipe`, `Quit`, `Rename`, `Sort`, `Tag`, `Untag`, `View`, `Output`, `Execute`, `Pathcopy`, `Archive`, `Jump`, and `Dotfiles`. The difference is the multi-volume scope and the cross-volume owner jump.

## topic:f7

```ytnova-help-meta
title: F7 Preview Help
contexts: overlay.f7-dir,overlay.f7-file
```

#### Overview

F7 preview overlays file preview controls on top of the underlying file-selection context.
The preview owns scrolling while the underlying selection still owns the file target. In single-pane preview, [ narrows the file list, ] widens it, and 0 restores the default width.

#### Preview navigation

* **Two scopes stay active**: the underlying file selection still moves with `Up`, `Down`, `PgUp`, `PgDn`, `Home`, and `End`, while the preview buffer scrolls with `Shift-Up/Shift-Down`, `Ctrl+P/Ctrl+N`, `Shift-PgUp/Shift-PgDn`, and `Shift-Home/Shift-End`.
* **Leaving preview**: `F7` removes preview without discarding the file selection. `Esc` removes the most recently added preview or split layer.
- **Composed preview**: `F7` and `F8` compose in either order. Default framed previews are stacked; `o` changes orientation, `Tab` focuses the other preview, and `Shift+F8` swaps complete panels. Uppercase `O` keeps selected-file Output, and configured user commands take precedence. `F5` refreshes both caches. `F7` removes preview, `F8` removes split, and `Esc` removes the latest layer. Each pane keeps its own target and viewport. Ordinary single-preview `Tab` stays in its pane. Archive extraction is capped at 64 MiB per member and caches are removed on exit.

#### Preview command families

* **File-mode command reuse**: Preview keeps the file-focused command family available: `Attributes`, `Copy`, `Delete`, `Edit`, `Filter`, `Invert Tags`, `Compare`, `Move`, `New File`, `Create Link`, `Rename`, `Tag`, `Untag`, `View`, `Output`, `Execute`, `Pathcopy`, `Archive`, `Jump`, and `Dotfiles`.
* **Tagged and bulk behavior**: `Ctrl+C` copies the tagged set, and `Ctrl+S` still runs Search Tagged without leaving preview.
* **Applications handoff**: `F9` opens the Applications menu from preview without closing preview first.

Set `PREVIEW_HELPER` to the absolute path of a trusted executable to render regular filesystem files as plain text. It receives the selected path as one argument. YtreeNova limits the run to 650 ms and 64 KiB and uses the built-in preview when rendering fails. Each panel caches independently. F5 refreshes the cache. For regular archive members the helper receives a private temporary file of at most 64 MiB.

Set `COMMAND_TERMINATOR=F12` only on terminals with bracketed paste to accept Execute or Pipe commands with F12. The default is off. Enter still submits and Esc cancels. An existing F12 binding takes precedence. An unframed paste can send a raw key sequence indistinguishable from a keypress.

## topic:f8

```ytnova-help-meta
title: F8 Split Help
contexts: none
```

#### Overview

Split mode keeps two panels active at once.
Use the split page for the live footer command list and this page for the shared split model.

#### Split controls

* **Panel ownership**: Each panel keeps its own selection, tags, logged volume, view bands, and restore state. Split mode changes only which panel is active for the next command.
* **Swap positions**: `Shift+F8` exchanges the left and right panels and keeps focus on the same panel.
* **Target defaults**: Copy, move, and compare prompts seed the inactive panel as the default destination or target, but you can still edit that default before the operation runs.
* **Leaving split**: `F8` returns to one-panel mode. `Tab` switches the active panel without merging state between them.

## topic:f8-dir

```ytnova-help-meta
title: F8 Split Help
contexts: overlay.f8-dir
```

#### Overview

The split-directory page combines split-only rules with the active directory-footer command list.

#### Split controls

* **Panel ownership**: Each panel keeps its own selection, tags, logged volume, view bands, and restore state. Split mode changes only which panel is active for the next command.
* **Target defaults**: Copy, move, and compare prompts seed the inactive panel as the default destination or target, but you can still edit that default before the operation runs.
* **Leaving split**: `F8` returns to one-panel mode. `Tab` switches the active panel without merging state between them.

#### Split directory commands

* **Batch** (B) reviews multiple directory roots from the active filesystem tree.

The active split-directory panel uses the same command families as Directory Mode: `1..9 view`, `Attributes`, `Copy`, `Delete`, `Filter`, `Global`, `Invert Tags`, `Compare`, `Volume`, `Log`, `Makedir`, `New File`, `Create Link`, `Pipe`, `Quit`, `Rename`, `Showall`, `Tag`, `Untag`, `MoveDir`, `Output`, `Execute`, `Archive`, `Sync`, `Pathcopy`, `Jump`, and `Dotfiles`.
The difference from one-panel Directory Mode is only panel targeting: prompt defaults point at the inactive panel where that makes sense, and `Filter` still owns the tagged-only toggle on `Tab`.

## topic:f8-file

```ytnova-help-meta
title: F8 Split Help
contexts: overlay.f8-file
```

#### Overview

The split-file page combines split-only rules with the active file-footer command list.

#### Split controls

* **Panel ownership**: Each panel keeps its own selection, tags, logged volume, view bands, and restore state. Split mode changes only which panel is active for the next command.
* **Target defaults**: Copy, move, and compare prompts seed the inactive panel as the default destination or target, but you can still edit that default before the operation runs.
* **Leaving split**: `F8` returns to one-panel mode. `Tab` switches the active panel without merging state between them.

#### Split file commands

The active split-file panel uses the same command families as File Mode: `1..9 view`, `Attributes`, `Copy`, `Delete`, `Edit`, `Filter`, `Hex`, `Invert Tags`, `Compare`, `Volume`, `Log`, `Move`, `New File`, `Create Link`, `Pipe`, `Quit`, `Rename`, `Sort`, `Tag`, `Untag`, `View`, `Output`, `Execute`, `Pathcopy`, `Archive`, `Jump`, and `Dotfiles`.
The difference from one-panel File Mode is only panel targeting: prompt defaults point at the inactive panel where that makes sense, and `Filter` still owns the tagged-only toggle on `Tab`.

## topic:history-dialog

```ytnova-help-meta
title: History Help
contexts: dialog.history
```

#### Overview

The history dialog reuses earlier prompt entries and supports pinning or deletion.
It is a shared helper surface for prompts that keep history.

#### History actions

* **Select entry**: `Up` and `Down` move through the current history list.
* **Scroll long entry**: `Left` and `Right` shift a long history line horizontally.
* **Pin**: `P` keeps an important entry at the top of the current history list.
* **Delete**: `D` removes the selected entry from the current history list.
* **Accept**: `Enter` reuses the selected entry.
* **Cancel**: `Esc` closes the dialog without reusing an entry.

## topic:volume-menu

```ytnova-help-meta
title: Volume Help
contexts: dialog.volume-menu
```

#### Overview

The volume menu lists loaded volumes, lets you switch to one, and can release a volume.
Loaded volumes keep independent in-memory state until released or reloaded.

`L` on the current logged path rescans it while preserving each bound pane's selected directory/file, viewport, focus, filespec and tags. Missing entries use a visible fallback. Canceling `Log Path:` restores the original pane state without rescanning.

#### Volume actions

* **Select volume**: `Up` and `Down` move through the loaded-volume list.
* **Switch volume**: `Enter` activates the selected volume.
* **Keep state**: Selecting the already active volume keeps its current in-memory state.
* **Release volume**: `D` unloads the selected volume unless it is the last remaining one.
* **Cancel**: `Esc` closes the menu.

## topic:applications-menu

```ytnova-help-meta
title: Applications Help
contexts: dialog.applications
```

#### Overview

The applications menu lists configured application presets.
Use `Enter` to select the highlighted preset, then ytnova returns immediately while the launched application continues on its own.
Use `E` to edit the applications catalog that backs application presets, and `Esc` to cancel.
Use `{}` for the file or folder currently selected in ytnova and `{input}` for the text you type when the preset asks for extra input.

#### Applications actions

* **Select preset**: `Up` and `Down` move through the preset list.
* **Launcher role**: `F9` is the named-preset launcher for repeat-heavy external workflows. It is distinct from ad hoc `eXecute`, which remains the one-off shell prompt with history and terminal-style output.
* **Return rule**: After a preset starts, ytnova returns directly to the working view without a blocking `PRESS ENTER` acknowledgment step.
* **Edit presets**: `E` opens the dedicated applications catalog so application presets can be changed without leaving the chooser family.
* **Selection and working directory**: `{}` inserts the currently selected file or folder. Presets start in that selection's directory context, so scripts without `{}` still run from the place you selected.
* **Prompt text**: `{input}` inserts the extra text you typed for the preset prompt.
* **Starter presets**: The bundled catalog starts with `xdg-open` launchers and includes commented examples for tools such as `mpv` or local helper scripts.
* **Cancel menu**: `Esc` closes the chooser without selecting a preset.

Press B to run the preset as a tracked background command with literal arguments. Only one tracked run is active at a time. Reopen F9 to see its result. The run is capped at 30 seconds and 64 KiB of output. Enter uses the configured launcher. Press S in F9 to stop the active background command.

## topic:f2-picker

```ytnova-help-meta
title: F2 Picker Help
contexts: dialog.f2-picker
```

#### Overview

The F2 picker browses for a path or preset supported by the active prompt.
It is a prompt helper, not a standalone mode, and it also exposes local volume cycling, path logging, and dotfile toggles without leaving the prompt.

#### F2 picker actions

* **Move in the tree**: `Up`/`Down` move the selection, while `Left` and `Right` collapse, expand, or enter subtrees.
* **Cycle loaded volumes**: `<` and `>` rotate through logged volumes in the picker.
* **Log a new path**: `L` logs a new directory or volume without leaving the picker.
* **Toggle dotfiles**: `` ` `` reuses the invoking view's dotfile visibility control inside the picker.
* **Select or cancel**: `Enter` selects the highlighted directory and `Esc` cancels the picker.
