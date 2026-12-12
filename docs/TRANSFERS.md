# Directory transfers

## Several directories at once

Press **B** in a filesystem tree. The highlighted directory starts the list.
At the logged root the list starts empty. This list is separate from file
tags and disappears when you leave the batch.

- Press **A** to add a directory. Type a path relative to the logged root,
  type an absolute path under that root, or browse with **F2**.
- Review the paths with **Up** and **Down** or **P** and **N**. Adding the
  same directory again selects its row. Press **R** to remove that row.
- Press **C** and enter an existing destination directory outside the
  selected trees. A relative destination starts at the logged root.
  A split filesystem peer supplies the initial destination.
- Press **Z** instead to choose the archive name and format. The usual
  archive overwrite confirmation and staged publication apply.
- Press **Esc** in the list to discard the batch. Esc in a progress window
  requests cancellation. Check any folders already created after a stopped
  or failed copy.

If the logged root is `/work`, selecting `a/assets`, `b/assets` and
`c/assets` keeps all three paths under the chosen destination or inside the
archive. A directory selected with one of its descendants is traversed once.
Files beginning with a dot and empty folders are included. Links inside the
trees remain links. The batch skips explicitly unlogged or unread branches
unless you select them. Selecting such a root reads its contents for this
transfer without changing its logged state. A directory symlink cannot serve
as a selection root.

The batch creates missing ancestor directories and refuses an existing output
root. A failed copy leaves completed files in place, reports the number of
failed roots, and continues with the next root. A source that cannot be read
stops archive creation before publication. Copy supports regular files, links
and directories. Files retain their permission bits and timestamps. Special
files, ownership, ACLs and extended attributes are outside the batch format.

## Single directories and files

Use **Ctrl+Y** in the filesystem tree to retain a directory's ancestors
relative to the logged root. For example, copying `a/assets` as `images`
to `/out` creates `/out/a/images`. Ordinary **C** copies the chosen
directory without those ancestors. Both skip unlogged subtrees for disk
destinations. Select the unlogged directory directly to include it.

For a regular archive member moved or copied onto an existing regular file,
press **G** at the conflict prompt. Edit the proposed name or accept it.
A late collision returns to the prompt without replacing the competing file.
Move removes the source only after successful publication. The target
filesystem must support hard links for this operation.

Tagged rename requires an exclusive system rename. Builds can use Linux or
FreeBSD `renameat2`, or Darwin `renameatx_np` with exclusive mode, when
the required flags are available. Unsupported operations fail without a
replacement fallback. Linux PTY tests cover an unavailable rename operation
and a file created after preview. Native BSD, Darwin and illumos execution
remain unverified.
