import subprocess
import zipfile

from test_core import _run_archive_payload_driver, archive_payload_driver
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def test_archive_payload_preserves_sources_with_matching_basenames(
    archive_payload_driver, tmp_path
):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    paths = [left / "shared.txt", right / "shared.txt", tmp_path / "shared.txt"]
    for path in paths:
        path.write_text(str(path.parent), encoding="utf-8")

    rc, originals, entries = _run_archive_payload_driver(
        archive_payload_driver, [left, right, paths[-1]]
    )

    assert rc == 0
    assert originals == [str(left), str(right), str(paths[-1])]
    assert set(entries) == {
        (str(paths[0]), "left/shared.txt"),
        (str(paths[1]), "right/shared.txt"),
        (str(paths[2]), "shared.txt"),
    }


def test_archive_payload_lists_an_overlapping_selection_once(
    archive_payload_driver, tmp_path
):
    tree = tmp_path / "tree"
    branch = tree / "branch"
    branch.mkdir(parents=True)
    entry = branch / "shared.txt"
    entry.touch()

    rc, originals, entries = _run_archive_payload_driver(
        archive_payload_driver, [branch, tree, entry]
    )

    assert rc == 0
    assert originals == [str(branch), str(tree), str(entry)]
    assert entries == [(str(entry), "tree/branch/shared.txt")]


def test_tagged_move_to_nested_read_only_archive_keeps_all_sources(
    ytnova_binary, tmp_path
):
    source = tmp_path / "source"
    source.mkdir()
    payloads = {"first.txt": b"first source", "second.txt": b"second source"}
    for name, payload in payloads.items():
        (source / name).write_bytes(payload)

    member = tmp_path / "original.txt"
    member.write_bytes(b"unchanged archive content")
    archive = tmp_path / "readonly.data"
    subprocess.run(["ar", "rcs", str(archive), str(member)], check=True)
    before = archive.read_bytes()

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert tui.send_and_wait_for_screen_change("t")
        assert tui.send_and_wait_for_screen_change("t")
        tui.send_keystroke("\x0e")
        assert tui.wait_for_text("MOVE: TAGGED FILES")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(archive / "nested") + Keys.ENTER)
        assert tui.wait_for_condition(
            lambda lines: any(
                "archive" in line.lower() and "support" in line.lower()
                for line in lines
            )
        )
    finally:
        tui.quit()

    assert {name: (source / name).read_bytes() for name in payloads} == payloads
    assert archive.read_bytes() == before


def test_showall_archive_keeps_same_named_tagged_files_from_sibling_directories(
    ytnova_binary, tmp_path
):
    root = tmp_path / "source"
    payloads = {"left/shared.txt": b"left file", "right/shared.txt": b"right file"}
    for name, content in payloads.items():
        path = root / name
        path.parent.mkdir(parents=True)
        path.write_bytes(content)
    destination = tmp_path / "selection.zip"

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        tui.send_keystroke(Keys.EXPAND_ALL)
        assert tui.send_and_wait_for_condition(
            Keys.SHOWALL,
            lambda lines: sum(line.count("shared.txt") for line in lines) >= 2,
        )
        tui.send_keystroke(Keys.CTRL_T)
        assert tui.send_and_wait_for_condition(
            "Z", lambda lines: any("Create archive:" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            str(destination) + Keys.ENTER,
            lambda _lines: destination.is_file() and zipfile.is_zipfile(destination),
        )
    finally:
        tui.quit()

    with zipfile.ZipFile(destination) as stored:
        assert sorted(stored.namelist()) == sorted(payloads)
        assert {name: stored.read(name) for name in stored.namelist()} == payloads



def test_archive_both_selected_split_directories_keeps_relative_paths(
    ytnova_binary, tmp_path
):
    root = tmp_path / "source"
    payloads = {"left/shared.txt": b"left file", "right/shared.txt": b"right file"}
    for name, content in payloads.items():
        path = root / name
        path.parent.mkdir(parents=True)
        path.write_bytes(content)
    destination = tmp_path / "split.zip"

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(root))
    try:
        assert tui.wait_for_text("left")
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: any(
                line.startswith("Path:") and str(root / "left") in line for line in lines
            )
        )
        assert tui.send_and_wait_for_screen_change(Keys.F8)
        assert tui.send_and_wait_for_screen_change(Keys.TAB)
        assert tui.send_and_wait_for_condition(
            Keys.DOWN, lambda lines: any(
                line.startswith("Path:") and str(root / "right") in line for line in lines
            )
        )
        assert tui.send_and_wait_for_condition(
            "Z", lambda lines: any("split directories" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            "B", lambda lines: any("Create archive:" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            str(destination) + Keys.ENTER,
            lambda _lines: destination.is_file() and zipfile.is_zipfile(destination),
        )
    finally:
        tui.quit()

    with zipfile.ZipFile(destination) as stored:
        assert sorted(stored.namelist()) == sorted(payloads)
        assert {name: stored.read(name) for name in stored.namelist()} == payloads
