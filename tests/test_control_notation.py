"""Visible Control notation follows the same modifier spelling across views."""

import pytest
from helpers_ui import footer_lines
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


@pytest.mark.parametrize("mode,token", [("directory", "Ctrl+T"), ("file", "Ctrl+C"), ("preview", "Ctrl+C")])
def test_visible_control_keys_use_explicit_modifier(ytnova_binary, tmp_path, mode, token):
    root = tmp_path / mode
    root.mkdir()
    (root / "alpha.txt").write_text("alpha\n", encoding="utf-8")
    tui = YtreeNovaTUI(ytnova_binary, cwd=str(root), dimensions=(40, 240))
    try:
        assert tui.wait_for_content("alpha.txt", timeout=2.0)
        if mode != "directory":
            assert tui.send_and_wait_for_screen_change(Keys.ENTER, timeout=2.0)
        if mode == "preview":
            assert tui.send_and_wait_for_screen_change(Keys.F7, timeout=2.0)
        footer = "\n".join(footer_lines(tui))
        assert token in footer, footer
    finally:
        tui.quit()


@pytest.fixture
def control_notation_driver(tmp_path):
    import subprocess
    output = tmp_path / "control_notation_driver"
    subprocess.run([
        "cc", "-std=c99", "-D_GNU_SOURCE", "-DWITH_UTF8",
        "-ffunction-sections", "-fdata-sections", "-Iinclude",
        "tests/control_notation_driver.c", "src/ui/display_utils.c",
        "src/ui/key_engine.c", "-Wl,--gc-sections", "-lncursesw",
        "-o", str(output),
    ], check=True)
    return output


@pytest.mark.parametrize("layout,label,primary,secondary,expected", [
    ("alternate", "Copy", "C", "^c", "Copy/Ctrl+C"),
    ("control", "Search", "^s", "-", "Ctrl+S Search"),
    ("prefix", "archive", "Z", "C-z", "Z/Ctrl+Z archive"),
    ("prefix", "redraw", "Ctrl-l", "-", "Ctrl+L redraw"),
    ("mnemonic", "Ändern", "^a", "-", "Ctrl+A Ändern"),
    ("label-first", "redraw", "^L", "-", "redraw Ctrl+L"),
    ("prefix", "literal", "^", "-", "^ literal"),
    ("prefix", "redraw", "ctrl+l", "-", "Ctrl+L redraw"),
    ("prefix", "Copy", "~c", "-", "Ctrl+C Copy"),
    ("prefix", "C- literal ^ label", "F1", "-", "F1 C- literal ^ label"),
    ("prefix", "literal", "Ctrl+Home", "-", "Ctrl+Home literal"),
    ("alternate", "ÄCopy", "C", "^c", "ÄCopy/Ctrl+C"),
    ("mnemonic", "ÄCopy", "C", "-", "ÄCopy"),
    ("prefix", "ÄCopy", "C", "-", "ÄCopy"),
    ("alternate", "界Copy", "C", "^c", "界Copy/Ctrl+C"),
    ("alternate", "e\u0301Copy", "C", "^c", "e\u0301Copy/Ctrl+C"),
    ("mnemonic", "C\u0301", "C", "-", "C\u0301"),
    ("prefix", "c\u0301", "C", "-", "C\u0301"),
    ("alternate", "c\u0301", "C", "^c", "C\u0301/Ctrl+C"),
    ("mnemonic", "C\u0301opy", "C", "-", "C\u0301opy"),
    ("alternate", "C\u0301opy", "C", "^c", "C\u0301opy/Ctrl+C"),
])
def test_control_format_measure_and_render_agree(control_notation_driver, layout, label, primary, secondary, expected):
    import subprocess
    from wcwidth import wcswidth
    result = subprocess.run([str(control_notation_driver), str(layout), label, primary, secondary],
                            check=True, text=True, capture_output=True)
    formatted, rendered, widths, short, attributes = result.stdout.splitlines()
    assert formatted == rendered == expected
    assert tuple(map(int, widths.split())) == (wcswidth(expected), wcswidth(expected))
    assert short.encode("utf-8") == expected.encode("utf-8")[:3]
    if "Ctrl+" in expected:
        start = expected.index("Ctrl+")
        column = wcswidth(expected[:start])
        assert attributes[column:column + len("Ctrl+X")] == "1" * len("Ctrl+X")
        if start and expected[start - 1] in "/ ":
            assert attributes[column - 1] == "0"
