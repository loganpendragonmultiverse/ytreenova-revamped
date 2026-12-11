import pytest

from tui_harness import YtreeNovaTUI
from ytnova_keys import Keys


def submit_batch(tui, pattern):
    assert tui.wait_for_text("alpha.log")
    assert tui.send_and_wait_for_condition(
        Keys.ENTER, lambda rows: any("J compare" in row for row in rows)
    )
    tui.send_keystroke(Keys.CTRL_T)
    assert tui.send_and_wait_for_condition(
        "\x12", lambda rows: any("RENAME TAGGED FILES TO:" in row for row in rows)
    )
    tui.send_keystroke(pattern + Keys.ENTER)


def start_batch(tui, pattern):
    submit_batch(tui, pattern)
    assert tui.wait_for_text("Batch rename preview")


def make_sources(root):
    for leaf in ("alpha", "beta", "gamma"):
        (root / f"{leaf}.log").write_text(leaf, encoding="utf-8")


def test_tagged_rename_preview_respects_skip_apply_and_cancel(tmp_path, ytnova_binary):
    make_sources(tmp_path)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        start_batch(tui, "@number:item-#.*")
        assert tui.wait_for_text("item-1.log")
        assert (tmp_path / "alpha.log").exists()
        assert not (tmp_path / "item-1.log").exists()
        assert tui.send_and_wait_for_condition(
            "n", lambda rows: any("item-2.log" in row for row in rows)
        )
        assert not (tmp_path / "item-2.log").exists()
        assert tui.send_and_wait_for_condition(
            "y", lambda rows: any("item-3.log" in row for row in rows)
        )
        assert tui.send_and_wait_for_condition(
            Keys.ESC, lambda rows: any("1 applied" in row for row in rows)
        )
    finally:
        tui.quit()
    assert (tmp_path / "alpha.log").read_text(encoding="utf-8") == "alpha"
    assert (tmp_path / "item-2.log").read_text(encoding="utf-8") == "beta"
    assert not (tmp_path / "beta.log").exists()
    assert (tmp_path / "gamma.log").read_text(encoding="utf-8") == "gamma"
    assert not (tmp_path / "item-3.log").exists()


def test_tagged_rename_apply_all_preserves_late_collision(tmp_path, ytnova_binary):
    make_sources(tmp_path)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        start_batch(tui, "@number:item-#.*")
        assert tui.wait_for_text("item-1.log")
        (tmp_path / "item-2.log").write_text("unrelated", encoding="utf-8")
        assert tui.send_and_wait_for_condition(
            "a", lambda rows: any("2 applied" in row and "1 failed" in row for row in rows)
        )
    finally:
        tui.quit()
    assert (tmp_path / "item-1.log").read_text(encoding="utf-8") == "alpha"
    assert (tmp_path / "item-2.log").read_text(encoding="utf-8") == "unrelated"
    assert (tmp_path / "item-3.log").read_text(encoding="utf-8") == "gamma"
    assert (tmp_path / "beta.log").read_text(encoding="utf-8") == "beta"


def test_tagged_rename_ascii_case_pattern_preserves_contents(tmp_path, ytnova_binary):
    make_sources(tmp_path)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        start_batch(tui, "@upper:*")
        assert tui.wait_for_text("ALPHA.LOG")
        assert tui.send_and_wait_for_condition(
            "a", lambda rows: any("3 applied" in row for row in rows)
        )
    finally:
        tui.quit()
    for leaf in ("alpha", "beta", "gamma"):
        assert (tmp_path / f"{leaf}.LOG".upper()).read_text(encoding="utf-8") == leaf
        assert not (tmp_path / f"{leaf}.log").exists()


@pytest.mark.parametrize(("pattern", "expected"), [
    ("@replace:a:zz", ("zzlphzz.log", "betzz.log", "gzzmmzz.log")),
    ("@replace:.log:", ("alpha", "beta", "gamma")),
    ("@keep:^[a-z]+", ("alpha", "beta", "gamma")),
    ("@remove:[ae]", ("lpha.log", "bta.log", "gmma.log")),
])
def test_tagged_rename_rules_preview_then_apply(tmp_path, ytnova_binary, pattern, expected):
    make_sources(tmp_path)
    first, *_ = expected
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        start_batch(tui, pattern)
        assert any(
            "To" in row and first in row for row in tui.get_screen_dump()
        ), "\n".join(tui.get_screen_dump())
        assert (tmp_path / "alpha.log").is_file()
        assert not (tmp_path / first).exists()
        assert tui.send_and_wait_for_condition(
            "a", lambda rows: any("3 applied" in row for row in rows)
        )
    finally:
        tui.quit()
    for name, original in zip(expected, ("alpha", "beta", "gamma")):
        assert (tmp_path / name).read_text(encoding="utf-8") == original
        assert not (tmp_path / f"{original}.log").exists()


@pytest.mark.parametrize(("pattern", "status"), [
    ("@replace::x", "Use @replace"),
    ("@keep:[", "Invalid rename expression"),
    ("@remove:Z+", "3 skipped"),
    ("@remove:^", "3 skipped"),
])
def test_tagged_rename_rejects_invalid_rules_or_skips_empty_matches(
    tmp_path, ytnova_binary, pattern, status
):
    make_sources(tmp_path)
    tui = YtreeNovaTUI(executable=ytnova_binary, cwd=str(tmp_path))
    try:
        submit_batch(tui, pattern)
        assert tui.wait_for_text(status)
    finally:
        tui.quit()
    assert sorted(path.name for path in tmp_path.iterdir() if path.is_file()) == [
        "alpha.log", "beta.log", "gamma.log",
    ]
