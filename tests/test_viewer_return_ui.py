import tarfile
import shutil

from helpers_ui import footer_text as _footer_text
from helpers_ui import screen_text as _screen_text
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _create_archive(root, archive_name="sample.tar", contents="inside"):
    archive_source = root / "_archive_src"
    archive_source.mkdir()
    (archive_source / "inside.txt").write_text(contents, encoding="utf-8")

    archive_path = root / archive_name
    with tarfile.open(archive_path, "w") as tf:
        tf.add(archive_source, arcname="inside_dir")
    shutil.rmtree(archive_source)
    return archive_path


def test_external_viewer_return_restores_full_ui_frame(tmp_path, ytnova_binary):
    root = tmp_path / "external_viewer_return"
    root.mkdir()
    (root / "alpha.txt").write_text("alpha", encoding="utf-8")

    pager_script = root / "pager_clobber.sh"
    pager_script.write_text(
        "#!/bin/sh\n"
        "printf '\\033[2J\\033[HEXTERNAL VIEWER\\n'\n"
        "cat \"$1\" >/dev/null\n",
        encoding="utf-8",
    )
    pager_script.chmod(0o755)
    (root / ".ytnova").write_text(
        f"[GLOBAL]\nPAGER={pager_script}\n", encoding="utf-8"
    )

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))

    try:
        tui.send_keystroke(Keys.ENTER, wait=0.5)
        tui.send_keystroke("v", wait=0.8)
        lines = tui.wait_for_condition(
            lambda current: current
            if any("alpha.txt" in line for line in current)
            else False,
            timeout=5.0,
            description="full UI frame after external viewer",
        )
        screen = "\n".join(lines)
        assert "alpha.txt" in screen, screen
    finally:
        tui.quit()


def test_internal_viewer_return_restores_full_ui_frame(tmp_path, ytnova_binary):
    root = tmp_path / "internal_viewer_return"
    root.mkdir()
    (root / "alpha.txt").write_text("alpha", encoding="utf-8")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    assert tui.wait_for_text("alpha.txt", timeout=2.0), _screen_text(tui)

    try:
        tui.send_keystroke(Keys.ENTER, wait=0.5)
        tui.send_keystroke("h", wait=0.7)
        tui.send_keystroke("q", wait=0.8)

        screen = _screen_text(tui)
        assert "alpha.txt" in screen, screen
    finally:
        tui.quit()


def test_force_internal_viewer_for_single_and_tagged_files(tmp_path, ytnova_binary):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "alpha.txt").write_text("viewer sample content\n", encoding="utf-8")
    marker = tmp_path / "pager-started"
    pager = tmp_path / "pager.sh"
    pager.write_text(f"#!/bin/sh\ntouch '{marker}'\n", encoding="utf-8")
    pager.chmod(0o755)
    (root / ".ytnova").write_text(
        f"[GLOBAL]\nPAGER={pager}\nTAGGEDVIEWER=external\nFORCE_INTERNAL_VIEWER=1\n",
        encoding="utf-8",
    )
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        assert tui.wait_for_text("alpha.txt"), _screen_text(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("file view"), _screen_text(tui)
        tui.send_keystroke("v")
        assert tui.wait_for_text("viewer sample content"), _screen_text(tui)
        tui.send_keystroke(Keys.F1)
        assert tui.wait_for_text("Built-in Text Viewer"), _screen_text(tui)
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke("q")
        assert tui.wait_for_text("file view"), _screen_text(tui)
        tui.send_keystroke("T")
        tui.send_keystroke(Keys.CTRL_V)
        assert tui.wait_for_text("View tagged files"), _screen_text(tui)
        assert tui.wait_for_text("viewer sample content"), _screen_text(tui)
        assert not marker.exists()
        tui.send_keystroke("q")
    finally:
        tui.quit()


def test_internal_tagged_viewer_separates_file_and_hit_navigation(
    tmp_path, ytnova_binary
):
    root = tmp_path / "internal_tagged_navigation"
    root.mkdir()
    (root / "first.txt").write_text(
        "needle one\n" + ("padding\n" * 40) + "needle two\n", encoding="utf-8"
    )
    (root / "second.txt").write_text("needle three\n", encoding="utf-8")
    (root / ".ytnova").write_text("[GLOBAL]\nTAGGEDVIEWER=internal\n", encoding="utf-8")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        tui.wait_for_text("Path:")
        tui.send_keystroke(Keys.ENTER)
        tui.wait_for_text("file view")
        tui.send_keystroke("T")
        tui.send_keystroke(Keys.DOWN)
        tui.send_keystroke("T")
        tui.send_keystroke(Keys.CTRL_S)
        tui.wait_for_text("SEARCH TAGGED:")
        tui.send_keystroke("needle")
        tui.send_keystroke(Keys.ENTER)
        tui.wait_for_text("file view")
        tui.send_keystroke(Keys.CTRL_V)
        tui.wait_for_text("View tagged files")
        assert tui.wait_for_text("next hit"), _screen_text(tui)

        tui.send_keystroke("/")
        tui.send_keystroke("/")
        tui.wait_for_text("needle two")
        tui.send_keystroke("?")
        tui.wait_for_text("needle one")
    finally:
        tui.quit()


def test_tagged_viewer_hides_search_keys_without_hits(tmp_path, ytnova_binary):
    (tmp_path / "alpha.txt").write_text("visible content", encoding="utf-8")
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nTAGGEDVIEWER=internal\n", encoding="utf-8")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("file view")
        tui.send_keystroke("T")
        tui.send_keystroke(Keys.CTRL_V)
        assert tui.wait_for_text("View tagged files")
        footer = _footer_text(tui)
        assert "next hit" not in footer and "prev hit" not in footer
        assert "(wrap)" not in footer
        tui.send_keystroke("q")
    finally:
        tui.quit()


def test_internal_viewer_return_in_archive_mode_restores_full_ui_frame(
    tmp_path, ytnova_binary
):
    root = tmp_path / "internal_viewer_archive_return"
    root.mkdir()
    _create_archive(root, "archive.tar")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    assert tui.wait_for_text("archive.tar", timeout=2.0), _screen_text(tui)

    try:
        tui.send_keystroke(Keys.ENTER, wait=0.4)
        tui.send_keystroke(Keys.LOG, wait=0.3)
        tui.send_keystroke(Keys.ENTER, wait=0.9)
        assert tui.wait_for_content("ARCHIVE", timeout=2.0), _screen_text(tui)

        assert tui.send_and_wait_for_screen_change(Keys.DOWN, timeout=2.0)
        tui.send_keystroke(Keys.ENTER, wait=0.4)
        assert "file" in _footer_text(tui).lower(), _screen_text(tui)

        tui.send_keystroke("h", wait=0.7)
        tui.send_keystroke("q", wait=0.8)

        screen = _screen_text(tui)
        footer = _footer_text(tui).lower()
        assert "ARCHIVE" in screen, f"Archive context not restored after internal viewer.\n{screen}"
        assert "compare" in footer and "hex" in footer, (
            "Archive file footer not restored after internal viewer.\n"
            f"Footer:\n{footer}\n\nScreen:\n{screen}"
        )
    finally:
        tui.quit()


def test_forced_internal_viewer_reads_a_nested_archive_member(tmp_path, ytnova_binary):
    contents = "nested archive member payload"
    _create_archive(tmp_path, "archive.tar", contents=contents)
    (tmp_path / ".ytnova").write_text(
        "[GLOBAL]\nFORCE_INTERNAL_VIEWER=1\n", encoding="utf-8"
    )
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("archive.tar")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("file view")
        assert tui.send_and_wait_for_screen_change(Keys.LOG, timeout=2.0), _screen_text(tui)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_content("ARCHIVE"), _screen_text(tui)
        assert tui.send_and_wait_for_screen_change(Keys.DOWN, timeout=2.0)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("inside.txt"), _screen_text(tui)
        tui.send_keystroke("v")
        assert tui.wait_for_text("View file"), _screen_text(tui)
        assert tui.wait_for_text(contents), _screen_text(tui)
        tui.send_keystroke("q")
        assert tui.wait_for_content("ARCHIVE"), _screen_text(tui)
    finally:
        tui.quit()
