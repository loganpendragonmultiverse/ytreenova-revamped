"""Action key spans are literal, bounded and scoped before help wrapping."""

import os
import shlex
import subprocess

import pytest


@pytest.fixture
def help_key_driver(tmp_path):
    output = tmp_path / "help-key-slots"
    subprocess.run([
        *shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
        "-DWITH_UTF8", "-ffunction-sections", "-fdata-sections", "-Iinclude",
        "tests/help_key_slots_driver.c", "src/cmd/commands.c",
        "src/ui/display_utils.c", "src/ui/key_engine.c", "-Wl,--gc-sections",
        "-lncursesw", "-o", str(output),
    ], check=True)
    return output


def render(driver, context, action, shown, available, source):
    result = subprocess.run([
        str(driver), context, action, shown, str(int(available)), source,
    ], check=True, text=True, capture_output=True)
    text, counts, *spans = result.stdout.splitlines()
    return text, tuple(map(int, counts.split())), [tuple(map(int, span.split())) for span in spans]


@pytest.mark.parametrize("shown,expected", [
    ("B", "B"), ("^C", "Ctrl+C"), ("`", "`"),
    ("[B](topic:x)", "[B](topic:x)"),
    ("{key:file:X}", "{key:file:X}"), ("Ä", "Ä"),
])
def test_shown_key_is_inserted_once_as_literal_code(help_key_driver, shown, expected):
    text, counts, spans = render(
        help_key_driver, "file", "ACTION_CMD_C", shown, True,
        "`{key:file:ACTION_CMD_C}`: [payload](topic:copy-move-targets)",
    )
    assert text.startswith(expected + ":")
    assert counts == (2, 1, 0, 0)
    assert spans[0][:2] == (0, len(expected.encode("utf-8")))


@pytest.mark.parametrize("context,action,key", [
    ("file", "ACTION_CMD_C", "C"),
    ("dir", "ACTION_CMD_M", "M"),
    ("archive_file", "ACTION_CMD_Y", "Y"),
])
def test_foreign_context_uses_its_own_model_defaults(help_key_driver, context, action, key):
    invoking = "file" if context != "file" else "dir"
    text, counts, _ = render(
        help_key_driver, invoking, action, "B", True,
        "`{key:" + context + ":" + action + "}`: payload",
    )
    assert text.startswith(key + ":")
    assert counts[2:] == (0, 1)


def test_unavailable_secondary_does_not_change_primary_binding(help_key_driver):
    _, secondary, _ = render(
        help_key_driver, "file", "ACTION_CMD_TAGGED_M", "", False,
        "`{key:file:ACTION_CMD_TAGGED_M}`: payload",
    )
    text, primary, _ = render(
        help_key_driver, "file", "ACTION_CMD_M", "M", True,
        "`{key:file:ACTION_CMD_M}`: payload",
    )
    assert secondary[2] == 1
    assert primary[2] == 0
    assert text.startswith("M:")


def test_shared_topic_without_captured_bindings_keeps_its_common_default(help_key_driver):
    text, counts, _ = render(
        help_key_driver, "", "", "", False,
        "`{key:inherit:ACTION_LIST_JUMP}`",
    )
    assert text == "/"
    assert counts[3] == 1
