import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _open_conflict(binary, root, operation, logged=False):
    source = root / "source"
    destination = (source if logged else root) / "target"
    source.mkdir()
    destination.mkdir()
    original = source / "entry.txt"
    conflict = destination / "entry.txt"
    original.write_bytes(b"source data")
    conflict.write_bytes(b"original destination")

    tui = YtreeNovaTUI(executable=binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.COPY if operation == "copy" else Keys.MOVE)
        assert tui.wait_for_text(f"{operation.upper()}: entry.txt")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(destination) + Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
    except BaseException:
        tui.quit()
        raise
    return tui, original, conflict


def _open_generated_name(tui):
    tui.send_keystroke("g")
    assert tui.wait_for_text("Keep both as:")


@pytest.mark.parametrize("operation", ["copy", "move"])
@pytest.mark.parametrize("logged", [False, True])
def test_generated_transfer_preserves_existing_destination(
    ytnova_binary, tmp_path, operation, logged
):
    tui, original, conflict = _open_conflict(ytnova_binary, tmp_path, operation, logged)
    try:
        conflict.with_name("entry.1.txt").write_bytes(b"another existing file")
        _open_generated_name(tui)
        assert tui.wait_for_text("entry.2.txt")
        tui.send_keystroke(Keys.ENTER)
        generated = conflict.with_name("entry.2.txt")
        assert tui.wait_for_condition(
            lambda _: generated.exists() and original.exists() == (operation == "copy")
        )
        assert generated.read_bytes() == b"source data"
        assert conflict.read_bytes() == b"original destination"
        assert conflict.with_name("entry.1.txt").read_bytes() == b"another existing file"
    finally:
        tui.quit()


@pytest.mark.parametrize("operation", ["copy", "move"])
def test_generated_name_only_applies_to_current_tagged_conflict(
    ytnova_binary, tmp_path, operation
):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    for name in ("a.txt", "b.txt"):
        (source / name).write_bytes(b"source")
        (target / name).write_bytes(b"destination")
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(source))
    try:
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        tui.send_keystroke(Keys.CTRL_T)
        tui.send_keystroke("\x0e" if operation == "move" else "\x03")
        assert tui.wait_for_text(f"{operation.upper()}: TAGGED FILES")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("To Directory:")
        tui.send_keystroke(Keys.CTRL_U + str(target) + Keys.ENTER)
        assert tui.wait_for_text("a.txt?")
        _open_generated_name(tui)
        assert tui.wait_for_text("a.1.txt")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("b.txt?")
        tui.send_keystroke("n")
        assert tui.wait_for_condition(
            lambda lines: all("Overwrite" not in line for line in lines)
        )
        assert (target / "a.1.txt").read_bytes() == b"source"
        assert (target / "a.txt").read_bytes() == b"destination"
        assert (target / "b.txt").read_bytes() == b"destination"
        assert not (target / "b.1.txt").exists()
        assert (source / "b.txt").exists()
        assert (source / "a.txt").exists() == (operation == "copy")
    finally:
        tui.quit()


def test_cancelled_generated_name_can_be_reopened_and_edited(ytnova_binary, tmp_path):
    tui, original, conflict = _open_conflict(ytnova_binary, tmp_path, "copy")
    try:
        _open_generated_name(tui)
        assert tui.wait_for_text("entry.1.txt")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("Overwrite")
        assert not conflict.with_name("entry.1.txt").exists()
        _open_generated_name(tui)
        tui.send_keystroke(Keys.CTRL_U + "edited.txt" + Keys.ENTER)
        generated = conflict.with_name("edited.txt")
        assert tui.wait_for_condition(lambda _: generated.exists())
        assert generated.read_bytes() == original.read_bytes()
        assert conflict.read_bytes() == b"original destination"
    finally:
        tui.quit()


def test_generated_move_does_not_overwrite_a_late_arrival(ytnova_binary, tmp_path):
    tui, original, conflict = _open_conflict(ytnova_binary, tmp_path, "move")
    try:
        _open_generated_name(tui)
        assert tui.wait_for_text("entry.1.txt")
        competing = conflict.with_name("entry.1.txt")
        competing.write_bytes(b"concurrent creation")
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("That filename already exists")
        assert competing.read_bytes() == b"concurrent creation"
        assert original.read_bytes() == b"source data"
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("Overwrite")
        _open_generated_name(tui)
        assert tui.wait_for_text("entry.2.txt")
        tui.send_keystroke(Keys.ENTER)
        generated = conflict.with_name("entry.2.txt")
        assert tui.wait_for_condition(lambda _: generated.exists() and not original.exists())
        assert generated.read_bytes() == b"source data"
        assert conflict.read_bytes() == b"original destination"
        assert competing.read_bytes() == b"concurrent creation"
    finally:
        tui.quit()
