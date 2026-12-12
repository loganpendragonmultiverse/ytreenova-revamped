"""Only an explicitly reviewed file may move to durable recovery."""
import os
import sys

import pytest

from test_directory_sync import open_sync_preview, sync_directories
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux exclusive rename")


def review(ui, destination, key, name):
    open_sync_preview(ui, destination)
    ui.send_keystroke(key)
    assert ui.wait_for_text("Relative file")
    ui.send_keystroke(name + Keys.ENTER)
    assert ui.wait_for_text("Type the file name")
    assert ui.wait_for_text(name)


def approve(ui, name):
    ui.send_keystroke(name + Keys.ENTER)
    assert ui.wait_for_text("dir view")


def test_recovery_survives_interruption(sync_directories):
    ui, source, dest = sync_directories
    victim = dest / "nested" / "valuable.txt"
    victim.parent.mkdir()
    payload = "precious data"
    victim.write_text(payload)
    name = "nested/valuable.txt"
    retained = (dest / "retain.txt").read_bytes()
    review(ui, dest, "D", name)
    late = dest / "late"
    late.write_text("new")
    ui.send_keystroke(name + Keys.ENTER)
    assert ui.wait_for_condition(lambda _: not victim.exists())
    ui.child.kill(9)
    ui.child.close(force=True)
    assert late.read_text() == "new"
    assert (dest / "report.txt").read_text() == "old"
    assert (dest / "retain.txt").read_bytes() == retained
    recovery, = dest.parent.glob(".ytnova-recovery-*")
    assert (recovery / name).read_text() == payload
    fresh = YtreeNovaTUI(executable=ui.child.command, cwd=str(source),
                         args=["-p", str(source.parent / "profile")],
                         env_extra={"HOME": str(source.parent), "PATH": os.environ["PATH"]})
    try:
        assert fresh.wait_for_text("report.txt")
        review(fresh, dest, "R", name)
        victim.write_text("replacement")
        approve(fresh, name)
        assert victim.read_text() == "replacement"
        assert (recovery / name).read_text() == payload
        victim.unlink()
        review(fresh, dest, "R", name)
        approve(fresh, name)
        assert victim.read_text() == payload
    finally:
        fresh.quit()


@pytest.mark.parametrize("change", ["cancel", "wrong", "replacement", "edited", "source", "symlink"])
def test_refuse_stale_removal(sync_directories, change):
    ui, source, dest = sync_directories
    name = "retain.txt"
    victim = dest / name
    review(ui, dest, "D", name)
    if change == "replacement":
        victim.rename(dest / "moved")
        victim.write_text("new owner")
    elif change == "edited":
        stamp = victim.stat()
        victim.write_bytes(b"x" * stamp.st_size)
        os.utime(victim, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    elif change == "source":
        (source / name).touch()
    elif change == "symlink":
        victim.unlink()
        victim.symlink_to(source / "report.txt")
    before = victim.read_bytes()
    if change == "cancel":
        ui.send_keystroke(Keys.ESC)
        assert ui.wait_for_text("dir view")
    else:
        approve(ui, name if change != "wrong" else "report.txt")
    assert victim.read_bytes() == before
    assert (dest / "report.txt").read_text() == "old"

@pytest.mark.parametrize("kind", ["linked", "outside", "parent_link", "occupied", "parent_swap"])
def test_recovery_refuses_ambiguous_paths(sync_directories, kind):
    ui, source, dest = sync_directories
    child = dest / "branch"
    child.mkdir()
    marker = child / "work"
    marker.write_text("data")
    name = "branch/work"
    if kind == "linked":
        os.link(marker, dest / "other")
    elif kind == "outside":
        name = "../destination/branch/work"
    elif kind == "parent_link":
        (dest / "alias").symlink_to(child)
        name = "alias/work"
    elif kind == "occupied":
        review(ui, dest, "D", name)
        vault, = dest.parent.glob(".ytnova-recovery-*")
        (vault / name).write_text("previous")
        approve(ui, name)
        assert (vault / name).read_text() == "previous"
        assert marker.read_text() == "data"
        return
    else:
        review(ui, dest, "D", name)
        child.rename(dest / "original")
        child.mkdir()
        marker.write_text("replacement")
        approve(ui, name)
        assert marker.read_text() == "replacement"
        assert (dest / "original" / "work").read_text() == "data"
        return
    open_sync_preview(ui, dest)
    ui.send_keystroke("D")
    assert ui.wait_for_text("Relative file")
    ui.send_keystroke(name + Keys.ENTER)
    assert ui.wait_for_text("dir view")
    assert marker.read_text() == "data"


def test_recovery_when_regular_sync_is_current(sync_directories):
    ui, source, dest = sync_directories
    retained = (dest / "retain.txt").read_bytes()
    (dest / "report.txt").unlink()
    (source / "report.txt").unlink()
    ui.send_keystroke("Y")
    assert ui.wait_for_text("Sync destination directory")
    ui.send_keystroke(Keys.CTRL_U + str(dest) + Keys.ENTER)
    assert ui.wait_for_text("Sync preview")
    ui.send_keystroke("D")
    assert ui.wait_for_text("Relative file")
    ui.send_keystroke("retain.txt" + Keys.ENTER)
    assert ui.wait_for_text("Type the file name")
    approve(ui, "retain.txt")
    assert not (dest / "retain.txt").exists()
    recovery, = dest.parent.glob(".ytnova-recovery-*")
    assert (recovery / "retain.txt").read_bytes() == retained
