"""Terminal contracts for contextual modal commands and full-width viewers."""
from pathlib import Path

import pexpect
import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def configured(root, binary, rules, env=None):
    config = root / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text(rules, encoding="utf-8")
    (root / "marker.txt").touch()
    return YtreeNovaTUI(executable=binary, cwd=str(root), env_extra=env, dimensions=(36, 148))


def test_volume_keys_and_help_return_to_invoking_menu(tmp_path, ytnova_binary):
    term = configured(
        tmp_path, ytnova_binary,
        "[VOLUME]\n"
        "R | R | Detach | ACTION_VOLUME_RELEASE |\n"
        "F11 | F11 | Guide | ACTION_HELP |\n"
        "F12 | F12 | Back | ACTION_CANCEL |\n",
    )
    try:
        assert term.wait_for_text("marker.txt")
        term.send_keystroke("k")
        assert term.wait_for_text("R Detach")
        assert term.wait_for_text("F11 Guide")
        term.send_keystroke("\x1b[23~")
        assert term.wait_for_text("Volume Help")
        assert term.wait_for_text("R releases")
        assert term.wait_for_text("F12 closes")
        term.send_keystroke(Keys.ESC)
        assert term.wait_for_text("F12 Back")
        term.send_keystroke("\x1b[24~")
        assert term.wait_for_condition(
            lambda lines: any("dir view" in line for line in lines)
            and not any("Select Volume" in line for line in lines)
        )
    finally:
        term.quit()


def test_history_actions_keep_prompt_ownership(tmp_path, ytnova_binary):
    term = configured(
        tmp_path, ytnova_binary,
        "[HISTORY]\n"
        "B | B | Keep | ACTION_HISTORY_PIN |\n"
        "R | R | Remove | ACTION_HISTORY_DELETE |\n"
        "Z | Z | Back | ACTION_CANCEL |\n",
    )
    try:
        assert term.wait_for_text("marker.txt")
        term.send_keystroke("f")
        assert term.wait_for_text("FILTER:")
        term.send_keystroke("\x15*.txt\r")
        assert term.wait_for_text("dir view")
        term.send_keystroke("f")
        assert term.wait_for_text("FILTER:")
        term.send_keystroke(Keys.UP)
        assert term.wait_for_text("B Keep"), "\n".join(term.get_screen_dump())
        term.send_keystroke(Keys.F1)
        assert term.wait_for_text("History Help")
        assert term.wait_for_text("B pins")
        assert term.wait_for_text("R deletes")
        term.send_keystroke(Keys.ESC)
        assert term.wait_for_text("Z Back")
        term.send_keystroke("z")
        assert term.wait_for_condition(
            lambda lines: any("FILTER:" in line for line in lines)
            and not any("B Keep" in line for line in lines)
        )
        term.send_keystroke(Keys.ESC)
        assert term.wait_for_text("dir view")
    finally:
        term.quit()


@pytest.mark.parametrize("key", ["v", "h"])
def test_viewer_resize_reflows_frame_and_keeps_mode(tmp_path, ytnova_binary, key):
    name = "資料" * 17 + "_最後.txt"
    (tmp_path / name).write_text("viewer sample\n" * 90, encoding="utf-8")
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nFORCE_INTERNAL_VIEWER=1\n")
    term = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path), dimensions=(27, 90))
    try:
        assert term.wait_for_text("dir view")
        term.send_keystroke(Keys.ENTER)
        assert term.wait_for_text("file view")
        term.send_keystroke(key)
        mode = "View file in hexadecimal mode" if key == "h" else "View file"
        assert term.wait_for_text(mode)
        for rows, cols in [(40, 182), (26, 82)]:
            old_footer = next(i for i, row in enumerate(term.get_screen_dump()) if mode in row)
            term.screen.resize(lines=rows, columns=cols)
            term.child.setwinsize(rows, cols)
            assert term.wait_for_condition(
                lambda lines: any(mode in row and i != old_footer for i, row in enumerate(lines))
                and any("File:" in row and "_最後.txt" in row for row in lines)
            )
        term.send_keystroke("q")
        assert term.wait_for_text("file view")
    finally:
        term.quit()


@pytest.mark.parametrize("bindings", [
    "R | R | Back | ACTION_CANCEL |\nr | r | Use | ACTION_ENTER |",
    "D | D | Choose | ACTION_ENTER |",
    "Ctrl+I | Ctrl+I | Pick | ACTION_ENTER |",
    "^M | ^M | Pick | ACTION_ENTER |",
    "^J | ^J | Pick | ACTION_ENTER |",
    "^[ | ^[ | Back | ACTION_CANCEL |",
    "H | H | Pick | ACTION_ENTER |",
    "F1 | F1 | Pick | ACTION_ENTER |",
])
def test_ambiguous_volume_keys_are_rejected(tmp_path, ytnova_binary, bindings):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "commands.conf").write_text("[VOLUME]\n" + bindings + "\n", encoding="utf-8")
    child = pexpect.spawn(
        ytnova_binary, cwd=str(tmp_path), env={"TERM": "xterm", "HOME": str(tmp_path)},
        dimensions=(36, 140),
    )
    try:
        child.expect_exact(b"LoadCommands failed", timeout=5)
        child.expect(pexpect.EOF, timeout=5)
    finally:
        child.close(force=True)
    assert child.exitstatus != 0


def test_volume_resize_preserves_selection_during_watcher_changes(tmp_path, ytnova_binary):
    origin, target = tmp_path / "start_here", tmp_path / "other_disk"
    origin.mkdir()
    target.mkdir()
    (origin / "one.txt").touch()
    (target / "two.txt").touch()
    term = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                        args=[str(origin), str(target)], dimensions=(38, 160))
    try:
        assert term.wait_for_text("one.txt")
        term.send_keystroke("k")
        assert term.wait_for_text("Select Volume")
        term.send_keystroke(Keys.DOWN)
        assert term.wait_for_condition(
            lambda lines: any("[*]" in row and target.name in row for row in lines)
        )
        (origin / "arrived.txt").touch()
        for rows, cols in [(26, 86), (42, 180)]:
            old_title = next(i for i, row in enumerate(term.get_screen_dump())
                             if "Select Volume" in row)
            term.screen.resize(lines=rows, columns=cols)
            term.child.setwinsize(rows, cols)
            assert term.wait_for_condition(
                lambda lines: any("Select Volume" in row and i != old_title
                                  for i, row in enumerate(lines))
                and any("[*]" in row and target.name in row for row in lines)
            )
        term.send_keystroke(Keys.ENTER)
        assert term.wait_for_text("two.txt")
    finally:
        term.quit()


def test_nested_help_uses_german_modal_bindings(tmp_path, ytnova_binary):
    term = configured(
        tmp_path, ytnova_binary,
        "[VOLUME]\n"
        "R | R | Lösen | ACTION_VOLUME_RELEASE |\n"
        "Z | Z | Abbruch | ACTION_CANCEL |\n",
        {"LC_ALL": "de_DE.UTF-8", "LANG": "de_DE.UTF-8", "LANGUAGE": "de"},
    )
    try:
        assert term.wait_for_text("marker.txt")
        term.send_keystroke("k")
        assert term.wait_for_text("R Lösen"), "\n".join(term.get_screen_dump())
        term.send_keystroke(Keys.F1)
        source = Path("etc/help/f1.de.md").read_text(encoding="utf-8")
        for key, action in [("R", "ACTION_VOLUME_RELEASE"), ("Z", "ACTION_CANCEL")]:
            tail = source.split("key:volume:" + action + "}")[1].lstrip("`").split()
            assert term.wait_for_text(" ".join([key, *tail[:2]])), "\n".join(term.get_screen_dump())
        term.send_keystroke(Keys.ESC)
        assert term.wait_for_text("Z Abbruch")
        term.send_keystroke("z")
        assert term.wait_for_condition(lambda lines: not any("R Lösen" in line for line in lines))
    finally:
        term.quit()
