from pathlib import Path
import os
import subprocess
import sys
import textwrap

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


REPO_ROOT = Path(__file__).resolve().parents[1]
COMPILE_MO = REPO_ROOT / "scripts" / "compile_mo.py"
PO_FILE = REPO_ROOT / "po" / "de.po"
BINARY = REPO_ROOT / "build" / "ytnova"


def test_cli_usage_honors_user_locale_catalog(tmp_path):
    locale_dir = tmp_path / "data" / "locale" / "de" / "LC_MESSAGES"
    locale_dir.mkdir(parents=True)
    mo_file = locale_dir / "ytnova.mo"

    subprocess.run(
        [sys.executable, str(COMPILE_MO), str(PO_FILE), str(mo_file)],
        check=True,
        cwd=REPO_ROOT,
    )

    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["XDG_DATA_HOME"] = str(tmp_path / "data")
    env["LANG"] = "de_DE.UTF-8"
    env["LC_ALL"] = "de_DE.UTF-8"

    result = subprocess.run(
        [str(BINARY), "--bogus"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "Verwendung:" in result.stderr


def test_cli_option_errors_support_positional_locale_placeholders(tmp_path):
    locale_dir = tmp_path / "data" / "locale" / "de" / "LC_MESSAGES"
    locale_dir.mkdir(parents=True)
    po_file = tmp_path / "de.po"
    mo_file = locale_dir / "ytnova.mo"

    po_file.write_text(
        textwrap.dedent(
            """
            msgid ""
            msgstr ""
            "Content-Type: text/plain; charset=UTF-8\\n"

            msgid "Option %s requires an argument\\n"
            msgstr "Argument für %1$s fehlt\\n"
            """
        ).lstrip(),
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, str(COMPILE_MO), str(po_file), str(mo_file)],
        check=True,
        cwd=REPO_ROOT,
    )

    env = os.environ.copy()
    env["HOME"] = str(tmp_path / "home")
    env["XDG_DATA_HOME"] = str(tmp_path / "data")
    env["LANG"] = "de_DE.UTF-8"
    env["LC_ALL"] = "de_DE.UTF-8"

    result = subprocess.run(
        [str(BINARY), "-p"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert result.stderr == "Argument für -p fehlt\n"


def test_log_prompt_uses_german_scan_method_labels(tmp_path, ytnova_binary):
    data = tmp_path / "data"
    locale_dir = data / "locale" / "de" / "LC_MESSAGES"
    locale_dir.mkdir(parents=True)
    subprocess.run(
        [sys.executable, str(COMPILE_MO), str(PO_FILE), str(locale_dir / "ytnova.mo")],
        check=True,
    )

    tui = YtreeNovaTUI(
        executable=ytnova_binary,
        cwd=str(tmp_path),
        env_extra={"LC_ALL": "de_DE.UTF-8", "XDG_DATA_HOME": str(data)},
    )
    try:
        assert tui.send_and_wait_for_condition(
            Keys.LOG, lambda lines: any("Pfad einlesen: [Profil]" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            Keys.F2, lambda lines: any("Pfad einlesen: [Nur Wurzel]" in line for line in lines)
        )
    finally:
        tui.quit()


def test_modal_reflows_wide_characters_on_resize(tmp_path, ytnova_binary):
    data = tmp_path / "data"
    locale_dir = data / "locale" / "de" / "LC_MESSAGES"
    locale_dir.mkdir(parents=True)
    first_word = "Überprüfung"
    last_word = "Abschluss"
    message = f"{first_word} {'界' * 21} {last_word}"
    po_file = tmp_path / "test.po"
    po_file.write_text(
        'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
        'msgid "Can\'t compare: source and target are the same file."\n'
        f'msgstr "{message}"\n',
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, str(COMPILE_MO), str(po_file), str(locale_dir / "ytnova.mo")],
        check=True,
    )
    (tmp_path / "example.txt").write_text("sample", encoding="utf-8")
    (tmp_path / ".ytnova").write_text("[GLOBAL]\nFILEDIFF=diff\n", encoding="utf-8")

    tui = YtreeNovaTUI(
        executable=ytnova_binary,
        cwd=str(tmp_path),
        env_extra={"LC_ALL": "de_DE.UTF-8", "XDG_DATA_HOME": str(data)},
    )
    try:
        tui.send_keystroke(Keys.ENTER)
        tui.send_keystroke("J")
        assert tui.wait_for_content("COMPARE TARGET:")
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: any(first_word in line and last_word in line for line in lines)
        ), "\n".join(tui.get_screen_dump())
        tui.child.setwinsize(30, 56)
        tui.screen.resize(30, 56)
        assert tui.wait_for_condition(
            lambda lines: any(first_word in line and last_word not in line for line in lines)
            and any(last_word in line and first_word not in line for line in lines)
            and sum(line.count("界") for line in lines) == 21
        )
        assert tui.send_and_wait_for_condition(
            Keys.ENTER, lambda lines: not any(first_word in line for line in lines)
        )
    finally:
        tui.quit()
