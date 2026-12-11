"""Authored key slots name validated command contexts and actions."""

import pytest
from test_help_generator import helpgen


def parse_slot_body(body):
    source = (
        "## topic:file\n\n```ytnova-help-meta\n"
        "title: File Help\ncontexts: main.file\n```\n\n"
        "### Contextual F1\n\n" + body
    )
    return helpgen.parse_help_source(source, require_help_strip=False)


@pytest.mark.parametrize("body", [
    "`{key:bogus:ACTION_CMD_C}`",
    "`{key:inherit:ACTION_CMD_M}`",
    "`{key:file:ACTION_NOT_REAL}`",
    "`{key:file:ACTION_CMD_G}`",
    "`{key:file:ACTION_CMD_C`",
    "{key:file:ACTION_CMD_C}",
    "`{key:file:ACTION_CMD_C}` and `{key:dir:ACTION_CMD_C}`",
    " ".join(["`{key:file:ACTION_CMD_C}`"] * 65),
])
def test_invalid_authored_key_slots_are_rejected(body):
    with pytest.raises(helpgen.HelpSourceError):
        parse_slot_body(body)


@pytest.mark.parametrize("context", ["dir", "file", "archive_dir", "archive_file", "inherit"])
def test_supported_context_action_slot_is_preserved(context):
    slot = "{key:" + context + ":ACTION_CMD_C}"
    topics = parse_slot_body("`" + slot + "`: action")
    assert slot in topics[0].contextual_f1


def test_localized_help_cannot_change_action_key_ownership():
    canonical = parse_slot_body("`{key:file:ACTION_CMD_C}`: copy")
    translated = parse_slot_body("`{key:file:ACTION_CMD_M}`: kopieren")
    with pytest.raises(helpgen.HelpSourceError, match="key slots"):
        helpgen.validate_locale_topic_projection(canonical, translated, locale_id="de")
