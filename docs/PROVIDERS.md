# Preview helpers, applications and command entry

On a fresh profile, F7 uses the built-in preview and Enter submits commands.
To try a preview helper, add the following to your profile, replacing the path
with an executable you trust. The other settings work independently.

```ini
[GLOBAL]
PREVIEW_HELPER=/usr/local/bin/my-preview
HELPER_THEME=1
FORCE_INTERNAL_VIEWER=0
COMMAND_TERMINATOR=off
```

## Bounded commands

| Action | Input | Time limit | Standard output |
| --- | --- | --- | --- |
| F7 preview helper | One regular file path | 650 ms per render | Up to 64 KiB of plain text |
| F9 then B | One configured application and its arguments | 30 seconds | Up to 64 KiB, discarded |

Both actions run an argument vector in a private process group. Standard
input and error point to `/dev/null`. The runner terminates the group and
reaps its child on completion, cancellation, timeout or excess output.
These limits apply to the command itself. Helpers run with your account's
permissions and can change files. Choose trusted programs that stay in their
process group, and treat file contents and names as untrusted data.

### F7 preview

Set `PREVIEW_HELPER` to an absolute executable path without options. The
helper receives a regular disk file or a private temporary copy of a validated
archive member. An archive member exceeding 64 MiB is refused before rendering.
Use the path as supplied. A temporary copy can have a different name and
extension from the member.

Write the rendered text to standard output and exit successfully. Empty
output, disallowed control bytes, failed execution or a resource limit returns
the pane to its built-in preview. No partial output is displayed. Pending
terminal input can cancel a render and remains available for navigation.

Each pane caches its result. F5 invalidates the caches and retries the helper.
Collapsing the split clears the hidden pane's temporary files. Closing preview
clears both panes. To disable the helper, clear `PREVIEW_HELPER`.

### F9 applications

In `applications.conf`, use one entry per line. For example, this entry
passes a selection and a prompted value as separate arguments.

```text
Report | Report name | /usr/local/bin/report {} {input}
```

B starts one tracked application in the active launch directory. The parser
accepts quoting and backslash escapes, with up to 63 arguments including the
executable. Unquoted shell operators are rejected. Use standalone placeholders
as shown above. If you explicitly launch an interpreter it can execute code,
so keep user input out of program text.

Reopen F9 to check the running label or the last result. Press S to request
cancellation of the tracked job, regardless of which row is highlighted.
Wait for the result before starting another job. Enter continues to use the
normal launcher. Interactive commands, viewers and shell prompts retain their
own execution rules.

## Viewing files

`FORCE_INTERNAL_VIEWER=1` selects the built-in viewer for View and View Tagged,
including archive members. With external viewing enabled, `HELPER_THEME=1`
can pass the current theme to recognized simple vim, nvim and less invocations
for that launch only. Custom helpers keep their own settings. No editor or
pager configuration file is rewritten. German translations cover the
application controls, job outcomes and tagged viewer labels.

## Optional end key

Set `COMMAND_TERMINATOR=F12` to accept a nonblank X or P command with F12.
Enter still works, and Esc cancels. The prompt shows F12 when enabled.
Other prompts retain their existing keys. The setting accepts only `off`
and `F12`. It stays inactive without the ncurses F12 binding for
`ESC [ 24 ~` or if the temporary paste bindings are unavailable.
A custom F12 binding in any command context also keeps the option inactive.

Use this option only with terminals that support bracketed paste. Within
properly framed paste, the prompt accepts printable ASCII, converts tabs and
line breaks to spaces and ignores action keys including F12. Review the line
before submitting. Shell punctuation, quotes, backslashes and the letters
`F12` do not submit it. Unframed terminal input gives the application no way
to distinguish a pasted raw F12 escape sequence or an Enter key from a
physical keypress. Leave the option off if your terminal strips paste markers.

## Focused checks

From a built checkout, run

```sh
pytest -q tests/test_bounded_providers.py tests/test_command_terminator.py \
  tests/test_f9_background.py tests/test_preview_helper.py \
  tests/test_helper_theme.py tests/test_runtime_capture.py
```
