import shlex

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize(
    ("enabled", "helper", "key", "expected"),
    [(True, "vim", "e", b"set background=dark"),
     (True, "less", "v", b"\x1b[38;5;"),
     (False, "less", "v", b"unchanged"),
     (True, "custom-viewer", "v", b"unchanged")],
)
def test_helper_theme_applies_to_matching_launch_only(
    tmp_path, ytnova_binary, enabled, helper, key, expected
):
    root = tmp_path / "root"
    root.mkdir()
    target = root / "payload.txt"
    target.write_text("payload", encoding="utf-8")
    report = tmp_path / "invocation"
    executable = tmp_path / helper
    executable.write_text(
        "#!/bin/sh\n"
        "printf '%s\\n' \"$@\" \"$(/usr/bin/printenv LESS_TERMCAP_so || printf unchanged)\" > "
        + shlex.quote(str(report))
        + "\n",
        encoding="utf-8",
    )
    executable.chmod(0o700)
    profile = tmp_path / "profile"
    profile.write_text(
        "[GLOBAL]\nTHEME=bash-black\n"
        f"HELPER_THEME={int(enabled)}\nEDITOR={executable}\nPAGER={executable}\n",
        encoding="utf-8",
    )
    tui = YtreeNovaTUI(ytnova_binary, str(root), args=["-p", str(profile)])
    try:
        assert tui.wait_for_text(target.name)
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any("J compare" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(key, lambda _lines: report.is_file())
    finally:
        tui.quit()

    invocation = report.read_bytes()
    assert expected in invocation
    assert str(target).encode() in invocation
