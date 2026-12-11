import shlex

import pytest

from helpers_ui import footer_text_from_lines
from test_archive_ui import _create_tar, _enter_archive_from_selected_file
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def has_text(lines, prompt):
    return any(prompt in line for line in lines)


@pytest.mark.parametrize(("action", "prompt"), [("j", "COMPARE"), ("Z", "Create archive:")])
def test_path_prompt_advertises_completion_and_browse(tmp_path, ytnova_binary, action, prompt):
    (tmp_path / "report.txt").touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(36, 140))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "file view" in footer_text_from_lines(lines).lower()
        )
        assert tui.send_and_wait_for_condition(action, lambda lines: has_text(lines, prompt))
        hints = footer_text_from_lines(tui.get_screen_dump()).lower()
        for key in ("tab", "f2", "f1"):
            assert key in hints
    finally:
        tui.quit()


def test_hardcopy_from_file_prompt_uses_raw_output(tmp_path, ytnova_binary):
    payload = "plain print payload"
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nCONFIRMQUIT=0\n")
    (tmp_path / "report.txt").write_text(payload)
    destination = tmp_path / "printed.txt"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "file view" in footer_text_from_lines(lines).lower()
        )
        assert tui.send_and_wait_for_condition("o", lambda lines: has_text(lines, "Output to:"))
        assert tui.send_and_wait_for_condition("f", lambda lines: has_text(lines, "Output file"))
        assert tui.send_and_wait_for_condition(Keys.F3, lambda lines: has_text(lines, "Frame separator"))
        assert tui.send_and_wait_for_condition(Keys.ENTER, lambda lines: has_text(lines, "[Framed]"))
        tui.send_keystroke("!cat > " + shlex.quote(str(destination)) + Keys.ENTER, wait=0)
        assert tui.wait_for_condition(lambda _lines: destination.exists() and destination.stat().st_size)
        assert destination.read_text().strip() == payload
        tui.send_keystroke(Keys.ENTER, wait=0)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.QUIT)
        assert tui.wait_for_exit()
        tui.child.close()
        assert tui.child.exitstatus == 0
        assert tui.child.signalstatus is None
    finally:
        tui.quit()


@pytest.mark.parametrize("action", ["c", "v"])
@pytest.mark.parametrize("stage", ["name", "destination", "create"])
def test_cancel_directory_transfer_restores_frame(tmp_path, ytnova_binary, action, stage):
    source = tmp_path / "source-branch"
    source.mkdir()
    (source / "retained.txt").touch()
    missing = tmp_path / "new-destination"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: source.name in next(iter(lines), "")
        )
        assert tui.send_and_wait_for_condition(action, lambda lines: has_text(lines, " AS:"))
        if stage != "name":
            assert tui.send_and_wait_for_condition(
                Keys.ENTER, lambda lines: has_text(lines, "To Directory:")
            )
        if stage == "create":
            assert tui.send_and_wait_for_condition(
                Keys.CTRL_U + str(missing) + Keys.ENTER,
                lambda lines: has_text(lines, "Create"),
            )
        assert tui.send_and_wait_for_condition(
            Keys.ESC,
            lambda lines: source.name in next(iter(lines), "")
            and "dir view" in footer_text_from_lines(lines).lower()
            and all(has_text(lines, label) for label in ("VOLUME STATS", "ATTRIBUTES", "retained.txt")),
        ), "\n".join(tui.get_screen_dump())
        assert not missing.exists()
        assert (source / "retained.txt").exists()
    finally:
        tui.quit()

def test_tagged_global_export_uses_each_files_source_volume(tmp_path, ytnova_binary):
    archive = tmp_path / "00_source.tar"
    disk_payload = "loaded from disk"
    archive_payload = "loaded from archive"
    (tmp_path / "01_export_disk.txt").write_text(disk_payload)
    _create_tar(archive, {"02_export_archive.txt": archive_payload})
    destination = tmp_path / "combined.txt"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        assert tui.send_and_wait_for_screen_change("\\")
        assert tui.send_and_wait_for_screen_change(Keys.ESC)
        assert tui.send_and_wait_for_condition("g", lambda lines: has_text(lines, "02_export_archive"))
        assert tui.send_and_wait_for_condition(
            Keys.FILTER + Keys.CTRL_U + "*_export_*.txt" + Keys.ENTER,
            lambda lines: has_text(lines, "*_export_*.txt")
            and "file view" in footer_text_from_lines(lines).lower(),
        )
        tui.send_keystroke(Keys.CTRL_T, wait=0)
        assert tui.send_and_wait_for_condition(Keys.CTRL_O, lambda lines: has_text(lines, "Output to:"))
        assert tui.send_and_wait_for_condition("f", lambda lines: has_text(lines, "Output file"))
        assert tui.send_and_wait_for_condition(
            str(destination) + Keys.ENTER,
            lambda _lines: destination.exists()
            and all(payload in destination.read_text() for payload in (disk_payload, archive_payload)),
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()



def test_archive_picker_inserts_parent_before_entering_filename(tmp_path, ytnova_binary):
    witness = tmp_path / "payload.txt"
    witness.write_text("archive payload")
    archive = tmp_path / "output.tar"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(36, 140))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "file view" in footer_text_from_lines(lines).lower()
        )
        prompt = "Create archive:"
        assert tui.send_and_wait_for_condition("Z", lambda lines: has_text(lines, prompt))
        assert tui.send_and_wait_for_condition(
            Keys.F2, lambda lines: has_text(lines, "Enter select")
        ), "\n".join(tui.get_screen_dump())
        prefix = tmp_path.name + "/"
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any(prompt in line and prefix in line for line in lines)
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            archive.name + Keys.ENTER,
            lambda lines: archive.exists() and "file view" in footer_text_from_lines(lines).lower(),
        )
    finally:
        tui.quit()


@pytest.mark.parametrize("action", ["c", "v"])
def test_completed_directory_transfer_commits_one_usable_frame(tmp_path, ytnova_binary, action):
    source = tmp_path / "source-branch"
    source.mkdir()
    payload = "moved or copied intact"
    (source / "payload.txt").write_text(payload)
    target = tmp_path / "result-branch"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: source.name in next(iter(lines), "")
        )
        assert tui.send_and_wait_for_condition(action, lambda lines: has_text(lines, " AS:"))
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_U + target.name + Keys.ENTER, lambda lines: has_text(lines, "To Directory:")
        )
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_U + "." + Keys.ENTER,
            lambda lines: (target / "payload.txt").exists()
            and "dir view" in footer_text_from_lines(lines).lower()
            and all(has_text(lines, label) for label in (target.name, "VOLUME STATS", "ATTRIBUTES")),
        ), "\n".join(tui.get_screen_dump())
        assert (target / "payload.txt").read_text() == payload
    finally:
        tui.quit()



def test_page_break_skips_unused_separator_for_one_file(tmp_path, ytnova_binary):
    (tmp_path / "report.txt").write_text("one page")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "file view" in footer_text_from_lines(lines).lower()
        )
        assert tui.send_and_wait_for_condition("o", lambda lines: has_text(lines, "Output to:"))
        assert tui.send_and_wait_for_condition("f", lambda lines: has_text(lines, "Output file"))
        assert tui.send_and_wait_for_condition(Keys.F3, lambda lines: has_text(lines, "Frame separator"))
        assert tui.send_and_wait_for_condition(Keys.ENTER, lambda lines: has_text(lines, "[Framed]"))
        assert tui.send_and_wait_for_condition(
            Keys.F3, lambda lines: has_text(lines, "[Page break]")
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()
