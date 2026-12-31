# Testing

On Debian or Ubuntu, install a C compiler and make, ncurses, readline and libarchive development headers, `libarchive-tools`, and `cmark`. Install the Python QA dependencies from `scripts/requirements.txt`.

```sh
make
TERM=xterm make qa-split-panel-gates
TERM=xterm pytest -q
make qa-unsafe-apis qa-fileops-integrity
staging=$(mktemp -d)
make install DESTDIR="$staging"
"$staging/usr/local/bin/ytnova" --version
```

See [PR gates](docs/PR_GATE.md) and [release validation](docs/V1_RELEASE_LINE.md). Linux PTY coverage does not replace native BSD and illumos verification.

## Workspace companion

Run `python3 -m pytest tests/test_workspace.py` for terminal navigation, scan resume and receipt review. Verify that both trees stay unchanged during planning and reconciliation.
