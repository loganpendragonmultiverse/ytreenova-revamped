"""Directory batch preview, overlap policy and archive Move publication."""
import tarfile
import subprocess
import sys

import pytest

from test_archive_tagged_move import _read_archive, _write_archive
from test_archive_ui import _enter_archive_from_selected_file
from test_generated_archive_conflict import _generated_prompt
from test_unlogged_archive_move import _begin_unlogged
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def press(ui, key, text):
    ui.send_keystroke(key, wait=0.05)
    assert ui.wait_for_text(text, timeout=2), "\n".join(ui.get_screen_dump())


def add(ui, root):
    press(ui, "a", "Add directory")
    press(ui, Keys.CTRL_U + root + Keys.ENTER, "N browse")


@pytest.fixture
def directories(tmp_path, ytnova_binary):
    root = tmp_path / "source"
    for folder in ["alpha/item", "beta/item", "gamma/item"]:
        directory = root / folder
        directory.mkdir(parents=True)
        (directory / "shared").write_text(folder)
    (root / ".ytnova").write_text("[GLOBAL]\nTREEDEPTH=5\n")
    (root / "alpha" / ".hidden").write_text("hidden")
    (root / "alpha" / "link").symlink_to("item")
    (root / "alpha" / "empty").mkdir()
    destination = tmp_path / "target"
    destination.mkdir()
    ui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root), dimensions=(36, 180))
    try:
        assert ui.wait_for_text("alpha")
        yield ui, root, destination
    finally:
        ui.quit()


@pytest.mark.parametrize("archive", [False, True])
def test_directory_batch_relative_roots(directories, archive):
    ui, root, dst = directories
    press(ui, "b", "N browse")
    for name in ("alpha/item", "alpha", "beta/item", "gamma/item", "beta/item"):
        add(ui, name)
    expected = {f"{name}/item/shared": f"{name}/item" for name in ("alpha", "beta", "gamma")}
    expected["alpha/.hidden"] = "hidden"
    if archive:
        path = dst / "all.tar"
        press(ui, "z", "Create archive:")
        ui.send_keystroke(Keys.CTRL_U + str(path) + Keys.ENTER)
        assert ui.wait_for_condition(lambda _: path.is_file() and tarfile.is_tarfile(path))
        with tarfile.open(path) as stored:
            assert len(stored.getnames()) == len(set(stored.getnames()))
            assert stored.getmember("alpha/link").issym()
            assert stored.getmember("alpha/empty").isdir()
            assert {m.name: stored.extractfile(m).read().decode()
                    for m in stored if m.isfile()} == expected
    else:
        press(ui, "c", "To Directory:")
        ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
        assert ui.wait_for_condition(lambda _: all((dst / n).is_file() for n in expected))
        assert (dst / "alpha/link").is_symlink()
        assert (dst / "alpha/empty").is_dir()
        assert {n: (dst / n).read_text() for n in expected} == expected


def test_directory_batch_cancel_and_conflict(directories):
    ui, root, dst = directories
    press(ui, "b", "N browse")
    add(ui, "alpha")
    press(ui, Keys.ESC, "Makedir")
    assert not list(dst.iterdir())
    (dst / "alpha").mkdir()
    press(ui, "b", "N browse")
    add(ui, "alpha")
    add(ui, "beta")
    press(ui, "c", "To Directory:")
    ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
    assert ui.wait_for_condition(lambda _: (dst / "beta/item/shared").exists())
    assert ui.wait_for_text("1 complete, 1 failed")
    assert not list((dst / "alpha").iterdir())
    assert (root / "alpha/item/shared").read_text() == "alpha/item"


def test_directory_pathcopy_uses_logged_ancestor(directories):
    ui, root, dst = directories
    press(ui, Keys.END, "/gamma/item")
    press(ui, Keys.DIR_PATHCOPY, "PATHCOPY:")
    press(ui, Keys.CTRL_U + "renamed" + Keys.ENTER, "To Directory:")
    ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
    if ui.wait_for_text("Create", timeout=0.5):
        ui.send_keystroke("y")
    target = dst / "gamma/renamed/shared"
    assert ui.wait_for_condition(lambda _: target.is_file())
    assert target.read_text() == "gamma/item"


@pytest.mark.parametrize("logged", [False, True])
def test_archive_move_to_disk_generated_name(ytnova_binary, tmp_path, logged):
    source = tmp_path / "source"
    source.mkdir()
    destination = (source if logged else tmp_path) / "target"
    destination.mkdir()
    archive = source / "source.tar"
    _write_archive(archive, {"entry.txt": b"payload", "other": b"unchanged"})
    original = destination / "entry.txt"
    original.write_bytes(b"keep")
    ui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        _enter_archive_from_selected_file(ui)
        _begin_unlogged(ui, "move", destination)
        assert ui.wait_for_text("Overwrite")
        _generated_prompt(ui)
        assert ui.wait_for_text("entry.1.txt")
        late = destination / "entry.1.txt"
        late.write_bytes(b"late")
        press(ui, Keys.ENTER, "That filename already exists")
        assert _read_archive(archive)["entry.txt"] == b"payload"
        press(ui, Keys.ENTER, "Overwrite")
        _generated_prompt(ui)
        assert ui.wait_for_text("entry.2.txt")
        ui.send_keystroke(Keys.ENTER)
        assert ui.wait_for_condition(lambda _: _read_archive(archive) == {"other": b"unchanged"})
        assert (destination / "entry.2.txt").read_bytes() == b"payload"
        assert original.read_bytes() == b"keep" and late.read_bytes() == b"late"
    finally:
        ui.quit()


@pytest.mark.parametrize("method", ["copy", "batch", "archive", "explicit"])
def test_unlogged_descendant_scope(tmp_path, ytnova_binary, method):
    root = tmp_path / "tree"
    source = root / "group"
    branch = source / "excluded"
    branch.mkdir(parents=True)
    (source / "keep").write_text("yes")
    (branch / "secret").write_text("unlogged")
    (root / ".ytnova").write_text("[GLOBAL]\nTREEDEPTH=5\n")
    dst = tmp_path / "out"
    dst.mkdir()
    ui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        assert ui.wait_for_text("group")
        press(ui, Keys.END, "secret")
        press(ui, "-", "Unlogged")
        press(ui, Keys.UP, "keep")
        if method != "copy":
            press(ui, "b", "N browse")
        if method == "explicit":
            add(ui, "group/excluded")
        if method == "archive":
            path = dst / "out.tar"
            press(ui, "z", "Create archive:")
            ui.send_keystroke(Keys.CTRL_U + str(path) + Keys.ENTER)
            assert ui.wait_for_condition(lambda _: path.exists() and tarfile.is_tarfile(path))
            with tarfile.open(path) as stored:
                assert "group/keep" in stored.getnames()
                assert "group/excluded/secret" not in stored.getnames()
        else:
            if method == "copy":
                press(ui, "c", "COPY:")
                press(ui, Keys.ENTER, "To Directory:")
            else:
                press(ui, "c", "To Directory:")
            ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
            assert ui.wait_for_condition(lambda _: (dst / "group/keep").is_file())
            assert (dst / "group/excluded/secret").exists() == (method == "explicit")
    finally:
        ui.quit()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux renameat2 interposition")
def test_exclusive_rename_unavailable_preserves_source(tmp_path, ytnova_binary):
    from test_batch_rename import make_sources, start_batch

    root = tmp_path / "tree"
    root.mkdir()
    make_sources(root)
    source = tmp_path / "deny.c"
    source.write_text(r"""
#include <errno.h>
int renameat2(int src, const char *from, int dst, const char *to, unsigned flags) {
  errno = ENOSYS;
  return -1;
}
""")
    preload = tmp_path / "unsupported.so"
    subprocess.run(["cc", "-shared", "-fPIC", str(source), "-o", str(preload)], check=True)
    ui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root),
                      env_extra={"LD_PRELOAD": str(preload)})
    try:
        start_batch(ui, "@number:item-#.*")
        press(ui, "a", "3 failed")
        assert not list(root.glob("item-*"))
        for name in ("alpha", "beta", "gamma"):
            assert (root / (name + ".log")).read_text() == name
    finally:
        ui.quit()


def test_directory_batch_review_and_remove(directories):
    ui, root, dst = directories
    press(ui, "b", "N browse")
    for name in ("alpha", "beta/item", "gamma/item", "beta/item"):
        add(ui, name)
    assert ui.wait_for_condition(
        lambda screen: all(name in "\n".join(screen) for name in ("beta/item", "gamma/item", "2/3"))
    )
    press(ui, "r", "2/2")
    press(ui, "p", "1/2")
    press(ui, "c", "To Directory:")
    ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
    assert ui.wait_for_condition(lambda _: (dst / "gamma/item/shared").exists())
    assert not (dst / "beta").exists()


def test_batch_partial_copy_protects_existing_ancestors(directories):
    ui, root, dst = directories
    (dst / "alpha").symlink_to(root / "gamma", target_is_directory=True)
    press(ui, "b", "N browse")
    add(ui, "alpha/empty")
    add(ui, "beta/item")
    press(ui, "c", "To Directory:")
    ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
    assert ui.wait_for_condition(lambda _: (dst / "beta/item/shared").exists())
    assert not (root / "gamma/empty").exists()


def test_batch_changed_root_aborts_archive(directories):
    ui, root, dst = directories
    press(ui, "b", "N browse")
    add(ui, "alpha")
    add(ui, "beta")
    (root / "beta").rename(root / "previous")
    (root / "beta").mkdir()
    press(ui, "z", "No archive")
    ui.send_keystroke(Keys.ENTER)
    assert not list(dst.iterdir())
    assert (root / "previous/item/shared").read_text() == "beta/item"



def test_batch_readonly_overlap(directories):
    ui, root, dst = directories
    press(ui, "b", "N browse")
    add(ui, "alpha")
    add(ui, "alpha/item")
    (root / "alpha").chmod(0o555)
    try:
        press(ui, "c", "To Directory:")
        ui.send_keystroke(Keys.CTRL_U + str(dst) + Keys.ENTER)
        assert ui.wait_for_condition(lambda _: (dst / "alpha/item/shared").is_file())
        assert ui.wait_for_text("2 complete, 0 failed")
        assert (dst / "alpha").stat().st_mode & 0o777 == 0o555
    finally:
        (root / "alpha").chmod(0o755)
        if (dst / "alpha").exists():
            (dst / "alpha").chmod(0o755)


def test_batch_archive_rechecks_after_prompt(directories):
    ui, root, dst = directories
    press(ui, "b", "N browse")
    add(ui, "alpha")
    press(ui, "z", "Create archive:")
    (root / "alpha").rename(root / "original")
    (root / "alpha").symlink_to(root / "original", target_is_directory=True)
    path = dst / "unexpected.tar"
    ui.send_keystroke(Keys.CTRL_U + str(path) + Keys.ENTER)
    assert ui.wait_for_text("changed")
    assert not path.exists()
