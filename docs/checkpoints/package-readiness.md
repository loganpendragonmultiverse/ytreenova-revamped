# Staged package asset ownership

Base `edf7952`; isolated worktree `ytreenova-package-readiness`, branch `forge/package-readiness`. The F7 proposal remains artifact-only at `bda26fc` in its separate worktree. No root checkout, version, CI policy, external correspondence or publication was changed.

## Inventory and scope

- `Makefile` owns version, final runtime data-path defines, the C executable, generated man/help/catalogs and install/uninstall recipes. `PREFIX` defaults to `/usr/local`; `DESTDIR` prefixes staged destinations. Packager CPPFLAGS/CFLAGS/LDFLAGS/LDLIBS are kept separate from required project flags.
- Installation sources are `etc/ytnova.commands`, `etc/ytnova.applications`, `etc/ytnova.themes`, `etc/commands/*.conf`, `po/*.po`, generated `build/ytnova.1` and `build/ytnova`. Runtime data readers remain unchanged.
- `scripts/generate_help_assets.py` and `scripts/compile_mo.py` use Python's standard library. The install smoke fixture copies those actual scripts/assets and the real Makefile, supplies a generated executable, and runs the actual Make recipes. Its stub proves recipe behavior; actual application validation is separate below.
- `.github/workflows/release.yml` checks a `v` tag against Makefile VERSION and creates a git-archive source tarball/checksum; Fedora smoke stages `/usr` assets. No Make dist target, checked-in native distro recipe or separately installed SDK/library/header interface exists. CI and release workflows remain unchanged.
- LICENSE.md, docs/AUTHORS.md and the vendored uthash notice remain intact in source. No SPDX reclassification or new license-install policy was introduced. Packaging guidance states the existing install target does not populate a license documentation directory; distro recipes retain responsibility for their applicable notices and acceptance.

## Red/green and correction

Generated temporary-project tests reproduced four failures: locale installation created `share/locale/build/locale/de/LC_MESSAGES/ytnova.mo/LC_MESSAGES/ytnova.mo`; uninstall retained catalogs; the preset wildcard removed a foreign conf file; unstaged empty directories were removed because cleanup omitted DESTDIR. All test prefixes, stage roots and affected unstaged directories were inside pytest temporary fixtures. No global install/uninstall was performed.

The complete baseline was **4 failed in 1.14s**, `/tmp/ytnova-package-readiness-red.log`. The exact asset manifest isolates the locale-install failure; uninstall separately discovers the actual installed catalogs, so its failure is not merely a missing-catalog setup assertion.

The locale loop now derives language names with POSIX shell prefix/suffix removal instead of incorrectly escaped sed. Uninstall removes only shipped preset basenames and source-listed language catalogs, retains foreign data/nonempty directories, and applies DESTDIR to every cleanup destination. No old malformed-path migration, runtime lookup, user-profile mutation or staging-root relocation policy was added.

The final fixture/shadow-guard set passed **7 tests in 1.14s**; see `/tmp/ytnova-package-readiness-final-tests.log` for authoritative timing. The earlier first corrected run was 7 passed in 1.12s. Quality initially classified a literal fixture output assertion as prose; the assertion was replaced by stronger installed/source executable byte and execution parity. No scanner classification, baseline, suppression or exception was changed. `make qa-code-quality` passed, `/tmp/ytnova-package-readiness-quality.log`.

## Actual application verification

A clean `make PREFIX=/usr` with the host SDK include/library search paths passed; no task-local RPATH was supplied. Log `/tmp/ytnova-package-readiness-build.log`. A temporary DESTDIR install produced eight package files, including the correct German catalog. The installed command printed `ytnova 2.0.0 (December 2026)`. `readelf -d` showed no RPATH/RUNPATH or SDK path in dynamic tags. Actual staged CLI plus install/shadow tests passed **13 tests in 2.65s**, `/tmp/ytnova-package-readiness-staged-tests.log`.

The corrected actual staged uninstall then removed all eight recorded package files. Stage manifest and round-trip result are in `/tmp/ytnova-package-readiness-stage.json`; install/uninstall logs are `/tmp/ytnova-package-readiness-stage.log` and `/tmp/ytnova-package-readiness-uninstall.log`. The initial combined staging command completed installation and dynamic-tag checks but failed in later shell quoting before pytest; installation was verified before running only the unexecuted tests. No operation with an uncertain outcome was repeated.

`docs/PACKAGING.md` records the reproducible prefix/staging recipe, installed assets, SDK flag boundary, licensing inventory and readiness limits; docs/README.md links it. GNU directory-variable guidance was consulted; no task-specific SDK paths appear in the shipping recipe.

Independent review is required before integration. Full frozen-source pytest, protected hosted checks, actual distro package builds/maintainer acceptance and BSD/illumos execution remain parent-coordinated gates. The generated fixture/staged Linux round trip is package-build preparation evidence, not third-party acceptance or native verification. No version bump, release/package upload, Forge listing or public download/checksum verification was attempted.


## Removal-error audit correction

Root review reopened the initial scoped PASS: the two newly added uninstall loops did not preserve the prior standalone-rm error contract. Actual Make configuration is `SHELL=/bin/sh` and `.SHELLFLAGS=-c`, so a later successful preset removal or ignored directory cleanup could mask a failed owned-file removal.

Two controlled fixture-only rm shims return 73 for the exact owned preset or catalog path. Both tests reproduced false Make success: **2 failed in 0.91s**, `/tmp/ytnova-package-rm-failure-red.log`. No permission manipulation or global removal was used. Both rm commands now use `|| exit $$?`, preserving immediate nonzero propagation while directory cleanup remains best effort. The preset test also proves every later source-manifest preset and the theme remain after the first removal failure.

The final install/uninstall/shadow cluster passed **9 tests in 1.73s**, `/tmp/ytnova-package-rm-failure-final-tests.log`. Quality passed at `/tmp/ytnova-package-rm-failure-quality.log`, with no new exceptions or classifications. A direct hardcoded `.conf` path assertion initially triggered the implementation-string heuristic; checking all subsequent manifest-derived presets both strengthens early-stop coverage and avoids confusing a package path with C source inspection. The independent unchanged `/tmp/ytnova-package-failure-audit.py` now reports `returncode=2 false_complete=False` for both paths; replay log `/tmp/ytnova-package-rm-failure-independent-replay.log`.

A further clean PREFIX=/usr build passed after this correction, `/tmp/ytnova-package-rm-failure-build.log`. Independent delta re-audit of the amended commit remains required before integration; the initial seven happy-path cases alone were insufficient for this error contract.
