"""Active archive Move dispatch regressions, independent of J/facts UI work."""
import time

import pytest

from test_overwrite_conflict_compare import _pending_conflict, SOURCE, DESTINATION


def test_unlogged_archive_move_reaches_exact_pending_pair_comparison(ytnova_binary, tmp_path):
    now = int(time.time())
    with _pending_conflict(ytnova_binary, tmp_path, "disk", "archive",
                           now - 172800, now - 86400, operation="move",
                           log_move_archive=False) as tui:
        assert tui.send_and_wait_for_condition("j", lambda lines: lines
            if "COMPARISON" in "\n".join(lines) else False)
        assert tui.wait_for_text(SOURCE.decode().strip())
        assert tui.wait_for_text(DESTINATION.decode().strip())
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)


@pytest.mark.parametrize("relation", ["newer", "older"])
def test_unlogged_archive_move_reports_original_endpoint_times(ytnova_binary, tmp_path, relation):
    now = int(time.time())
    source_time, target_time = ((now - 172800, now - 86400) if relation == "newer"
                                else (now + 172800, now + 86400))
    with _pending_conflict(ytnova_binary, tmp_path, "disk", "archive",
                           source_time, target_time, operation="move",
                           log_move_archive=False) as tui:
        assert tui.wait_for_text("dst " + relation)
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)


# The archive is intentionally outside the logged source volume in these cases.
# Its extension is unrelated to the format; classification must inspect content.
def _unlogged_fixture(tmp_path, member="nested/deeper/entry.txt"):
    import io
    import tarfile
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "entry.txt"
    source.write_bytes(SOURCE)
    archive = tmp_path / "container.data"
    with tarfile.open(archive, "w") as stored:
        for name, payload in ((member, DESTINATION), ("untouched.txt", b"KEEP")):
            info = tarfile.TarInfo(name)
            info.mode = 0o644
            info.size = len(payload)
            stored.addfile(info, io.BytesIO(payload))
    return source, archive


def _begin_unlogged(tui, operation, destination, to_name=None):
    from ytnova_keys import Keys
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("J compare")
    tui.send_keystroke(Keys.MOVE if operation == "move" else Keys.COPY)
    assert tui.wait_for_text(operation.upper() + ": entry.txt")
    tui.send_keystroke(Keys.CTRL_U + to_name + Keys.ENTER if to_name else Keys.ENTER)
    assert tui.wait_for_text("To Directory:")
    tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)


def _assert_source_action_ready(tui):
    from ytnova_keys import Keys
    tui.send_keystroke(Keys.ENTER)
    tui.send_keystroke(Keys.COPY)
    assert tui.wait_for_text("COPY: entry.txt")
    tui.send_keystroke(Keys.ESC)


def _archive_payloads(path):
    import tarfile
    with tarfile.open(path) as stored:
        return {entry.name: stored.extractfile(entry).read()
                for entry in stored.getmembers() if entry.isfile()}


@pytest.mark.parametrize("operation", ["copy", "move"])
@pytest.mark.parametrize("decision", ["N", "Q", "\x1b"], ids=["no", "quit", "escape"])
def test_unlogged_nested_archive_conflict_keeps_sources_and_target(
    ytnova_binary, tmp_path, operation, decision
):
    from tui_harness import YtreeNovaTUI
    source, archive = _unlogged_fixture(tmp_path)
    before = source.read_bytes(), archive.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        _begin_unlogged(tui, operation, str(archive) + "/nested/deeper")
        assert tui.wait_for_text("Overwrite"), "\n".join(tui.get_screen_dump())
        assert tui.wait_for_text("dst older")
        assert tui.send_and_wait_for_condition("J", lambda lines: lines
            if "COMPARISON" in "\n".join(lines) else False)
        assert tui.wait_for_text(SOURCE.decode().strip())
        assert tui.wait_for_text(DESTINATION.decode().strip())
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition(decision, lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
    finally:
        tui.quit()
    assert (source.read_bytes(), archive.read_bytes()) == before


@pytest.mark.parametrize("operation", ["copy", "move"])
@pytest.mark.parametrize("replace", [False, True], ids=["insert", "replace"])
def test_unlogged_nested_archive_applied_transfer_has_exact_member_set(
    ytnova_binary, tmp_path, operation, replace
):
    from test_archive_tagged_move import _log_path
    from tui_harness import YtreeNovaTUI
    from ytnova_keys import Keys
    member = "nested/deeper/entry.txt"
    source, archive = _unlogged_fixture(tmp_path, member if replace else "old.txt")
    before = _archive_payloads(archive)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        _begin_unlogged(tui, operation, str(archive) + "/nested/deeper")
        if replace:
            assert tui.wait_for_text("Overwrite"), "\n".join(tui.get_screen_dump())
            tui.send_keystroke("Y")
        assert tui.wait_for_condition(lambda lines:
            _archive_payloads(archive).get(member) == SOURCE)
        assert source.exists() == (operation == "copy")
        if source.exists():
            assert source.read_bytes() == SOURCE
        _log_path(tui, archive)
        assert tui.wait_for_text("nested")
        tui.send_keystroke(Keys.SHOWALL)
        assert tui.wait_for_text("entry.txt")
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text(SOURCE.decode().strip())
    finally:
        tui.quit()
    before[member] = SOURCE
    assert _archive_payloads(archive) == before


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_unlogged_read_only_archive_rejects_before_conflict_and_preserves_source(
    ytnova_binary, tmp_path, operation
):
    import subprocess
    from tui_harness import YtreeNovaTUI
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "entry.txt"
    source.write_bytes(SOURCE)
    stored_dir = tmp_path / "stored"
    stored_dir.mkdir()
    stored = stored_dir / "entry.txt"
    stored.write_bytes(DESTINATION)
    archive = tmp_path / "readonly.a"
    subprocess.run(["ar", "rcs", str(archive), str(stored)], check=True)
    before = source.read_bytes(), archive.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        _begin_unlogged(tui, operation, archive)
        assert tui.wait_for_condition(lambda lines: lines if all(
            token in "\n".join(lines).lower() for token in ("archive", "support"))
            else False), "\n".join(tui.get_screen_dump())
        _assert_source_action_ready(tui)
    finally:
        tui.quit()
    assert (source.read_bytes(), archive.read_bytes()) == before


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_normal_missing_directory_control_still_creates_and_transfers(
    ytnova_binary, tmp_path, operation
):
    from tui_harness import YtreeNovaTUI
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "entry.txt"
    source.write_bytes(SOURCE)
    destination = tmp_path / "ordinary-destination"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        _begin_unlogged(tui, operation, destination)
        assert tui.wait_for_text("Create missing directory?")
        tui.send_keystroke("Y")
        assert tui.wait_for_condition(lambda lines:
            (destination / source.name).exists())
    finally:
        tui.quit()
    assert (destination / source.name).read_bytes() == SOURCE
    assert source.exists() == (operation == "copy")


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_corrupt_archive_ancestor_rejects_before_prompt_and_preserves_source(
    ytnova_binary, tmp_path, operation
):
    from tui_harness import YtreeNovaTUI
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "entry.txt"
    source.write_bytes(SOURCE)
    archive = tmp_path / "invalid.data"
    archive.write_bytes(b"PK\x03\x04broken")
    before = source.read_bytes(), archive.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        _begin_unlogged(tui, operation, str(archive) + "/nested")
        assert tui.wait_for_condition(lambda lines: lines if all(
            token in "\n".join(lines).lower() for token in ("archive", "inspect"))
            else False)
        _assert_source_action_ready(tui)
    finally:
        tui.quit()
    assert (source.read_bytes(), archive.read_bytes()) == before


def test_symlink_alias_replacement_updates_actual_inactive_archive_owner(
    ytnova_binary, tmp_path
):
    from test_archive_tagged_move import _log_path
    from tui_harness import YtreeNovaTUI
    from ytnova_keys import Keys
    source, archive = _unlogged_fixture(tmp_path, "entry.txt")
    alias = tmp_path / "alias.data"
    alias.symlink_to(archive.name)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        _log_path(tui, archive)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke("t")
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        _begin_unlogged(tui, "copy", alias)
        assert tui.wait_for_text("Overwrite")
        tui.send_keystroke("Y")
        assert tui.wait_for_condition(lambda lines:
            _archive_payloads(archive).get("entry.txt") == SOURCE)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_screen_change("2")
        import re
        assert tui.wait_for_condition(lambda lines: lines if any(
            "entry.txt" in line and re.search(r"\b" + str(len(SOURCE)) + r"(?:B)?\b", line)
            for line in lines) else False), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text(SOURCE.decode().strip())
    finally:
        tui.quit()
    assert alias.is_symlink()
    assert source.read_bytes() == SOURCE
    assert _archive_payloads(archive) == {"entry.txt": SOURCE, "untouched.txt": b"KEEP"}


def test_hardlink_sibling_cache_remains_unchanged_after_different_member_insert(
    ytnova_binary, tmp_path
):
    import os
    from test_archive_tagged_move import _log_path
    from tui_harness import YtreeNovaTUI
    from ytnova_keys import Keys
    source, archive = _unlogged_fixture(tmp_path, "entry.txt")
    alias = tmp_path / "hardlink.data"
    os.link(archive, alias)
    before = archive.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        _log_path(tui, archive)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        _begin_unlogged(tui, "copy", alias, "added.txt")
        assert tui.wait_for_condition(lambda lines:
            _archive_payloads(alias).get("added.txt") == SOURCE)
        assert archive.read_bytes() == before
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_screen_change("2")
        import re
        assert tui.wait_for_condition(lambda lines: lines if any(
            "entry.txt" in line and re.search(r"\b" + str(len(DESTINATION)) + r"(?:B)?\b", line)
            for line in lines) else False), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text(DESTINATION.decode().strip())
    finally:
        tui.quit()
    assert source.read_bytes() == SOURCE
    assert archive.read_bytes() == before
    assert _archive_payloads(alias) == {"entry.txt": DESTINATION, "untouched.txt": b"KEEP", "added.txt": SOURCE}


@pytest.mark.parametrize("operation", ["copy", "move"])
@pytest.mark.parametrize("alias_kind", ["symlink", "hardlink"])
def test_archive_alias_same_member_rejects_without_changing_either_endpoint(
    ytnova_binary, tmp_path, operation, alias_kind
):
    import os
    from test_archive_ui import _enter_archive_from_selected_file
    from tui_harness import YtreeNovaTUI
    source, archive = _unlogged_fixture(tmp_path, "entry.txt")
    source.unlink()
    moved_archive = source.parent / "source.tar"
    archive.rename(moved_archive)
    alias = tmp_path / "alias.data"
    if alias_kind == "symlink":
        alias.symlink_to(moved_archive)
    else:
        os.link(moved_archive, alias)
    before = moved_archive.read_bytes(), alias.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        _enter_archive_from_selected_file(tui)
        _begin_unlogged(tui, operation, alias)
        assert tui.wait_for_text("onto itself")
        _assert_source_action_ready(tui)
    finally:
        tui.quit()
    assert (moved_archive.read_bytes(), alias.read_bytes()) == before


def test_same_archive_alias_rename_move_keeps_new_member_live_in_source_cache(
    ytnova_binary, tmp_path
):
    from test_archive_ui import _enter_archive_from_selected_file
    from tui_harness import YtreeNovaTUI
    from ytnova_keys import Keys
    source, archive = _unlogged_fixture(tmp_path, "entry.txt")
    source.unlink()
    moved_archive = source.parent / "source.tar"
    archive.rename(moved_archive)
    alias = tmp_path / "alias.data"
    alias.symlink_to(moved_archive)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        _enter_archive_from_selected_file(tui)
        _begin_unlogged(tui, "move", alias, "moved.txt")
        assert tui.wait_for_condition(lambda lines:
            _archive_payloads(moved_archive) == {"moved.txt": DESTINATION, "untouched.txt": b"KEEP"})
        tui.send_keystroke(Keys.MOVE)
        assert tui.wait_for_text("MOVE: moved.txt")
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke(Keys.F7)
        assert tui.wait_for_text(DESTINATION.decode().strip())
    finally:
        tui.quit()
    assert alias.is_symlink()


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_archive_source_to_unlogged_nested_archive_compare_skip_keeps_containers(
    ytnova_binary, tmp_path, operation
):
    import io
    import tarfile
    from test_archive_ui import _enter_archive_from_selected_file
    from tui_harness import YtreeNovaTUI
    source, target = _unlogged_fixture(tmp_path)
    payload = source.read_bytes()
    source.unlink()
    source_archive = source.parent / "source.tar"
    with tarfile.open(source_archive, "w") as stored:
        info = tarfile.TarInfo("entry.txt")
        info.mode = 0o644
        info.size = len(payload)
        stored.addfile(info, io.BytesIO(payload))
    before = source_archive.read_bytes(), target.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source.parent))
    try:
        _enter_archive_from_selected_file(tui)
        _begin_unlogged(tui, operation, str(target) + "/nested/deeper")
        assert tui.wait_for_text("Overwrite")
        assert tui.wait_for_text("same time")
        assert tui.send_and_wait_for_condition("J", lambda lines: lines
            if "COMPARISON" in "\n".join(lines) else False)
        assert tui.wait_for_text(SOURCE.decode().strip())
        assert tui.wait_for_text(DESTINATION.decode().strip())
        assert tui.send_and_wait_for_condition("q", lambda lines: lines
            if "Overwrite" in "\n".join(lines) else False)
        assert tui.send_and_wait_for_condition("N", lambda lines: lines
            if "Overwrite" not in "\n".join(lines) else False)
    finally:
        tui.quit()
    assert (source_archive.read_bytes(), target.read_bytes()) == before


@pytest.mark.parametrize("decision", ["N", "Q", "\x1b", "A"], ids=["skip-one", "quit", "escape", "all"])
def test_tagged_disk_move_into_unlogged_archive_preserves_batch_outcomes(
    ytnova_binary, tmp_path, decision
):
    from test_archive_tagged_move import _write_archive
    from tui_harness import YtreeNovaTUI
    from ytnova_keys import Keys
    source = tmp_path / "source"
    source.mkdir()
    payloads = {"a_keep.txt": b"SOURCE_A", "b_move.txt": b"SOURCE_B"}
    old = {"a_keep.txt": b"DEST_A", "b_move.txt": b"DEST_B"}
    for name, payload in payloads.items():
        (source / name).write_bytes(payload)
    archive = tmp_path / "unlogged.data"
    untagged = source / "z_untagged.txt"
    untagged.write_bytes(b"KEEP_UNTAGGED")
    old[untagged.name] = b"DEST_UNTAGGED"
    _write_archive(archive, old)
    before = archive.read_bytes()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert tui.send_and_wait_for_screen_change("t")
        assert tui.send_and_wait_for_screen_change("t")
        assert tui.send_and_wait_for_screen_change(Keys.HOME)
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("MOVE: TAGGED FILES")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(archive) + Keys.ENTER)
        assert tui.wait_for_text("a_keep.txt?")
        if decision in ("Q", "\x1b"):
            assert tui.send_and_wait_for_condition(decision, lambda lines: lines
                if "Overwrite" not in "\n".join(lines) else False)
        else:
            tui.send_keystroke(decision)
        if decision == "N":
            assert tui.wait_for_text("b_move.txt?")
            assert tui.wait_for_text("a_keep.txt")
            assert (source / "a_keep.txt").read_bytes() == payloads["a_keep.txt"]
            assert tui.send_and_wait_for_condition("J", lambda lines: lines
                if "COMPARISON" in "\n".join(lines) else False)
            assert tui.wait_for_text("SOURCE_B")
            assert tui.wait_for_text("DEST_B")
            assert tui.send_and_wait_for_condition("q", lambda lines: lines
                if "b_move.txt?" in "\n".join(lines) else False)
            tui.send_keystroke("Y")
        if decision in ("N", "A"):
            assert tui.wait_for_condition(lambda lines:
                not (source / "b_move.txt").exists())
        else:
            assert tui.send_and_wait_for_condition("\x0e", lambda lines: lines
                if "MOVE: TAGGED FILES" in "\n".join(lines) else False)
            tui.send_keystroke(Keys.ESC)
    finally:
        tui.quit()
    if decision == "A":
        assert not any((source / name).exists() for name in payloads)
        assert _archive_payloads(archive) == {**payloads, untagged.name: old[untagged.name]}
    elif decision == "N":
        assert (source / "a_keep.txt").read_bytes() == payloads["a_keep.txt"]
        assert not (source / "b_move.txt").exists()
        assert _archive_payloads(archive) == {"a_keep.txt": old["a_keep.txt"], "b_move.txt": payloads["b_move.txt"], untagged.name: old[untagged.name]}
    else:
        assert {name: (source / name).read_bytes() for name in payloads} == payloads
        assert archive.read_bytes() == before

    assert untagged.read_bytes() == b"KEEP_UNTAGGED"


@pytest.mark.parametrize("source_kind", ["disk", "archive"])
def test_file_pathcopy_into_unlogged_nested_archive_classifies_before_mkdir(
    ytnova_binary, tmp_path, source_kind
):
    from test_archive_tagged_move import _write_archive
    from test_archive_ui import _enter_archive_from_selected_file
    from tui_harness import YtreeNovaTUI
    from ytnova_keys import Keys
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    if source_kind == "archive":
        source = source_dir / "source.tar"
        _write_archive(source, {"bundle/entry.txt": SOURCE})
        before = source.read_bytes()
    else:
        bundle = source_dir / "bundle"
        bundle.mkdir()
        source = bundle / "entry.txt"
        source.write_bytes(SOURCE)
        before = source.read_bytes()
    archive = tmp_path / "target.data"
    _write_archive(archive, {"untouched.txt": b"KEEP"})
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source_dir))
    try:
        if source_kind == "archive":
            _enter_archive_from_selected_file(tui)
        assert tui.send_and_wait_for_screen_change(Keys.DOWN)
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.PATHCOPY)
        assert tui.wait_for_text("PATHCOPY: entry.txt")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(archive) + "/incoming" + Keys.ENTER)
        assert tui.wait_for_condition(lambda lines:
            _archive_payloads(archive).get("incoming/bundle/entry.txt") == SOURCE)
    finally:
        tui.quit()
    assert source.read_bytes() == before
    assert _archive_payloads(archive) == {"untouched.txt": b"KEEP", "incoming/bundle/entry.txt": SOURCE}
