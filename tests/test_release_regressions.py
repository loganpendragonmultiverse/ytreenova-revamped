from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys
from helpers_ui import footer_text_from_lines, line_marks_file_as_tagged, tree_row_visible
from test_archive_ui import _create_tar, _create_tar_with_empty_dir, _enter_archive_from_selected_file
from itertools import pairwise
import os


def test_minus_releases_local_files_before_collapsing_children(tmp_path, ytnova_binary):
    child = tmp_path / "nested_branch"
    child.mkdir()
    root_file = tmp_path / "local-note"
    local_contents = "local\n"
    root_file.write_text(local_contents)
    (child / "child-note").write_text("nested\n")

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_content(root_file.name)
        assert tui.send_and_wait_for_condition(
            "-",
            lambda lines: child.name in "\n".join(lines)
            and root_file.name not in "\n".join(lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "-", lambda lines: child.name not in "\n".join(lines), timeout=3
        )
        assert root_file.read_text() == local_contents
    finally:
        tui.quit()


def test_binary_preview_end_keeps_last_rows_visible(tmp_path, ytnova_binary):
    path = tmp_path / "binary-preview"
    tail = "BINARY_TAIL_TEST"
    path.write_bytes(bytes(16 * 100) + tail.encode())

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_content(path.name)
        assert tui.send_and_wait_for_condition(
            Keys.F7, lambda lines: "00000000" in "\n".join(lines), timeout=3
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "\x1b[1;2F", lambda lines: tail in "\n".join(lines), timeout=3
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()


def test_showall_uses_current_panel_filter(tmp_path, ytnova_binary):
    file = tmp_path / "visible-note"
    file.touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_content(file.name)
        assert tui.send_and_wait_for_screen_change(Keys.F8, timeout=3)
        assert tui.send_and_wait_for_condition(
            Keys.FILTER + Keys.CTRL_U + "no-match" + Keys.ENTER,
            lambda lines: "<no-match>" in "\n".join(lines),
            timeout=3,
        )
        assert tui.send_and_wait_for_screen_change(Keys.TAB, timeout=3)
        assert tui.send_and_wait_for_condition(
            Keys.SHOWALL,
            lambda lines: file.name in "\n".join(lines)
            and "file view" in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()


def test_directory_copy_detects_missing_result(tmp_path, ytnova_binary):
    root = tmp_path / "root"
    root.mkdir()
    source = root / "branch"
    source.mkdir()
    (source / "payload").touch()
    destination = tmp_path / "destination"
    destination.mkdir()
    commands = tmp_path / "commands"
    commands.mkdir()
    copy_command = commands / "cp"
    copy_command.write_text("#!/bin/sh\nexit 0\n")
    copy_command.chmod(0o755)

    tui = YtreeNovaTUI(
        executable=ytnova_binary,
        cwd=str(root),
        env_extra={"PATH": str(commands) + os.pathsep + os.defpath},
    )
    try:
        assert tui.wait_for_content(source.name)
        assert tui.send_and_wait_for_screen_change(Keys.DOWN, timeout=3)
        assert tui.send_and_wait_for_condition(
            Keys.COPY, lambda lines: "COPY:" in "\n".join(lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: "To Directory:" in "\n".join(lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_U + str(destination) + Keys.ENTER,
            lambda lines: "did not create" in "\n".join(lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        assert not (destination / source.name).exists()
    finally:
        tui.quit()


def test_directory_jump_moves_selection_with_footer_intact(tmp_path, ytnova_binary):
    target = tmp_path / "zebra-branch"
    target.mkdir()
    file = target / "found-note"
    file.touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_content(target.name)
        assert tui.send_and_wait_for_condition(
            "/z",
            lambda lines: file.name in "\n".join(lines)
            and "dir view" in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER, wait=0)
    finally:
        tui.quit()


def test_aggregate_owner_jump_preserves_file_focus(tmp_path, ytnova_binary):
    owner = tmp_path / "owner-branch"
    owner.mkdir()
    file = owner / "owned-note"
    file.touch()
    sibling = tmp_path / "sibling-branch"
    sibling.mkdir()
    owner_jump_hint = "\\ to dir"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_content(owner.name)
        assert tui.send_and_wait_for_condition(
            Keys.SHOWALL,
            lambda lines: file.name in "\n".join(lines)
            and owner_jump_hint in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "2",
            lambda lines: file.name in "\n".join(lines)
            and owner_jump_hint in footer_text_from_lines(lines).lower(),
            timeout=3,
        )
        assert tui.send_and_wait_for_condition(
            "\\",
            lambda lines: owner.name in "\n".join(lines)
            and "file view" in footer_text_from_lines(lines).lower()
            and owner_jump_hint not in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "3",
            lambda lines: file.name in "\n".join(lines)
            and "file view" in footer_text_from_lines(lines).lower()
            and not tree_row_visible(lines, sibling.name),
            timeout=3,
        )
        assert tui.send_and_wait_for_condition(
            Keys.END,
            lambda lines: file.name in "\n".join(lines)
            and "file view" in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()



def test_attributes_preserve_both_ends_of_a_long_filename(tmp_path, ytnova_binary):
    file = tmp_path / "identity-first-report-2026-with-extra-detail-final.txt"
    file.touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        def has_identity(lines):
            for header, value in pairwise(lines):
                if "ATTRIBUTES" in header:
                    contents, _, _ = value.rpartition("x")
                    _, _, stats = contents.partition("x")
                    return "identity" in stats and "final.txt" in stats
            return False

        assert tui.send_and_wait_for_condition(Keys.ENTER, has_identity, timeout=3), (
            "\n".join(tui.get_screen_dump())
        )
    finally:
        tui.quit()



def test_single_escape_interrupts_recursive_scan(tmp_path, ytnova_binary):
    leaf = tmp_path / "scan-target" / "second" / "third" / "fourth" / "deepest"
    leaf.mkdir(parents=True)
    for i in range(600):
        (leaf / f"sample-{i:03d}").touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        branch = leaf.relative_to(tmp_path).parts[0]
        assert tui.wait_for_content(branch)
        tui.send_keystroke(Keys.EXPAND_ALL + Keys.ESC, wait=0.4)
        assert tui.send_and_wait_for_condition(
            "/s",
            lambda lines: branch in next(iter(lines), "")
            and "dir view" in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER, wait=0)
    finally:
        tui.quit()



def test_output_file_prompt_shows_actual_directory(tmp_path, ytnova_binary):
    branch = tmp_path / "output-branch"
    branch.mkdir()
    (branch / "source-listing").touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(36, 160))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: branch.name in next(iter(lines), ""), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            "o", lambda lines: any("Output to:" in line for line in lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            "f",
            lambda lines: any("Output file" in line and str(branch) in line for line in lines)
            and all(
                any(label in line for line in lines)
                for label in ("VOLUME STATS", "CURRENT DIR", "ATTRIBUTES")
            ),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        export = branch / "contents.txt"
        assert tui.send_and_wait_for_condition(
            export.name + Keys.ENTER,
            lambda _lines: export.exists() and "source-listing" in export.read_text(),
            timeout=3,
        )
    finally:
        tui.quit()


def test_archive_with_only_one_empty_directory_renders_a_tree_child(
    ytnova_binary, tmp_path
):
    name = "empty-child"
    archive_path = tmp_path / "single-directory.tar"
    _create_tar_with_empty_dir(archive_path, name)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        assert tui.send_and_wait_for_condition(
            Keys.EXPAND_ALL,
            lambda lines: name not in next(iter(lines), "")
            and any(name in line.partition("x")[2].partition("x")[0] for line in lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()

def test_archive_tagged_output_writes_member(tmp_path, ytnova_binary):
    archive = tmp_path / "input.tar"
    _create_tar(archive, {"inside/entry.txt": "archive content"})
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        tui.send_keystroke(Keys.DOWN, wait=0)
        assert tui.send_and_wait_for_condition(
            Keys.ENTER,
            lambda lines: "file view" in footer_text_from_lines(lines).lower(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.CTRL_T, wait=0)
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_O, lambda lines: any("Output to:" in line for line in lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            "f", lambda lines: any("Output file" in line for line in lines), timeout=3
        )
        out = tmp_path / "tagged.txt"
        expected = "archive content\n"
        assert tui.send_and_wait_for_condition(
            out.name + Keys.ENTER,
            lambda _lines: out.exists() and out.read_text() == expected,
            timeout=3,
        )
    finally:
        tui.quit()

def test_f7_search_keeps_matching_tags_and_opens_internal_viewer(tmp_path, ytnova_binary):
    match = tmp_path / "hit.txt"
    miss = tmp_path / "miss.txt"
    needle = "preview_search_hit"
    match.write_text(needle + "\n")
    miss.write_text("different text\n")
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nTAGGEDVIEWER=internal\n")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.F7, lambda lines: any(needle in line for line in lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_T,
            lambda lines: any(line_marks_file_as_tagged(line, match.name) for line in lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_S, lambda lines: any("SEARCH TAGGED" in line for line in lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            needle + Keys.ENTER,
            lambda lines: any(line_marks_file_as_tagged(line, match.name) for line in lines)
            and not any(line_marks_file_as_tagged(line, miss.name) for line in lines),
            timeout=4,
        )
        assert tui.send_and_wait_for_condition(
            Keys.CTRL_V,
            lambda lines: "File:" in next(iter(lines), "") and any(needle in line for line in lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()


def test_vi_navigation_and_volume_menu_are_distinguishable(tmp_path, ytnova_binary):
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nVI_KEYS=1\n")
    target = tmp_path / "target"
    target.mkdir()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.send_and_wait_for_condition(
            "j",
            lambda lines: target.name in next(iter(lines), "")
            and "k volume" in footer_text_from_lines(lines).lower(),
            timeout=3,
        )
        assert tui.send_and_wait_for_condition(
            "k", lambda lines: target.name not in next(iter(lines), ""), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            "K", lambda lines: any("Select Volume" in line for line in lines), timeout=3
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()



def test_wide_names_keep_their_rows_in_split_tree_and_file_lists(tmp_path, ytnova_binary):
    directory = tmp_path / (("r\u00e9" * 13) + "-dir")
    directory.mkdir()
    file = tmp_path / (("f\u00e9" * 13) + "-file")
    file.touch()
    (tmp_path / "next-file").touch()
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(36, 100))
    try:
        assert tui.send_and_wait_for_condition(
            Keys.F8,
            lambda lines: any(directory.name in line for line in lines)
            and any(file.name in line for line in lines)
            and any("next-file" in line for line in lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()



def test_global_owner_jump_uses_the_destination_archive_mode(tmp_path, ytnova_binary):
    archive = tmp_path / "source.tar"
    member = "unique-archive-entry.txt"
    payload = "archive owner payload"
    _create_tar(archive, {member: payload})
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        _enter_archive_from_selected_file(tui)
        assert tui.send_and_wait_for_screen_change("\\", timeout=3)
        assert tui.send_and_wait_for_screen_change(Keys.ESC, timeout=3)
        assert tui.send_and_wait_for_condition(
            "g", lambda lines: any(member in line for line in lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            Keys.FILTER + Keys.CTRL_U + member + Keys.ENTER,
            lambda lines: any(member in line for line in lines)
            and "file view" in footer_text_from_lines(lines).lower(),
            timeout=3,
        )
        assert tui.send_and_wait_for_condition(
            "\\",
            lambda lines: "archive" in footer_text_from_lines(lines).lower()
            and any(member in line for line in lines),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
        assert tui.send_and_wait_for_condition(
            "o", lambda lines: any("Output to:" in line for line in lines), timeout=3
        )
        assert tui.send_and_wait_for_condition(
            "f", lambda lines: any("Output file" in line for line in lines), timeout=3
        )
        output = tmp_path / "exported.txt"
        assert tui.send_and_wait_for_condition(
            str(output) + Keys.ENTER,
            lambda _lines: output.exists() and payload in output.read_text(),
            timeout=3,
        ), "\n".join(tui.get_screen_dump())
    finally:
        tui.quit()
