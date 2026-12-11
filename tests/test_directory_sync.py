import os
import shutil

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="requires rsync")


@pytest.fixture
def sync_directories(tmp_path, ytnova_binary):
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    profile = tmp_path / "profile"
    profile.write_text("[GLOBAL]\nAUTO_REFRESH=0\n", encoding="utf-8")
    (source / "report.txt").write_text("new", encoding="utf-8")
    (destination / "report.txt").write_text("old", encoding="utf-8")
    (destination / "retain.txt").write_text("destination only", encoding="utf-8")

    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(source), args=["-p", str(profile)],
        env_extra={"HOME": str(tmp_path), "PATH": os.environ["PATH"]},
    )
    try:
        assert tui.wait_for_text("report.txt")
        yield tui, source, destination
    finally:
        tui.quit()


def open_sync_preview(tui, destination):
    assert tui.send_and_wait_for_condition(
        "Y", lambda lines: any("Sync destination directory" in line for line in lines)
    )
    assert tui.send_and_wait_for_condition(
        Keys.CTRL_U + str(destination) + Keys.ENTER,
        lambda lines: any("Sync preview" in line for line in lines),
    ), "\n".join(tui.get_screen_dump())
    assert tui.wait_for_text("report.txt")


def test_directory_sync_previews_and_keeps_destination_only_files(sync_directories):
    tui, source, destination = sync_directories
    nested = source / "subdir"
    nested.mkdir()
    (nested / "new.txt").write_text("added", encoding="utf-8")
    retained = (destination / "retain.txt").read_bytes()

    open_sync_preview(tui, destination)
    assert (destination / "report.txt").read_text() == "old"
    assert not (destination / "subdir").exists()
    assert tui.send_and_wait_for_condition(
        Keys.ENTER, lambda _lines: (destination / "subdir" / "new.txt").is_file()
    )
    assert (destination / "subdir" / "new.txt").read_text() == "added"
    assert (destination / "report.txt").read_text() == "new"
    assert (destination / "retain.txt").read_bytes() == retained


def test_directory_sync_cancels_and_refuses_changed_preview(sync_directories):
    tui, source, destination = sync_directories
    open_sync_preview(tui, destination)
    assert tui.send_and_wait_for_condition(
        Keys.ESC, lambda lines: not any("Sync preview" in line for line in lines)
    )
    assert (destination / "report.txt").read_text() == "old"

    open_sync_preview(tui, destination)
    (source / "after-preview.txt").write_text("unreviewed", encoding="utf-8")
    assert tui.send_and_wait_for_condition(
        Keys.ENTER, lambda lines: any("Sync plan changed" in line for line in lines)
    )
    assert (destination / "report.txt").read_text() == "old"
    assert not (destination / "after-preview.txt").exists()


def test_directory_sync_refuses_same_size_source_edit_after_preview(sync_directories):
    tui, source, destination = sync_directories
    incoming = source / "report.txt"
    outgoing = destination / "report.txt"
    original = outgoing.read_bytes()
    stamp = outgoing.stat()
    os.utime(incoming, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))

    open_sync_preview(tui, destination)
    current = incoming.read_bytes()
    incoming.write_bytes(bytes([current[0] ^ 1]) + current[1:])
    os.utime(incoming, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))

    assert tui.send_and_wait_for_condition(
        Keys.ENTER, lambda lines: any("Sync plan changed" in line for line in lines)
    ), "\n".join(tui.get_screen_dump())
    assert outgoing.read_bytes() == original


def test_directory_sync_refuses_nested_destinations(sync_directories):
    tui, source, _destination = sync_directories
    nested = source / "nested"
    nested.mkdir()
    assert tui.send_and_wait_for_condition(
        "Y", lambda lines: any("Sync destination directory" in line for line in lines)
    )
    assert tui.send_and_wait_for_condition(
        Keys.CTRL_U + str(nested) + Keys.ENTER,
        lambda lines: any("non-overlapping directories" in line for line in lines),
    )
    assert not list(nested.iterdir())



def test_sync_recalls_pinned_destination_after_restart(sync_directories):
    tui, source, destination = sync_directories
    retained = (destination / "report.txt").read_bytes()
    open_sync_preview(tui, destination)
    assert tui.send_and_wait_for_condition(
        Keys.ESC, lambda lines: not any("Sync preview" in line for line in lines)
    )
    assert tui.send_and_wait_for_condition(
        "Y", lambda lines: any("Sync destination directory" in line for line in lines)
    )
    assert tui.send_and_wait_for_condition(
        Keys.UP, lambda lines: any(str(destination) in line for line in lines)
    )
    tui.send_keystroke("p")
    tui.send_keystroke(Keys.ESC)
    tui.send_keystroke(Keys.ESC)
    env = {"HOME": str(source.parent), "PATH": os.environ["PATH"]}
    executable = tui.child.command
    tui.send_keystroke(Keys.QUIT)
    assert tui.wait_for_exit()
    history = source.parent / ".local" / "state" / "ytnova" / "ytnova.hst"
    entries = [line.split(":", 2) for line in history.read_text().splitlines()]
    assert any(pin == "1" and path == str(destination) for _, pin, path in entries)
    tui.quit()
    reopened = YtreeNovaTUI(
        executable=executable, cwd=str(source), args=["-p", str(source.parent / "profile")],
        env_extra=env,
    )
    try:
        assert reopened.wait_for_text("report.txt")
        assert reopened.send_and_wait_for_condition(
            "Y", lambda lines: any("Sync destination directory" in line for line in lines)
        )
        assert reopened.send_and_wait_for_condition(
            Keys.UP, lambda lines: any(str(destination) in line for line in lines)
        )
        reopened.send_keystroke(Keys.ENTER)
        assert reopened.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any("Sync preview" in line for line in lines)
        )
        assert (destination / "report.txt").read_bytes() == retained
    finally:
        reopened.quit()
