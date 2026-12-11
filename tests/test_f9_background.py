import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _application_catalog(tmp_path, command, prompt=""):
    config = tmp_path / ".config" / "ytnova"
    config.mkdir(parents=True)
    (config / "applications.conf").write_text(
        f"test app | {prompt} | {command}\n", encoding="utf-8"
    )
    (tmp_path / "seed.txt").touch()


def _open_applications(tui):
    assert tui.send_and_wait_for_condition(
        Keys.F9, lambda lines: any("Background" in line or "background" in line for line in lines)
    )


def test_background_application_runs_without_taking_over_terminal(ytnova_binary, tmp_path):
    _application_catalog(
        tmp_path,
        """/bin/sh -c 'printf ready > started; while [ ! -e release ]; do sleep .03; done; printf "%s" "$1" > result' app {input}""",
        prompt="Literal input",
    )
    result = tmp_path / "result"
    supplied = "one 'quoted' value $(false) ; *"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("seed.txt")
        _open_applications(tui)
        assert tui.send_and_wait_for_condition(
            "B", lambda lines: any("Literal input" in line for line in lines)
        )
        assert tui.send_and_wait_for_condition(
            supplied + Keys.ENTER, lambda _lines: (tmp_path / "started").is_file()
        )
        _open_applications(tui)
        assert tui.wait_for_text("Running: test app")
        assert not result.exists()
        (tmp_path / "release").touch()
        assert tui.wait_for_text("Completed: test app")
        assert result.read_text() == supplied
    finally:
        tui.quit()


@pytest.mark.parametrize(("command", "status"), [
    ("/bin/false", "Command exited with an error"),
    ("/usr/bin/yes", "Output limit reached"),
])
def test_background_application_reports_failure(ytnova_binary, tmp_path, command, status):
    _application_catalog(tmp_path, command)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("seed.txt")
        _open_applications(tui)
        assert tui.send_and_wait_for_condition(
            "B", lambda lines: any("Background started" in line for line in lines)
        )
        _open_applications(tui)
        assert tui.wait_for_text(status)
    finally:
        tui.quit()


def test_background_rejects_shell_operators_and_keeps_default_launch(ytnova_binary, tmp_path):
    _application_catalog(tmp_path, "/bin/true; /usr/bin/touch shell-marker")
    marker = tmp_path / "shell-marker"
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        assert tui.wait_for_text("seed.txt")
        _open_applications(tui)
        assert tui.send_and_wait_for_condition(
            "B", lambda lines: any("requires a command with literal arguments" in line for line in lines)
        )
        assert not marker.exists()
        assert tui.send_and_wait_for_condition(Keys.ENTER, lambda _lines: marker.exists())
    finally:
        tui.quit()
