# Recover a destination-only file

Use **Y** in the source directory and choose an existing, separate destination. Regular sync always keeps destination-only entries. Review update rows and press Enter to apply them, or Esc to cancel. A sync can replace matching files. Keep independent backups.

## Move one file out of the destination

1. In the sync preview press **D**. This leaves the update plan without applying it.
2. Type a path relative to the destination, for example `notes/old.txt`.
3. Verify the action and retype the same name to approve. Esc cancels. If the name cannot be shown in full, widen the terminal and retry.

A supported Linux filesystem moves this one file by exclusive rename into a private sibling of the destination named `.ytnova-recovery-DEVICE-INODE`, retaining the relative path. The destination's filesystem identifiers select the recovery directory. No expiry or automatic purge applies. No recursive option is provided. A cancelled review can leave empty recovery directories.

## Restore after a restart

Open Y for the same source and destination and press **R** in the preview. Enter the relative file name twice. All parent directories must exist. If the target already exists, the saved version remains in recovery. Compare the files before moving either one yourself. If the destination was replaced or moved between filesystems, locate the saved file directly in the original parent with hidden entries visible.

## Safety boundaries

Only single-link regular files with visible path components qualify. The source must lack the entry at removal time. Symlinks, dot-prefixed components, traversal, missing destination parents, unsupported exclusive rename and cross-device moves are refused. The destination parent must allow a private recovery folder on the same filesystem. Selecting another sync root that contains recovery directories is discouraged.

Keep other writers off the two trees during approval. The program holds open descriptors, rechecks identity, size and timestamps, and refuses replacement. A failed post-move check attempts a non-overwriting return. On a failure, inspect both paths. A process interruption leaves a file at its original or recovery path. This operation does not guarantee recovery from media failure or concurrent writes through another process's open file descriptor.
