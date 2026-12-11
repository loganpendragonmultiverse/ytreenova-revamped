"""Explicit archive destination classification never mutates filesystem or cwd."""
import os
from pathlib import Path
import shlex
import subprocess

import pytest

from test_unlogged_archive_move import _unlogged_fixture


@pytest.fixture
def destination_driver(tmp_path_factory):
    root = Path(__file__).resolve().parents[1]
    binary = tmp_path_factory.mktemp("destination-driver") / "driver"
    subprocess.run([
        *shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
        "-DHAVE_LIBARCHIVE", "-Iinclude", "-ffunction-sections", "-fdata-sections",
        "tests/transfer_destination_driver.c", "src/fs/transfer_destination.c",
        "src/fs/archive_read.c", "src/fs/tree_utils.c", "src/util/path_utils.c",
        "src/util/memory_utils.c", "-Wl,--gc-sections", "-larchive", "-o", str(binary),
    ], cwd=root, check=True, capture_output=True, text=True)
    return binary


def _resolve(driver, path, owner=None):
    args = [str(driver), str(path)]
    if owner:
        args.extend(map(str, owner))
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    header, *paths = result.stdout.splitlines()
    status, capabilities, same_cwd = map(int, header.split())
    assert same_cwd == 1
    return status, capabilities, paths


@pytest.mark.parametrize("suffix", ["", "/nested/deeper", "/nested/deeper/"])
def test_resolver_owns_canonical_container_and_validated_member_directory(
    destination_driver, tmp_path, suffix
):
    _, archive = _unlogged_fixture(tmp_path)
    before = archive.read_bytes()
    alias = tmp_path / "alias-without-extension"
    alias.symlink_to(archive.name)
    status, capabilities, paths = _resolve(destination_driver, str(alias) + suffix)
    assert status == 1
    assert capabilities != 0
    assert paths == [str(archive.resolve()), str(alias), suffix.strip("/")]
    assert archive.read_bytes() == before
    assert alias.is_symlink()


@pytest.mark.parametrize("suffix", ["/./nested", "/../escape", "/nested//other", "/nested/../other"])
def test_resolver_rejects_unsafe_member_suffix_before_mutation(destination_driver, tmp_path, suffix):
    _, archive = _unlogged_fixture(tmp_path)
    before = archive.read_bytes()
    status, _, _ = _resolve(destination_driver, str(archive) + suffix)
    assert status == -1
    assert archive.read_bytes() == before
    assert sorted(path.name for path in tmp_path.iterdir()) == [archive.name, "source"]


def test_missing_normal_directory_remains_filesystem_and_uncreated(destination_driver, tmp_path):
    missing = tmp_path / "ordinary" / "nested"
    status, capabilities, _ = _resolve(destination_driver, missing)
    assert status == 0 and capabilities == 0
    assert not missing.parent.exists()


@pytest.mark.parametrize("kind", ["regular", "fifo", "corrupt"])
def test_nonarchive_or_special_ancestor_is_error_not_directory_creation(
    destination_driver, tmp_path, kind
):
    candidate = tmp_path / "invalid"
    if kind == "fifo":
        os.mkfifo(candidate)
    else:
        candidate.write_bytes(b"not an archive" if kind == "regular" else b"PK\x03\x04broken")
    result = subprocess.run([str(destination_driver), str(candidate) + "/nested"],
                            capture_output=True, check=True, text=True, timeout=3)
    assert int(result.stdout.split()[0]) == -1
    assert sorted(path.name for path in tmp_path.iterdir()) == [candidate.name]


def test_logged_owner_must_match_logical_root_and_container_identity(destination_driver, tmp_path):
    _, archive = _unlogged_fixture(tmp_path)
    other = tmp_path / "other.tar"
    other.write_bytes(archive.read_bytes())
    request = str(archive) + "/nested/deeper"
    status, _, paths = _resolve(destination_driver, request, (archive, archive))
    assert status == 1 and paths[-1] == "nested/deeper"
    assert _resolve(destination_driver, request, (archive, other))[0] == -1
    assert _resolve(destination_driver, request, (other, other))[0] == -1


@pytest.mark.parametrize("kind", ["empty-tar", "empty-zip", "read-only-ar", "cpio"])
def test_capability_header_validation_preserves_supported_readable_formats(
    destination_driver, tmp_path, kind
):
    import tarfile
    import zipfile
    from test_gnu_ar_members import _cpio_record, _gnu_ar
    archive = tmp_path / "container.data"
    if kind == "empty-tar":
        with tarfile.open(archive, "w"):
            pass
    elif kind == "empty-zip":
        with zipfile.ZipFile(archive, "w"):
            pass
    elif kind == "read-only-ar":
        _gnu_ar(archive, b"AR_CONTROL")
    else:
        archive.write_bytes(_cpio_record(b"member.txt\x00", b"CPIO_CONTROL", 0o100644)
                            + _cpio_record(b"TRAILER!!!\x00", b"", 0))
    before = archive.read_bytes()
    status, capabilities, _ = _resolve(destination_driver, archive)
    assert status == 1
    assert capabilities & 3 == 3  # BROWSE and COPY_OUT, independent of writer support.
    if kind == "read-only-ar":
        assert capabilities & 4 == 0  # ADD remains unavailable.
    assert archive.read_bytes() == before


@pytest.mark.parametrize("suffix", ["", "/nested"])
def test_broken_symlink_ancestor_is_error_not_a_missing_directory(destination_driver, tmp_path, suffix):
    alias = tmp_path / "broken"
    alias.symlink_to("absent-target")
    assert _resolve(destination_driver, str(alias) + suffix)[0] == -1
    assert alias.is_symlink()
    assert not (tmp_path / "absent-target").exists()


@pytest.mark.parametrize("path", ["relative/member", "/" + "x" * 4096])
def test_resolver_rejects_relative_and_over_capacity_paths(destination_driver, path):
    assert _resolve(destination_driver, path)[0] == -1


def test_directory_with_archive_suffix_remains_a_filesystem_destination(destination_driver, tmp_path):
    directory = tmp_path / "directory.tar"
    directory.mkdir()
    missing = directory / "new-child"
    assert _resolve(destination_driver, missing)[0] == 0
    assert not missing.exists()
