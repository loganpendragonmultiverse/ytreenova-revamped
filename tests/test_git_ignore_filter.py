import os
import shutil
import subprocess

import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="requires Git")
GIT_ENV = {"PATH": os.environ.get("PATH", os.defpath)}


def apply_filter(tui, filespec, predicate):
    assert tui.send_and_wait_for_condition(
        Keys.FILTER, lambda lines: any("FILTER:" in line for line in lines)
    )
    assert tui.send_and_wait_for_condition(
        Keys.CTRL_U + filespec + Keys.ENTER,
        lambda lines: not any("FILTER:" in line for line in lines) and predicate(lines),
    )


def test_git_filter_includes_tracked_and_negated_matches(tmp_path, ytnova_binary):
    def git(*argv):
        subprocess.run(["git", *argv], cwd=tmp_path, check=True,
                       capture_output=True)

    git("init")
    patterns = tmp_path / ".gitignore"
    patterns.write_text("*.log\n!kept.log\n", encoding="utf-8")
    ignored = tmp_path / "ignored.log"
    tracked = tmp_path / "tracked.log"
    negated = tmp_path / "kept.log"
    plain = tmp_path / "ordinary.txt"
    for item in (ignored, tracked, negated, plain):
        item.touch()
    git("add", "-f", tracked.name)

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                      env_extra=GIT_ENV, dimensions=(28, 100))
    try:
        assert tui.wait_for_text(ignored.name)
        apply_filter(
            tui, "git:*.log",
            lambda lines: all(name in "\n".join(lines)
                              for name in (tracked.name, negated.name))
            and all(name not in "\n".join(lines)
                    for name in (ignored.name, plain.name)),
        )
        apply_filter(
            tui, "*.log", lambda lines: ignored.name in "\n".join(lines)
        )
    finally:
        tui.quit()


def test_git_filter_resolves_nested_rules_in_global_list(tmp_path, ytnova_binary):
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    nested = tmp_path / "branch"
    nested.mkdir()
    (nested / ".gitignore").write_text("lost.txt\n", encoding="utf-8")
    ignored = nested / "lost.txt"
    visible = nested / "saved.txt"
    ignored.touch()
    visible.touch()

    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path),
                      env_extra=GIT_ENV, dimensions=(28, 100))
    try:
        tui.send_keystroke(Keys.EXPAND_ALL)
        assert tui.send_and_wait_for_condition(
            Keys.SHOWALL, lambda lines: ignored.name in "\n".join(lines)
        )
        apply_filter(
            tui, "git:*.txt",
            lambda lines: visible.name in "\n".join(lines)
            and ignored.name not in "\n".join(lines),
        )
    finally:
        tui.quit()
