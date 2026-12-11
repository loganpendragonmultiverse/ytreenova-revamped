# YtreeNova Revamped release verification

## Published 4.3.0 on December 11, 2026

[GitHub release](https://github.com/loganpendragonmultiverse/ytreenova-revamped/releases/tag/v4.3.0) · [Forge page](https://www.loganpendragonforge.com/open-source/ytreenova-revamped/) · [Catalog](https://www.loganpendragonforge.com/open-source/)

[PR 7](https://github.com/loganpendragonmultiverse/ytreenova-revamped/pull/7) merged by squash. The candidate `17fbb35825eb025595185b80a949d28bda66bb57` and published commit `0a2f648ab233cd551a5b0a533cb5e61acf00cd1a` both have tree `328b35db0e4a4bea7b7a407312d308fff45c10e6`. The annotated tag `v4.3.0` resolves to the published commit.

| Public asset | SHA-256 |
| --- | --- |
| ytreenova-revamped-v4.3.0-source.tar.gz | `df5e16fece7d934009e5993e9f5a34f5c1b8eff1206c53124fad7f4b5588c9dc` |
| SHA256SUMS | `ab0be1407e6eb273ea047878d6e98db77e0dfe633b38db2918d78e8ab6bc23b1` |

The two public files matched the upload. The tar stream identified the published commit. A clean extraction, build and staged install on Ubuntu 24.04.5 reported `ytnova 4.3.0`. The Forge catalog HTML, JSON, project page, screenshot and sitemap matched their staged hashes. The release link returned HTTP 200.

Full QA 48878625620 and Baseline CI 48878625796 each ran 1,975 passing tests. The first sanitizer log contained an archive-move assertion failure masked by the logging pipeline. Five focused sanitizer repetitions passed, then hosted job 150346785084 passed all 1,975 tests. Fedora smoke 48878625514, CodeQL 48878625586, tagged packaging 48895912572 and merged baseline 48895851073 passed.

## Unreleased 4.5.0 investigation

Rob Kam reported these cases. All reproductions used disposable Linux terminal fixtures on the published tag. The development branch keeps the release version unchanged until release preparation.

| Case | Result | Evidence |
| --- | --- | --- |
| Esc in tree mode | Already worked in the fixture | After Down, Esc and a cancelled filter, the same directory, tree mode and header file remained visible. |
| Create 00 | Reproduced and fixed on Linux | The watcher replayed the creation already applied to the tree. Consume one matching child creation and refresh when other events are present. An external file still appeared automatically. |
| Right filter | Already worked in the fixture | With the left filter set to `*.h`, the new right prompt started at `*`. |
| Showall on the right | Reproduced and fixed | The left summary showed another directory's header file. Restrict the shared projection to its owning pane. Both right-side C files remain visible and Enter opens the left directory's matching header. |
| Up after Tab | Reproduced and fixed | The header and files moved but the highlight remained on the last row. Synchronize active window handles on return from Showall. Compare the selected terminal attributes before and after navigation. |
| Return from df -f | Reproduced and fixed on Linux | Skip the explicit rescan for simple df queries. GNU df rejects -f. A valid df -h also returned without scanning. Redirection and touch still triggered refresh. |

The fixture logs 120 siblings and counts directory opens. Both mkdir and df -f went from 120 sibling opens to zero. One normal run measured 0.130 s and 0.142 s respectively from submit or return to the next filter prompt, including PTY overhead. These are observations, not a performance guarantee. No WSL /mnt/c, BSD or illumos measurements were taken.

The sanitizer workflow now propagates pipeline failure. Archive and panel tests wait for observable state changes. The tests are in `tests/test_rob_tree.py` and `tests/test_return_scan.py`. The latter uses Linux inotify and a disposable opendir probe.

See [release scope](RELEASE_SCOPE.md) for deferred work. Preserve selective logging, the GPL, existing configuration and the ytnova command, and credit Rob Kam and Werner Bregulla.

On the development branch, 111 related terminal tests passed in 280.60 seconds. Nine focused sanitizer cases passed in 50.63 seconds. The complete hosted suite is still pending for the next release.
