# Packaging YtreeNova Revamped

The installed command is `ytnova`. This guide describes building and staging that application; it does not establish acceptance into a distribution or native platform verification.

## Build and stage

Use GNU Make, a C compiler, development headers/libraries for ncursesw, terminfo, readline and libarchive, Python 3, and the standard `install` and `gzip` tools. Python generates the help/manpage and gettext catalogs without requiring `msgfmt`. The default linker library list targets Linux; a native port must verify its own library names and compiler settings. Developer pytest/coverage/static-analysis dependencies are separate from the runtime package.

Build with the final prefix before staging because runtime catalog paths are compiled into the executable:

```sh
make clean
make PREFIX=/usr
make PREFIX=/usr DESTDIR="$PWD/pkgroot" install
"$PWD/pkgroot/usr/bin/ytnova" --version
```

`DESTDIR` changes the staging root, while `PREFIX` names the final installation location. Keep `PREFIX` consistent between build and install. A staged binary run verifies startup but does not relocate its compiled `/usr/share` lookup paths into `pkgroot`; packaged-data lookup should also be tested in the eventual isolated package environment. Built-in default configuration files remain available as fallbacks; packaged translations still require the catalogs at their intended runtime paths.

Packagers can supply `CC`, `CPPFLAGS`, `CFLAGS`, `LDFLAGS` and `LDLIBS`. Project-required flags remain separate. When using an SDK/sysroot, pass the toolchain's include/library search settings through those variables. There is no separate installed developer SDK, exported library or header-install target. Do not put a temporary build-machine SDK path into a shipping RPATH/RUNPATH; dependency resolution belongs to the target package/toolchain. Check the resulting executable with the platform's binary inspection tools.

## Installed assets

| Destination relative to `PREFIX` | Source / behavior |
|---|---|
| `bin/ytnova` | Executable, mode 0755 |
| `share/man/man1/ytnova.1.gz` | Generated manpage, mode 0644 |
| `share/ytnova/ytnova.commands` | Default custom-command catalog |
| `share/ytnova/ytnova.applications` | Default application catalog |
| `share/ytnova/commands/*.conf` | The shipped language-specific command presets |
| `share/ytnova/ytnova.themes` | Default theme catalog |
| `share/locale/<language>/LC_MESSAGES/ytnova.mo` | Compiled catalogs from `po/*.po` |

Data and catalog files use mode 0644. `BINDIR`, `MANDIR`, `MAN1DIR`, `DATADIR` and `YTNOVA_DATADIR` can be overridden; compile with the intended data-path values too. Runtime configuration stays user-owned; installation does not seed a user's profile. Optional external commands configured in the catalogs, and tools such as `file` or Git for extra metadata, are distinct from the linked runtime libraries.

The shadow-install guard checks for existing user-local `ytnova` artifacts. Run package builds with a clean build HOME rather than changing or removing a user's files. The fixture tests exercise that guard separately.

For a reversible staged uninstall, keep the same source asset manifest and variables:

```sh
make PREFIX=/usr DESTDIR="$PWD/pkgroot" uninstall
```

Uninstall removes the shipped presets and language catalogs by name. An owned-file removal failure stops Make with a nonzero result; empty-directory cleanup remains best effort. It leaves unrelated presets/catalogs and nonempty shared directories intact. Distribution package managers should use their recorded file manifest for removal; this target is for source/staging workflows. It does not migrate malformed locale paths created by older source-install recipes.

## Source, licenses and version

`Makefile` is the source of `VERSION` and `VERSIONDATE`. Existing source releases use `v<major>.<minor>.<patch>`; the tag workflow checks the tag against `VERSION`, creates a `git archive` source tarball and verifies its SHA256 manifest. There is no `make dist` target or checked-in native distribution package recipe. A local build is not a published release.

Keep `LICENSE.md`, author attribution in `docs/AUTHORS.md`, and the notice in vendored `include/uthash.h` with the corresponding source. The install target currently installs the manpage but no license/documentation directory; binary-package recipes must place the applicable notices according to distribution policy. This guide does not choose a new SPDX expression or change existing licensing.

## Readiness evidence

Run `pytest -q tests/test_staged_install.py tests/test_install_shadow_guard.py` in the project test environment. Generated temporary projects exercise the actual Make install/uninstall recipes, including catalog generation, file content/modes, exact layout, removal ownership and staging containment. Their executable is a fixture, so also build and run the actual application and perform a fresh-prefix staged smoke check.

Package readiness still requires the final frozen source's full tests, protected hosted checks and review, target-platform build/runtime checks, and an actual distro package build where a recipe exists. Third-party maintainers decide repository acceptance independently. Linux staging evidence cannot stand in for BSD/illumos execution or distro acceptance.

For the staging and directory-variable conventions, see the [GNU Coding Standards directory-variable guidance](https://www.gnu.org/prep/standards/html_node/Directory-Variables.html).
