"""Behavioral tests for trusted, bounded preview and preset providers."""

import io
import os
from pathlib import Path
import tarfile
import subprocess
import sys

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def open_archive(root, binary, tmp_path, profile):
    tui = YtreeNovaTUI(
        executable=binary, cwd=str(root), args=["-p", str(profile)],
        env_extra={"HOME": str(tmp_path), "TMPDIR": str(tmp_path), "PATH": os.environ["PATH"]},
    )
    assert tui.wait_for_text("items.tar")
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("file view")
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("ARCHIVE")
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("file view")
    return tui


def archive_fixture(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    with tarfile.open(root / "items.tar", "w") as archive:
        entry = tarfile.TarInfo("literal; member.txt")
        payload = b"ARCHIVED_PAYLOAD\n"
        entry.size = len(payload)
        archive.addfile(entry, io.BytesIO(payload))
    return root


@pytest.mark.parametrize("fail", [False, True])
def test_archive_preview_uses_private_input_and_removes_caches(ytnova_binary, tmp_path, fail):
    root = archive_fixture(tmp_path)
    helper = tmp_path / "render text"
    helper.write_text(
        "#!/bin/sh\n"
        "test \"$#\" = 1 && test -f \"$1\" || exit 9\n"
        "printf '%s\\n' \"$1\" >> \"$HOME/paths\"\n"
        "printf 'RENDERED_MEMBER\\n'; cat \"$1\"\n"
        + ("exit 7\n" if fail else ""),
        encoding="utf-8",
    )
    helper.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(f"[GLOBAL]\nPREVIEW_HELPER={helper}\n", encoding="utf-8")
    tui = open_archive(root, ytnova_binary, tmp_path, profile)
    calls = tmp_path / "paths"
    try:
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("ARCHIVED_PAYLOAD")
        assert calls.exists()
        materialized = Path(calls.read_text().strip())
        assert materialized.parent == tmp_path
        assert materialized.stat().st_mode & 0o077 == 0
        assert materialized.read_bytes() == b"ARCHIVED_PAYLOAD\n"
        assert any("RENDERED_MEMBER" in line for line in tui.get_screen_dump()) != fail
        tui.send_keystroke(Keys.F5)
        assert tui.wait_for_condition(lambda _: len(calls.read_text().splitlines()) == 2)
        assert not materialized.exists()
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_condition(
            lambda _: not any(Path(p).exists() for p in calls.read_text().splitlines())
        )
    finally:
        tui.quit()
    assert not list(tmp_path.glob("ytnova_render_*"))


def test_background_stop_cleans_child_and_allows_restart(ytnova_binary, tmp_path):
    catalog = tmp_path / ".config" / "ytnova"
    catalog.mkdir(parents=True)
    (catalog / "applications.conf").write_text(
        "Pinned | | /bin/sh -c 'echo $$ > child; exec sleep 40'\n"
        "Next | | /bin/true\n",
        encoding="utf-8",
    )
    (tmp_path / "seed.txt").touch()
    child = tmp_path / "child"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("seed.txt")
        tui.send_keystroke(Keys.F9)
        assert tui.wait_for_text("Pinned")
        assert tui.send_and_wait_for_condition("b", lambda _: child.exists() and child.stat().st_size)
        pid = int(child.read_text())
        tui.send_keystroke(Keys.F9)
        assert tui.wait_for_text("Running")
        tui.send_keystroke("s")
        assert tui.wait_for_text("Cancelled")
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
        tui.send_keystroke(Keys.DOWN)
        tui.send_keystroke("b")
        assert tui.wait_for_text("Background started")
        tui.send_keystroke(Keys.F9)
        assert tui.wait_for_text("Completed")
    finally:
        tui.quit()


@pytest.mark.parametrize("archive", [False, True])
@pytest.mark.parametrize("force", [False, True])
def test_tagged_viewer_theme_and_internal_override(ytnova_binary, tmp_path, archive, force):
    if archive:
        root = archive_fixture(tmp_path)
    else:
        root = tmp_path / "disk"
        root.mkdir()
        (root / "literal; member.txt").write_text("ARCHIVED_PAYLOAD\n", encoding="utf-8")
    helper = tmp_path / "less"
    startup = tmp_path / ".lesskey"
    startup.write_bytes(b"sentinel")
    report = tmp_path / "report"
    helper.write_text(
        "#!/bin/sh\n"
        "{ printf '%s\\n' \"$#\" \"$LESS_TERMCAP_so\" \"$1\"; cat \"$1\"; } > \"$HOME/report\"\n",
        encoding="utf-8",
    )
    helper.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(
        f"[GLOBAL]\nHELPER_THEME=1\nTHEME=bash-black\nPAGER={helper}\n"
        f"TAGGEDVIEWER=external\nFORCE_INTERNAL_VIEWER={int(force)}\n",
        encoding="utf-8",
    )
    if archive:
        tui = open_archive(root, ytnova_binary, tmp_path, profile)
    else:
        tui = YtreeNovaTUI(
            executable=ytnova_binary, cwd=str(root), args=["-p", str(profile)],
            env_extra={"HOME": str(tmp_path), "PATH": os.environ["PATH"]},
        )
        assert tui.wait_for_text("literal; member")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("file view")
    try:
        tui.send_keystroke("T")
        tui.send_keystroke(Keys.CTRL_V)
        if force:
            assert tui.wait_for_text("ARCHIVED_PAYLOAD")
            assert not report.exists()
            tui.send_keystroke("q")
        else:
            assert tui.wait_for_condition(
                lambda _: report.exists() and b"ARCHIVED_PAYLOAD" in report.read_bytes()
            )
            argc, colors, path, _payload = report.read_bytes().splitlines()
            assert argc == b"1"
            assert colors.startswith(b"\x1b[38;5;")
            expected_name = "literal; member.txt"
            assert Path(os.fsdecode(path)).name == expected_name
        assert tui.wait_for_text("file view")
    finally:
        tui.quit()
    assert startup.read_bytes() == b"sentinel"
    assert not list(tmp_path.glob("ytnova_view_*"))


def test_oversize_member_never_reaches_helper(ytnova_binary, tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    large = tmp_path / "large"
    with large.open("wb") as stream:
        stream.truncate(64 * 1024 * 1024 + 1)
    with tarfile.open(root / "items.tar", "w:gz", compresslevel=1) as archive:
        archive.add(large, arcname="big.txt")
    helper = tmp_path / "renderer"
    helper.write_text('#!/bin/sh\ntouch "$HOME/invoked"\n', encoding="utf-8")
    helper.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(f"[GLOBAL]\nPREVIEW_HELPER={helper}\n", encoding="utf-8")
    tui = open_archive(root, ytnova_binary, tmp_path, profile)
    try:
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("64 MiB")
        assert not (tmp_path / "invoked").exists()
        assert not list(tmp_path.glob("ytnova_preview_*"))
    finally:
        tui.quit()


def test_german_provider_menu_and_status(ytnova_binary, tmp_path):
    catalog = tmp_path / ".config" / "ytnova"
    catalog.mkdir(parents=True)
    mo = tmp_path / "locale" / "de" / "LC_MESSAGES" / "ytnova.mo"
    mo.parent.mkdir(parents=True)
    subprocess.run([sys.executable, "scripts/compile_mo.py", "po/de.po", str(mo)], check=True)
    (catalog / "applications.conf").write_text("Probe | | /bin/true\n", encoding="utf-8")
    (tmp_path / "seed.txt").touch()
    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(tmp_path),
        env_extra={"XDG_DATA_HOME": str(tmp_path), "LC_ALL": "de_DE.UTF-8", "LANG": "de_DE.UTF-8", "LANGUAGE": "de"},
    )
    try:
        assert tui.wait_for_text("seed.txt")
        tui.send_keystroke(Keys.F9)
        assert tui.wait_for_text("Anwendungen")
        assert tui.wait_for_condition(lambda lines: any("stoppen" in row.casefold() for row in lines))
        tui.send_keystroke("b")
        assert tui.wait_for_text("gestartet")
        tui.send_keystroke(Keys.F9)
        assert tui.wait_for_text("Abgeschlossen")
    finally:
        tui.quit()


def test_preview_collapse_drops_hidden_helper_output(ytnova_binary, tmp_path):
    root = tmp_path / "disk"
    root.mkdir()
    (root / "seed.txt").write_text("TEXT\n", encoding="utf-8")
    helper = tmp_path / "render"
    helper.write_text('#!/bin/sh\nprintf READY\n', encoding="utf-8")
    helper.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(f"[GLOBAL]\nPREVIEW_HELPER={helper}\n", encoding="utf-8")
    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(root), args=["-p", str(profile)],
        env_extra={"TMPDIR": str(tmp_path)},
    )
    try:
        assert tui.wait_for_text("seed.txt")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text("READY")
        tui.send_keystroke(Keys.F8)
        assert tui.wait_for_condition(lambda _: len(list(tmp_path.glob("ytnova_render_*"))) == 2)
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_condition(lambda _: len(list(tmp_path.glob("ytnova_render_*"))) == 1)
        assert tui.wait_for_text("READY")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_condition(lambda _: not list(tmp_path.glob("ytnova_render_*")))
    finally:
        tui.quit()


def test_preview_stop_preserves_navigation_and_reaps_child(ytnova_binary, tmp_path):
    root = tmp_path / "disk"
    root.mkdir()
    (root / "seed.txt").write_text("SOURCE\n", encoding="utf-8")
    helper = tmp_path / "render"
    helper.write_text(
        '#!/bin/sh\necho $$ > "$HOME/child"\nexec sleep 40\n', encoding="utf-8"
    )
    helper.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(f"[GLOBAL]\nPREVIEW_HELPER={helper}\n", encoding="utf-8")
    child = tmp_path / "child"
    tui = YtreeNovaTUI(
        executable=ytnova_binary, cwd=str(root), args=["-p", str(profile)],
        env_extra={"HOME": str(tmp_path), "TMPDIR": str(tmp_path)},
    )
    try:
        assert tui.wait_for_text("seed.txt")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_condition(lambda _: child.exists() and child.stat().st_size)
        pid = int(child.read_text())
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke("f")
        assert tui.wait_for_text("FILTER:")
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
        assert not list(tmp_path.glob("ytnova_render_*"))
        tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()
