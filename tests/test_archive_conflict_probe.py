"""Inspect archive conflicts without changing or extracting payloads."""
import io
import os
import shlex
import subprocess
import tarfile

import pytest


@pytest.fixture
def archive_probe(tmp_path):
    driver = tmp_path / "probe.c"
    driver.write_text('''#include "ytnova_fs.h"
#include <stdio.h>
#include <string.h>
static int cancel(int status, const char *message, long long bytes,
                  unsigned int items, void *data) {
  (void)status; (void)message; (void)bytes; (void)items; (void)data;
  return ARCHIVE_CB_ABORT;
}
int main(int argc, char **argv) {
  struct stat info;
  ArchiveEntryStatus status;
  if (argc < 3) return 2;
  status = Archive_ProbeEntry(argv[1], argv[2], &info,
                             argc > 3 ? cancel : NULL, NULL);
  printf("%d %d %lld\\n", status, S_ISDIR(info.st_mode),
         (long long)info.st_size);
  return 0;
}
''')
    binary = tmp_path / "probe"
    subprocess.run([
        *shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
        "-DHAVE_LIBARCHIVE", "-Wall", "-Wextra", "-Werror", "-Iinclude",
        "-ffunction-sections", str(driver), "src/fs/archive_probe.c",
        "src/fs/archive_read.c", "-Wl,--gc-sections", "-larchive", "-o", str(binary),
    ], check=True, capture_output=True, text=True)
    return binary


def _probe(driver, path, member, *, cancel=False):
    result = subprocess.run(
        [str(driver), str(path), member] + (["cancel"] if cancel else []),
        check=True, capture_output=True, text=True, timeout=5,
    )
    return tuple(map(int, result.stdout.split()))


@pytest.mark.parametrize("stored,requested,directory", [
    ("entry.txt", "entry.txt", False),
    ("./entry.txt", "entry.txt", False),
    ("nested/entry.txt", "nested/entry.txt", False),
    ("folder/", "folder", True),
    ("folder/child.txt", "folder", True),
])
def test_probe_reports_exact_and_directory_conflicts(
    archive_probe, tmp_path, stored, requested, directory
):
    path = tmp_path / "source.tar"
    with tarfile.open(path, "w") as archive:
        info = tarfile.TarInfo(stored)
        if stored.endswith("/"):
            info.type = tarfile.DIRTYPE
            archive.addfile(info)
        else:
            info.size = 7
            archive.addfile(info, io.BytesIO(b"payload"))
    before = path.read_bytes()
    result = _probe(archive_probe, path, requested)
    assert result[0] == 1
    assert bool(result[1]) == directory
    if not directory:
        assert result[2] == 7
    assert path.read_bytes() == before


def test_probe_distinguishes_absence_error_and_cancel(archive_probe, tmp_path):
    path = tmp_path / "source.tar"
    with tarfile.open(path, "w") as archive:
        info = tarfile.TarInfo("entry.txt")
        info.size = 1
        archive.addfile(info, io.BytesIO(b"x"))
    assert _probe(archive_probe, path, "missing") == (0, 0, 0)
    assert _probe(archive_probe, path, "../entry.txt") == (-1, 0, 0)
    assert _probe(archive_probe, path, "entry.txt", cancel=True) == (-2, 0, 0)
    path.write_bytes(b"unreadable archive")
    assert _probe(archive_probe, path, "entry.txt") == (-1, 0, 0)
    fifo = tmp_path / "fifo"
    os.mkfifo(fifo)
    assert _probe(archive_probe, fifo, "entry.txt") == (-1, 0, 0)


def test_probe_rejects_ambiguous_replacement_and_keeps_prefixes_distinct(
    archive_probe, tmp_path
):
    path = tmp_path / "source.tar"
    with tarfile.open(path, "w") as archive:
        for name in ("entry.txt", "./entry.txt", "folder_other/child"):
            info = tarfile.TarInfo(name)
            info.size = 1
            archive.addfile(info, io.BytesIO(b"x"))
    before = path.read_bytes()
    assert _probe(archive_probe, path, "entry.txt") == (-1, 0, 0)
    assert _probe(archive_probe, path, "folder") == (0, 0, 0)
    assert _probe(archive_probe, path, "ENTRY.TXT") == (0, 0, 0)
    assert path.read_bytes() == before
