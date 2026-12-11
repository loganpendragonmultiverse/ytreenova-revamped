"""The J entrypoint validates native unified-diff formats against its inputs."""
import shlex

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _lines(*lines):
    return "printf '%s\\n' " + " ".join(shlex.quote(line) for line in lines) + "\n"


def _unified(left="old", right="new", left_range="1,1", right_range="1,1"):
    lines = ["--- left", "+++ right", f"@@ -{left_range} +{right_range} @@"]
    if left is not None:
        lines.append("-" + left)
    if right is not None:
        lines.append("+" + right)
    return _lines(*lines)


def _warning(side):
    return f"printf 'Warning: missing newline at end of file %s\\n' \"${side}\" >&2\n"


_NATIVE_CASES = [
    ("same", "same\n", "same\n", _lines("No differences encountered"), 0),
    ("empty", "", "", _lines("No differences encountered"), 0),
    ("same-no-newline", "same", "same", _warning(3) + _warning(4)
     + _lines("No differences encountered"), 0),
    ("added", "", "added\n", _unified(None, "added", "1,0", "1,1"), 1),
    ("removed", "removed\n", "", _unified("removed", None, "1,1", "1,0"), 1),
    ("no-newline", "old", "new", _warning(3) + _warning(4) + _unified(), 1),
    ("left-no-newline", "old", "new\n", _warning(3) + _unified(), 1),
    ("warnings-after-body", "old", "new", _unified() + _warning(3) + _warning(4), 1),
    ("warnings-between-lines", "old", "new", _lines("--- left") + _warning(3)
     + _lines("+++ right", "@@ -1,1 +1,1 @@", "-old") + _warning(4) + _lines("+new"), 1),
    ("warning-like-payload", "Warning: missing newline at end of file /x\n", "new\n",
     _unified("Warning: missing newline at end of file /x"), 1),
]


def _open_provider(binary, root, left, right, script, exit_code, temp_name=".temps"):
    source = root / "a_source.txt"
    target = root / "z_target.txt"
    source.write_text(left)
    target.write_text(right)
    commands = root / ".commands"
    commands.mkdir()
    provider = commands / "diff"
    provider.write_text("#!/bin/sh\n" + script + f"exit {exit_code}\n")
    provider.chmod(0o755)
    temps = root / temp_name
    temps.mkdir()
    tui = YtreeNovaTUI(executable=binary, cwd=str(root),
                       env_extra={"PATH": str(commands), "TMPDIR": str(temps)})
    tui.send_keystroke(Keys.ENTER)
    tui.send_keystroke("J")
    assert tui.wait_for_text("COMPARE TARGET:")
    tui.send_keystroke(Keys.CTRL_U + str(target) + Keys.ENTER)
    return tui, source, target, temps


@pytest.mark.parametrize("name,left,right,script,exit_code", _NATIVE_CASES,
                         ids=[case[0] for case in _NATIVE_CASES])
def test_j_accepts_verified_native_metadata(
    ytnova_binary, tmp_path, name, left, right, script, exit_code
):
    tui, source, target, temps = _open_provider(
        ytnova_binary, tmp_path, left, right, script, exit_code
    )
    try:
        assert tui.wait_for_text("COMPARISON"), "\n".join(tui.get_screen_dump())
        assert tui.wait_for_text("identical" if left == right else "difference")
        for text in (left, right):
            if text:
                assert tui.wait_for_text(text.rstrip("\n"))
        tui.send_keystroke("q")
        assert tui.wait_for_text("J compare")
        assert not list(temps.glob("ytnova_diff_*"))
        tui.send_keystroke("J")
        assert tui.wait_for_text(str(source))
        tui.send_keystroke(Keys.ESC)
        assert source.read_text() == left
        assert target.read_text() == right
    finally:
        tui.quit()


_INVALID_CASES = [
    ("false-identical", "old\n", "new\n", _lines("No differences encountered"), 0),
    ("newline-is-significant", "same", "same\n", _lines("No differences encountered"), 0),
    ("unknown-warning", "old", "new", _lines("Warning: unexpected") + _unified(), 1),
    ("unknown-stderr-warning", "old", "new",
     _lines("Warning: unexpected").rstrip("\n") + " >&2\n" + _unified(), 1),
    ("wrong-snapshot", "old", "new", _lines("Warning: missing newline at end of file /wrong")
     + _unified(), 1),
    ("terminated-input-warning", "old\n", "new\n", _warning(3) + _unified(), 1),
    ("duplicate-warning", "old", "new", _warning(3) + _warning(3) + _unified(), 1),
    ("extra-identical-metadata", "same\n", "same\n",
     _lines("No differences encountered", "extra"), 0),
    ("nul-identical-metadata", "same\n", "same\n",
     _lines("No differences encountered") + "printf '\\000extra'\n", 0),
    ("invalid-empty-origin", "", "new\n", _unified(None, "new", "2,0", "1,1"), 1),
    ("invalid-nonempty-origin", "old\n", "new\n", _unified(left_range="0,1"), 1),
    ("invalid-range-count", "old\n", "new\n", _unified(right_range="1,2"), 1),
    ("mixed-known-and-unknown", "old", "new", _warning(3)
     + _lines("unverified metadata") + _warning(4) + _unified(), 1),
    ("partial-interleaving", "old", "new", _lines("--- left", "+++ right", "@@ -1,1 +1,1 @@", "-old")
     + "printf '%s' '+new'\n" + _warning(3) + _warning(4), 1),
    ("nul-unified-metadata", "old\n", "new\n", _unified() + "printf '\\000extra'\n", 1),
]


@pytest.mark.parametrize("name,left,right,script,exit_code", _INVALID_CASES,
                         ids=[case[0] for case in _INVALID_CASES])
def test_j_rejects_unverified_native_metadata(
    ytnova_binary, tmp_path, name, left, right, script, exit_code
):
    tui, source, target, temps = _open_provider(
        ytnova_binary, tmp_path, left, right, script, exit_code
    )
    try:
        assert tui.wait_for_text("Unsupported comparison"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert not list(temps.glob("ytnova_diff_*"))
        assert source.read_text() == left
        assert target.read_text() == right
    finally:
        tui.quit()


def test_j_does_not_normalize_split_snapshot_path(ytnova_binary, tmp_path):
    tui, source, target, temps = _open_provider(
        ytnova_binary, tmp_path, "old", "new", _warning(3) + _warning(4) + _unified(),
        1, temp_name=".temps\ncontinued"
    )
    try:
        assert tui.wait_for_text("Unsupported comparison"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert not list(temps.glob("ytnova_diff_*"))
        assert source.read_text() == "old"
        assert target.read_text() == "new"
    finally:
        tui.quit()


def test_j_rejects_unterminated_warning_flood(ytnova_binary, tmp_path):
    import sys

    prefix = "Warning: missing newline at end of file "
    # Malformed metadata stays below the provider's output limit.
    code = f"import sys; sys.stdout.write({prefix!r} * {(4 * 1024 * 1024) // len(prefix)})"
    script = "exec " + shlex.quote(sys.executable) + " -c " + shlex.quote(code) + "\n"
    tui, source, target, temps = _open_provider(
        ytnova_binary, tmp_path, "old", "new", script, 1
    )
    try:
        assert tui.wait_for_text("Unsupported comparison"), "\n".join(tui.get_screen_dump())
        tui.send_keystroke(Keys.ENTER)
        assert tui.wait_for_text("J compare")
        assert not list(temps.glob("ytnova_diff_*"))
        assert source.read_text() == "old"
        assert target.read_text() == "new"
    finally:
        tui.quit()
