"""Exercise the optional directory navigator without modifying user trees."""
import importlib.util
import os
from pathlib import Path

import pytest


def navigator():
    script = Path(__file__).resolve().parents[1] / "scripts" / "workspace_data.py"
    spec = importlib.util.spec_from_file_location("nav", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_resume_marks_changes_and_preserves_positions(tmp_path):
    nav = navigator()
    left, right = tmp_path / "left", tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a").mkdir()
    (left / "a" / "inside").write_text("1")
    state = nav.Workspace(tmp_path / "private", "example", [left, right])
    state.panel.update(folder="a", pattern="*.jpg", selected="inside")
    assert not state.scan(limit=1)
    state.cycle()
    assert state.panel["folder"] == "." and state.panel["pattern"] == "*"
    state.save()
    restored = nav.Workspace(tmp_path / "private", "example", [])
    restored.cycle()
    assert restored.panel["pattern"] == "*.jpg"
    assert restored.panel["selected"] == "inside"
    assert restored.scan()
    (left / "a" / "new").write_text("new")
    assert restored.scan()
    assert "a" in restored.stale
    assert restored.panel["scan"]["a"]["count"] == 2
    assert restored.crumbs() == [".", "a"]
    left.rename(tmp_path / "old")
    left.mkdir()
    with pytest.raises(OSError):
        restored.scan()


def test_review_only_records_eligible_copies(tmp_path):
    nav = navigator()
    left, right = tmp_path / "left", tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a").write_bytes(b"abc")
    (left / "b").write_bytes(b"xyz")
    (right / "b").write_bytes(b"old")
    (left / "c").symlink_to(left / "a")
    state = nav.Workspace(tmp_path / "private", "copy", [left, right])
    assert nav.REVIEW_MATCH != nav.KEEP_CHANGED
    report = state.preview()
    assert report["bytes"] == 3 and report["free"] > 0
    assert [row["action"] for row in report["items"]] == ["copy", "conflict", nav.SKIP_LINK]
    assert not (right / "a").exists()
    assert (right / "b").read_bytes() == b"old"
    assert os.stat(state.receipt).st_mode & 0o777 == 0o600
    (right / "a").write_bytes(b"abc")
    assert state.reconcile() == [("a", nav.REVIEW_MATCH)]
    (right / "a").write_bytes(b"def")
    assert state.reconcile() == [("a", nav.KEEP_CHANGED)]
    assert (right / "a").read_bytes() == b"def"


def test_workspace_keys_restore_active_root(tmp_path):
    import sys
    import pexpect

    script = Path(__file__).resolve().parents[1] / "scripts" / "workspace.py"
    first = tmp_path / "left"
    second = tmp_path / "right"
    first.mkdir()
    second.mkdir()
    (first / "AlphaSource").touch()
    (second / "BravoTarget").touch()
    env = dict(os.environ, TERM="xterm", XDG_STATE_HOME=str(tmp_path / "state"))
    app = pexpect.spawn(sys.executable, [str(script), "keys", str(first), str(second)],
                        env=env, encoding="utf-8", timeout=10)
    try:
        app.expect("AlphaSource")
        app.send("\t")
        app.expect("BravoTarget")
        app.send("q")
        app.expect(pexpect.EOF)
    finally:
        app.close(force=True)
    assert app.exitstatus == 0
    state = navigator().Workspace(tmp_path / "state" / "ytnova-workspaces", "keys", [])
    assert state.panel["root"] == str(second)
