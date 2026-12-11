import os
import tarfile
import zipfile

from helpers_ui import footer_text_from_lines
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def test_archive_suggestion_skips_occupied_names(tmp_path, ytnova_binary):
    source = tmp_path / "leaf"
    source.mkdir()
    (source / "source.txt").write_text("payload", encoding="utf-8")
    occupied = source / "leaf.tar"
    occupied.write_bytes(b"existing file")
    blocked = source / "leaf.1.tar"
    blocked.symlink_to(source / "missing")
    suggested = source / "leaf.2.tar"

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.DOWN)
        assert tui.send_and_wait_for_condition(
            "Z", lambda lines: any(suggested.name in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda _lines: suggested.is_file() and tarfile.is_tarfile(suggested)
        )
        assert occupied.read_bytes() == b"existing file"
        assert blocked.is_symlink()
        with tarfile.open(suggested) as archive:
            assert any(name.endswith("source.txt") for name in archive.getnames())
    finally:
        tui.quit()


def test_enter_logs_archive_by_content(tmp_path, ytnova_binary):
    archive_path = tmp_path / "bundle.data"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("inside.txt", "payload")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "file view" in footer_text_from_lines(lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any("inside.txt" in line for line in lines)
        )
        assert archive_path.is_file()
    finally:
        tui.quit()


def test_archive_suggestion_keeps_suffix_at_name_limit(tmp_path, ytnova_binary):
    limit = os.pathconf(tmp_path, "PC_NAME_MAX")
    source = tmp_path / ("n" * limit)
    source.mkdir()
    (source / "short.txt").write_bytes(b"payload")
    suggested = source / ("n" * (limit - len(".tar")) + ".tar")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.DOWN)
        assert tui.send_and_wait_for_condition(
            "Z", lambda lines: any("Create archive:" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda _lines: suggested.is_file() and tarfile.is_tarfile(suggested)
        )
    finally:
        tui.quit()


def test_enter_on_empty_file_keeps_disk_view(tmp_path, ytnova_binary):
    plain_file = tmp_path / "empty.txt"
    plain_file.touch()

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "file view" in footer_text_from_lines(lines)
        )
        assert tui.send_and_wait_for_screen_change(Keys.ENTER)
        paths = [line for line in tui.get_screen_dump() if line.startswith("Path:")]
        assert paths and all(plain_file.name not in line for line in paths)
    finally:
        tui.quit()
