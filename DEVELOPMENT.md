# Development

YtreeNova Revamped is the Logan Pendragon Forge continuation of Rob Kam's YtreeNova and Werner Bregulla's Ytree. Use this repository for Forge development, releases, and bug reports. Preserve upstream authorship, the GPL, the `ytnova` command, and existing configuration and key bindings.

Read [Architecture](docs/ARCHITECTURE.md), [Specification](docs/SPECIFICATION.md), and [Known bugs](docs/BUGS.md). Prefer portable POSIX interfaces and existing system libraries. Preserve the single-threaded interface and independent logging of directory and archive trees.

Build with `make`. Run the checks in [TESTING.md](TESTING.md) and use a pull request to merge changes to `main`. The first Forge version is 1.0.0. See [CHANGELOG.md](CHANGELOG.md) for the Forge line and [docs/CHANGELOG.md](docs/CHANGELOG.md) for upstream history.

## Workspace companion

Keep the optional keyboard workflow in scripts/workspace.py and its state and planning logic in scripts/workspace_data.py. Keep native file operations independent and treat saved paths as private.
