# YtreeNova Revamped

YtreeNova Revamped is a keyboard-first file manager for Unix-like systems. Log selected directory trees and archives independently, then filter and work across them in one or two panels.

Before opening an issue or suggesting a feature, please check [BUGS.md](docs/BUGS.md) and [ROADMAP.md](docs/ROADMAP.md) first, so as not to create a duplicate if it is already listed.

## Current release 5.6.0

Choose named directory sets and breadcrumbs with the optional Python workspace navigator. Resume scans with directory revalidation and inspect space, conflicts and private receipts before copying files. The companion does not copy, delete or automatically reverse files. Native controls are unchanged.

## 5.5.0 highlights

- Use Y for a one-way sync preview. Enter retains destination-only files. On supported Linux systems, D separately reviews one file for recovery and R restores a file.
- Require the exact relative file name twice. Recheck file identity and preserve a late replacement instead of overwriting it.
- Verify source builds, command handling, preview cleanup and recovery after interruption.
- Use the F7 preview helper on regular archive members through a private temporary file with a 64 MiB limit. Keep the built-in fallback.
- Press S in F9 to stop the active background preset. Tagged viewers respect internal-viewer and helper-theme settings.
- Optionally set COMMAND_TERMINATOR=F12 for Execute and Pipe prompts in supported terminals. Enter still works.

## Quick links
- [Recovering a destination-only file](docs/SYNC_RECOVERY.md)
- [Preview helpers and application presets](docs/PROVIDERS.md)
- [Directory transfer guide](docs/TRANSFERS.md)

- [CHANGELOG.md](CHANGELOG.md) — Forge release history
- [Release scope](docs/RELEASE_SCOPE.md) — what is available and what remains
- [USAGE.md](docs/USAGE.md) — user guide and key reference
- [quickstart.md](docs/quickstart.md) — developer setup
- [CONTRIBUTING.md](docs/CONTRIBUTING.md) — contribution guidelines
- [Documentation Map](docs/README.md) — complete project documentation index

<p align="center">
  <img src="docs/screenshots/split_archive_home.png" alt="YtreeNova F8 split screen: left panel browsing /home/rob/scripts.tar.gz, right panel showing the ~ tree with scripts inactive and its files in a small window." width="84%">
</p>

YtreeNova logs filesystem hierarchies into memory, so you can work across whole volumes, not just one directory at a time. Use tree + file-list views, Showall/Global views, tagging, fast filtering, split-screen workflows, preview, and archive-as-directory operations (including in-archive copy/move/rename/delete/mkdir where supported).

## Background

Rob Kam started [YtreeNova](https://github.com/robkam/ytreenova) in October 2025 from Werner Bregulla's [Ytree v2.10](https://www.han.de/~werner/ytree.html). YtreeNova Revamped continues that work as an independently maintained Logan Pendragon Forge project. It retains the `ytnova` command, configuration paths, upstream history, and [GPL license](LICENSE.md). See [AUTHORS.md](docs/AUTHORS.md) and the [upstream changelog](docs/CHANGELOG.md).

It remains in the [XTree](https://www.xtreefanpage.org/lowres/x10dirja.htm)/Ytree family of full-tree logging and tagging file managers: scan a hierarchy first, then navigate, filter, tag, view, and operate across the logged set as a whole. YtreeNova focuses on feature completeness for Unix power users, with split-screen work, integrated preview/autoview, archive-as-directory operations, and contemporary POSIX-oriented internals rather than old-system portability.

Many file managers today function as "browsers"—they look at one directory at a time and rely on the OS to fetch files on demand. YtreeNova keeps the logger model: it scans ("logs") entire drive hierarchies into memory. This treats the filesystem as a database, allowing you to **Show All** files in a flat view, filter across thousands of subdirectories instantly, and perform bulk operations on tagged files regardless of their location.

## Development Methodology

This project is an experiment in AI-assisted systems engineering. The codebase was not simply "ported"; it has been reworked toward feature completeness and maintainability.

In practice, the human maintains design ownership and quality control, while AI is used as an implementation assistant. This requires substantial iteration, verification, and architectural guardrails for each meaningful change. The goal is to show that LLM-assisted development can still meet normal project standards when the process is disciplined, specification-driven, and strongly validated.

Quality claims are backed by repository-visible gates and documentation:
- [AUDIT.md](docs/AUDIT.md): required QA/audit loop and merge gates.
- [TRUST.md](docs/TRUST.md): safety posture, limits, and code-level evidence pointers.
- [PR_GATE.md](docs/PR_GATE.md): governance and merge-readiness checks.

## Features

*   **Classic XTree Interface:** Directory Tree + File List layout.
*   **Split Screen Mode (F8):** Manage two independent file panels side-by-side. Press Shift+F8 to swap their positions.
*   **File Preview (F7):** Preview files in either panel, with independent targets and scrolling in split mode.
*   **Read-only Comparison (J):** Inspect aligned text changes, jump between changes, and use wide side-by-side or narrow stacked layouts. The configured external comparison command remains available.
*   **Contextual Help (F1):** Main directory, file and archive topics show the active bindings for modeled actions.
*   **Multi-Volume Support:** Log multiple drives or archives simultaneously and switch instantly.
*   **Archive Handling:** Read archives and, where supported, write/update archive contents via `libarchive`.
*   **Advanced Filtering:** Filter by RegEx, Attribute, Date, and Size.
*   **Configurable Color Themes:** Customize UI colors to match workflow preferences.
*   **Modern Architecture:** C99 with explicit context passing for pane and session state. See [ARCHITECTURE.md](docs/ARCHITECTURE.md).
*   **Auto-Refresh:** Inotify integration for live directory updates.
*   **External Viewers:** Associate specific file extensions with external programs (images, PDFs, etc.).
*   **User Commands:** Bind keys to custom shell commands/scripts for infinite extensibility.
*   **Kitty Keyboard Protocol:** A supporting terminal distinguishes `Ctrl-m` from `Enter`, so `Ctrl-m` moves tagged files. In Kitty, add `keyboard_protocol kitty` to `~/.config/kitty/kitty.conf` and restart the terminal. Terminals without protocol support silently use the legacy `Ctrl-n` tagged-move binding.

With `PREVIEW_HELPER`, F7 can run a bounded external renderer. F9 can track a bounded background preset. Configure supported comparison bindings and helper theming in the user profile and commands catalog.

## Installation

### Prerequisites

*   **C Compiler** (GCC or Clang; Clang is required for fuzz targets)
*   **ncurses** (libncurses-dev / ncurses-devel)
*   **readline** (libreadline-dev / readline-devel)
*   **libarchive** (libarchive-dev / libarchive-devel)
*   **rsync** (optional, for one-way directory sync)
*   **lcov** (for baseline coverage reports)
*   **llvm-symbolizer** (recommended for sanitizer/fuzz stack traces)

### Build from Source

```bash
# Clone the repository
git clone https://github.com/loganpendragonmultiverse/ytreenova-revamped.git
cd ytreenova-revamped

# Compile (Optimized Release Build)
make

# Install
sudo make install

# Uninstall
sudo make uninstall
```

*Note: Developers can compile with AddressSanitizer enabled by running `make DEBUG=1`.*

## Platform verification

Linux is the release-validation target. Build and stage the source with the dependencies above. [Source installation guidance](docs/PACKAGING.md) explains `PREFIX`, `DESTDIR` and runtime data paths.

A FreeBSD 15.1 guest passed a clean build, staged installation and 41 selected core entrypoint tests on the preceding matching core source. The final help and release composition has not completed native FreeBSD verification. OmniOS/illumos verification remains incomplete. These results do not establish native binary packages, all-BSD support or distribution acceptance.

<details>
<summary>Earlier development and build reports</summary>

Earlier development and build reports cover WSL Ubuntu 24.04.4 LTS with GCC 13.3.0, Arch Linux with GCC 16.1.1, Fedora Linux 45 prerelease with GCC 16.1.1, and Ubuntu 26.04 LTS with GCC 15.2.0.

</details>

## Known limitations

- Downloads contain source code and a checksum. Build the source on the target system. Final native BSD and illumos runtime verification is pending.
- Tagged rename requires a Linux, FreeBSD or Darwin system and filesystem with native atomic no-replace support. Generated copy and move names cover regular files and supported writable archive destinations. Filesystem destinations need hard-link support. Ordinary directory sync preserves destination-only files. Individual recovery moves require Linux exclusive rename and a writable parent on the same filesystem.
- See the [release scope](docs/RELEASE_SCOPE.md) for the tested platforms, completed work and remaining qualifications.

## Documentation Guide

Start with the **[Documentation Map](docs/README.md)** for the complete user, contributor, governance, and internal-development documentation set. The quick links above remain the shortest route to common landing-page destinations.

## Project Structure

```text
ytreenova/
├── src/                 C source files
├── include/             C headers
├── tests/               pytest/pexpect test suite
├── scripts/             helper scripts (build and tooling)
├── docs/                user, developer, and process documentation
├── etc/                 manpage source and related assets
├── build/               build artifacts
├── obj/                 object files
├── coverage/            coverage outputs
├── Makefile             primary build/test targets
├── README.md            project overview
└── AGENTS.md            Codex/agent discovery stub
```

---

## Reporting Issues

If you find anything amiss, you can report it using [GitHub Issues](https://github.com/loganpendragonmultiverse/ytreenova-revamped/issues).

For security-sensitive bugs, report privately via [SECURITY.md](SECURITY.md).

Feature requests and enhancement ideas are welcome too. Suggestions are appreciated, but not every request can be implemented.

It will help us to address the issue if you include the following:
*   **OS & Configuration:** (Distro, Terminal type, etc.)
*   **YtreeNova version:**
*   **Steps to Reproduce:**
*   **Expected Behavior:**
*   **Actual Behavior:**

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines. See [SPECIFICATION.md](docs/SPECIFICATION.md) for behavioral requirements, and [ARCHITECTURE.md](docs/ARCHITECTURE.md) to understand the system design before submitting code.
Contributions do not need to be low-level C internals: bug reports, documentation updates, typo fixes, wording/UX clarifications, and translations are all valuable.

## License

YtreeNova is free software distributed under the GPL. See the [LICENSE.md](LICENSE.md) file for details.

## Contributors

For detailed authorship, see [AUTHORS.md](docs/AUTHORS.md).

## Optional workspace companion

Run `python3 scripts/workspace.py studio ~/Projects /mnt/archive` from the source
tree. Return with `python3 scripts/workspace.py studio`. Use a distinct set name
for each selection of roots. The companion does not change native key bindings.

Use Tab to cycle roots, arrows and Enter to select a directory, **b** to choose
an ancestor and **/** to assign an independent shell-style glob. **v** launches
the installed ytnova with the active directory and filter. **s** scans and
rechecks directory identities. Ctrl+C saves progress. Return and press **s**
to resume. Unavailable or replaced roots require manual attention.

**p** reviews a possible copy into the next panel's directory, matching only
regular files in the current directory. It skips links, lists conflicts, and
shows required and free bytes. No copy takes place. After using the normal
native tools to perform a copy, **r** checks the latest receipt for matching
content in both locations. Always check ownership before manual recovery.
**q** closes the current review or exits. State and one receipt per set include
paths, file sizes and hashes. They stay in the account's private
`$XDG_STATE_HOME/ytnova-workspaces` (default `~/.local/state/ytnova-workspaces`).
