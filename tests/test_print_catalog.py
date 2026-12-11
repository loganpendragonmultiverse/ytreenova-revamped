import shlex
from zipfile import ZipFile

from helpers_ui import tree_panel_selected_label
from test_print_feature import (
    _choose_output_route,
    _cycle_output_format,
    _enter_file_mode,
    _open_output_flow,
    _spawn_controller,
    _wait_for_output_file,
    _wait_for_screen_text,
)
from ytnova_keys import Keys


def _select_file_catalog(ytnova):
    _choose_output_route(ytnova, "F", "Output file [Raw]")
    _cycle_output_format(ytnova, "Frame separator")
    ytnova.child.send(Keys.ENTER)
    _wait_for_screen_text(ytnova, "Output file [Framed]")
    _cycle_output_format(ytnova, "Output file [Page break]")
    _cycle_output_format(ytnova, "Output file [Catalog]")


def test_directory_catalog_is_sorted_and_only_walks_logged_entries(tmp_path):
    source = tmp_path / "source"
    nested = source / "branch"
    nested.mkdir(parents=True)
    (source / "z-name").write_text("not catalog content")
    (nested / "deep.txt").write_text("not catalog content")
    (source / "alpha.txt").write_text("not catalog content")
    (source / "line\nbreak").write_text("not catalog content")
    shallow = tmp_path / "initial"
    expanded = tmp_path / "expanded"

    ytnova = _spawn_controller(str(source))
    try:
        assert ytnova.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: tree_panel_selected_label(lines) == "branch"
        )
        _wait_for_screen_text(ytnova, "deep.txt")
        assert ytnova.send_and_wait_for_condition(
            "-", lambda lines: any("Unlogged" in line for line in lines)
        )
        assert ytnova.send_and_wait_for_condition(
            Keys.UP, lambda lines: tree_panel_selected_label(lines) == source.name
        )
        _open_output_flow(ytnova)
        _select_file_catalog(ytnova)
        ytnova.input_text(str(shallow))
        _wait_for_output_file(ytnova, str(shallow))

        assert ytnova.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: tree_panel_selected_label(lines) == "branch"
        )
        assert ytnova.send_and_wait_for_condition(
            "+", lambda lines: any("deep.txt" in line for line in lines)
        )
        assert ytnova.send_and_wait_for_condition(
            Keys.UP, lambda lines: tree_panel_selected_label(lines) == source.name
        )
        _open_output_flow(ytnova)
        _select_file_catalog(ytnova)
        ytnova.input_text(str(expanded))
        _wait_for_output_file(ytnova, str(expanded))
    finally:
        ytnova.quit()

    assert shallow.read_text().splitlines() == [
        "alpha.txt", "branch/", r"line\x0Abreak", "z-name"
    ]
    assert expanded.read_text().splitlines() == [
        "alpha.txt", "branch/", "branch/deep.txt", r"line\x0Abreak", "z-name"
    ]


def test_selected_file_catalog_writes_its_name_instead_of_payload(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "report.txt").write_text("private-content")
    output = tmp_path / "names"
    ytnova = _spawn_controller(str(source))
    try:
        _enter_file_mode(ytnova)
        _open_output_flow(ytnova)
        _select_file_catalog(ytnova)
        ytnova.input_text(str(output))
        _wait_for_output_file(ytnova, str(output))
    finally:
        ytnova.quit()

    assert output.read_text().splitlines() == ["report.txt"]


def test_archive_catalog_can_be_sent_to_hardcopy_command(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    archive_path = source / "sample.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("last.txt", "do not extract")
        archive.writestr("branch/deep.txt", "do not extract")
        archive.writestr("first.txt", "do not extract")
    output = tmp_path / "archive-names"
    ytnova = _spawn_controller(str(source))
    try:
        ytnova.child.send(Keys.LOG)
        _wait_for_screen_text(ytnova, "Log Path")
        ytnova.input_text(str(archive_path))
        _wait_for_screen_text(ytnova, "branch")
        ytnova.child.send(Keys.EXPAND_ALL)
        _open_output_flow(ytnova)
        _choose_output_route(ytnova, "H", "Printer command:")
        _cycle_output_format(ytnova, "Printer command [Catalog]:")
        ytnova.input_text(f"cat > {shlex.quote(str(output))}")
        _wait_for_screen_text(ytnova, "Hit return")
        ytnova.child.send(Keys.ENTER)
        _wait_for_output_file(ytnova, str(output))
    finally:
        ytnova.quit()

    assert output.read_text().splitlines() == [
        "branch/", "branch/deep.txt", "first.txt", "last.txt"
    ]
