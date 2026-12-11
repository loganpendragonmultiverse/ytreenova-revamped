"""Same-path reload preserves both pane identities instead of restoring old rows."""
import re
import uuid

import pytest
from helpers_ui import line_marks_file_as_tagged
from test_panel_isolation import _select_tree_stats_marker
from test_terminal_frames import frame_tracer
from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def _text(tui):
    return "\n".join(tui.get_screen_dump())


def _copy(tui, filename):
    tui.send_keystroke("c")
    assert tui.wait_for_text("COPY: " + filename), _text(tui)
    tui.send_keystroke(Keys.ESC)
    assert tui.wait_for_condition(lambda screen: "COPY:" not in "\n".join(screen)), _text(tui)


def _filter(tui, pattern):
    tui.send_keystroke("F")
    assert tui.wait_for_text("FILTER:")
    tui.send_keystroke(Keys.CTRL_U + pattern + Keys.ENTER)
    assert tui.wait_for_condition(lambda screen: pattern in "\n".join(screen) and "FILTER:" not in "\n".join(screen)), _text(tui)


def _select_file(tui, filename):
    index = int(re.search(r"_(\d+)\.", filename).group(1))
    tui.send_keystroke(Keys.HOME)
    tui.send_keystroke(Keys.DOWN * index)
    _copy(tui, filename)


def _relog(tui, root, marker):
    tui.send_keystroke(Keys.LOG)
    assert tui.wait_for_text("Log Path:")
    tui.send_keystroke(Keys.CTRL_U + str(root) + Keys.ENTER)
    assert tui.wait_for_text(marker), _text(tui)


def _prepare_split(binary, root, frame_library=None, auto_refresh=0):
    root.mkdir()
    (root / ".ytnova").write_text(f"[GLOBAL]\nSMALLWINDOWSKIP=1\nANIMATION=0\nAUTO_REFRESH={auto_refresh}\n")
    for directory, suffix in (("alpha", "txt"), ("beta", "csv")):
        (root / directory).mkdir()
        for index in range(200):
            (root / directory / f"{directory}_{index:03d}.{suffix}").write_text("payload\n")
        (root / directory / "excluded.log").write_text("excluded\n")
    environment = {"YTNOVA_DEBUG_LOG_PATH": str(root.parent / "relog-debug.log")}
    options = {"env_extra": environment}
    if frame_library is not None:
        environment["LD_PRELOAD"] = str(frame_library)
        options.update(frame_token=uuid.uuid4().hex, frame_limit=2048)
    tui = YtreeNovaTUI(executable=binary, cwd=str(root), **options)
    assert tui.wait_for_text("alpha"), _text(tui)
    _select_tree_stats_marker(tui, " alpha ", keys=(Keys.DOWN,))
    tui.send_keystroke(Keys.RIGHT)
    assert tui.wait_for_text("alpha_000.txt")
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("J compare")
    _filter(tui, "*.txt")
    tui.send_keystroke("t")
    _select_file(tui, "alpha_005.txt")
    assert tui.send_and_wait_for_screen_change(Keys.F8)
    tui.send_keystroke(Keys.TAB)
    _copy(tui, "alpha_005.txt")
    tui.send_keystroke(Keys.ESC)
    assert tui.wait_for_text("dir view"), _text(tui)
    tui.send_keystroke(Keys.DOWN)
    assert tui.wait_for_condition(lambda screen: "/beta" in screen[0]), _text(tui)
    tui.send_keystroke(Keys.RIGHT)
    assert tui.wait_for_text("beta_000.csv")
    tui.send_keystroke(Keys.ENTER)
    assert tui.wait_for_text("J compare")
    _filter(tui, "*.csv")
    tui.send_keystroke("t")
    _select_file(tui, "beta_150.csv")
    tui.send_keystroke(Keys.UP * 10)
    _copy(tui, "beta_140.csv")
    tui.send_keystroke(Keys.TAB)
    _select_file(tui, "alpha_150.txt")
    tui.send_keystroke(Keys.UP * 10)
    _copy(tui, "alpha_140.txt")
    tui.send_keystroke(Keys.TAB)
    _copy(tui, "beta_140.csv")
    return tui


def _visible_files(tui, prefix):
    return tuple(re.findall(prefix + r"_\d+\.(?:txt|csv)", _text(tui)))


@pytest.mark.parametrize("active", ["left", "right"])
def test_same_path_relog_restores_both_files_filters_tags_and_viewports(ytnova_binary, tmp_path, active):
    root = tmp_path / "split-relog"
    tui = _prepare_split(ytnova_binary, root)
    try:
        if active == "left":
            tui.send_keystroke(Keys.TAB)
            _copy(tui, "alpha_140.txt")
        left_before = _visible_files(tui, "alpha")
        right_before = _visible_files(tui, "beta")
        for directory, suffix in (("alpha", "txt"), ("beta", "csv")):
            (root / directory / f"{directory}_-001.{suffix}").write_text("insert before\n")
            (root / directory / f"{directory}_130x.{suffix}").write_text("fresh visible\n")
        current, suffix = ("alpha", "txt") if active == "left" else ("beta", "csv")
        _relog(tui, root, f"{current}_130x.{suffix}")
        _copy(tui, f"{current}_140.{suffix}")
        assert _visible_files(tui, "alpha")[0] == left_before[0]
        assert _visible_files(tui, "beta")[0] == right_before[0]
        assert "*.txt" in _text(tui) and "*.csv" in _text(tui)
        assert "excluded.log" not in _text(tui)
        tui.send_keystroke(Keys.TAB)
        other, extension = ("beta", "csv") if active == "left" else ("alpha", "txt")
        _copy(tui, f"{other}_140.{extension}")
        for directory, extension in ((other, extension), (current, suffix)):
            tui.send_keystroke(Keys.HOME)
            assert tui.wait_for_text(f"{directory}_000.{extension}")
            assert any(line_marks_file_as_tagged(line, f"{directory}_000.{extension}")
                       for line in tui.get_screen_dump() if f"{directory}_000.{extension}" in line)
            tui.send_keystroke(Keys.TAB)
    finally:
        tui.quit()


def test_same_path_relog_deleted_file_has_stable_successor(ytnova_binary, tmp_path):
    root = tmp_path / "deleted-relog"
    tui = _prepare_split(ytnova_binary, root)
    try:
        (root / "beta" / "beta_140.csv").unlink()
        (root / "beta" / "beta_130x.csv").write_text("new\n")
        _relog(tui, root, "beta_130x.csv")
        _copy(tui, "beta_141.csv")
        tui.send_keystroke(Keys.TAB)
        _copy(tui, "alpha_140.txt")
    finally:
        tui.quit()


def test_relog_keeps_inactive_file_identity_in_committed_frames(ytnova_binary, tmp_path, frame_tracer):
    root = tmp_path / "frame-relog"
    tui = _prepare_split(ytnova_binary, root, frame_tracer)
    try:
        (root / "beta" / "beta_130x.csv").write_text("new\n")
        inactive_identity = _visible_files(tui, "alpha")[0]
        tui.send_keystroke(Keys.LOG)
        assert tui.wait_for_text("Log Path:")
        tui.clear_committed_frames()
        tui.send_keystroke(Keys.CTRL_U + str(root) + Keys.ENTER)
        assert tui.wait_for_text("beta_130x.csv"), _text(tui)
        observed = tui.committed_frames
        assert observed
        missing = next((frame for frame in observed if inactive_identity not in "\n".join(frame)), None)
        assert missing is None, "\n".join(missing)
        _copy(tui, "beta_140.csv")
    finally:
        tui.quit()


@pytest.mark.parametrize("active", ["left", "right"])
def test_log_prompt_cancel_restores_panes_without_topology_generation_change(ytnova_binary, tmp_path, active):
    root = tmp_path / "cancel-relog"
    tui = _prepare_split(ytnova_binary, root)
    try:
        if active == "left":
            tui.send_keystroke(Keys.TAB)
            _copy(tui, "alpha_140.txt")
        before_left = _visible_files(tui, "alpha")
        before_right = _visible_files(tui, "beta")
        tui.send_keystroke(Keys.LOG)
        assert tui.wait_for_text("Log Path:")
        tui.send_keystroke(Keys.CTRL_U + "/discarded/path" + Keys.ESC)
        assert tui.wait_for_condition(lambda screen: "Log Path:" not in "\n".join(screen)), _text(tui)
        assert _visible_files(tui, "alpha") == before_left
        assert _visible_files(tui, "beta") == before_right
        current, suffix = ("alpha", "txt") if active == "left" else ("beta", "csv")
        _copy(tui, f"{current}_140.{suffix}")
        tui.send_keystroke(Keys.TAB)
        other, suffix = ("beta", "csv") if active == "left" else ("alpha", "txt")
        _copy(tui, f"{other}_140.{suffix}")
        assert "*.txt" in _text(tui) and "*.csv" in _text(tui)
        generations = re.findall(
            r"Relog generation: topology_changed=(\d) before=(\d+) after=(\d+)",
            (root.parent / "relog-debug.log").read_text(),
        )
        assert generations and generations[-1][0] == "0"
        assert generations[-1][1] == generations[-1][2]
    finally:
        tui.quit()


@pytest.mark.parametrize("tree_side", ["left", "right"])
def test_relog_preserves_tree_focus_and_inactive_file_shape(ytnova_binary, tmp_path, tree_side):
    root = tmp_path / "mixed-relog"
    tui = _prepare_split(ytnova_binary, root)
    try:
        if tree_side == "left":
            tui.send_keystroke(Keys.TAB)
            _copy(tui, "alpha_140.txt")
        tui.send_keystroke(Keys.ESC)
        assert tui.wait_for_text("dir view"), _text(tui)
        current, suffix = ("alpha", "txt") if tree_side == "left" else ("beta", "csv")
        first = _visible_files(tui, current)[0]
        index = int(re.search(r"_(\d+)\.", first).group(1)) + 1
        marker = f"{current}_{index:03d}x.{suffix}"
        (root / current / marker).write_text("fresh\n")
        _relog(tui, root, marker)
        tui.send_keystroke("M")
        assert tui.wait_for_text("MAKE DIRECTORY"), _text(tui)
        tui.send_keystroke(Keys.ESC)
        tui.send_keystroke(Keys.TAB)
        other, suffix = ("beta", "csv") if tree_side == "left" else ("alpha", "txt")
        _copy(tui, f"{other}_140.{suffix}")
    finally:
        tui.quit()
