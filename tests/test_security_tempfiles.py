import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


TEMPFILE_SECURITY_INVARIANT = (
    "Temporary-file security invariant: production paths never reintroduce predictable "
    "temporary names or omit cleanup."
)


def _assert_invariant(condition: bool) -> None:
    assert condition, (
        f"{TEMPFILE_SECURITY_INVARIANT} Runtime execution cannot safely prove the "
        "global absence of unsafe temporary-path or cleanup regressions."
    )


def _read(relpath: str) -> str:
    return (REPO_ROOT / relpath).read_text(encoding="utf-8")


def _function(source: str, name: str) -> str:
    signature = re.search(
        rf"(?m)^[^\n]*\b{re.escape(name)}\([^;]*?\)\s*\{{", source
    )
    _assert_invariant(signature is not None)
    return source[signature.start():source.index("\n}", signature.end()) + 2]


def _production_sources() -> dict[str, str]:
    return {
        path.relative_to(REPO_ROOT).as_posix(): path.read_text(encoding="utf-8")
        for folder, extension in (("src", "*.c"), ("include", "*.h"))
        for path in (REPO_ROOT / folder).rglob(extension)
    }


def test_archive_preview_cache_uses_shared_tempfile_creator() -> None:
    src = _read("src/ui/preview_state.c")
    _assert_invariant("Path_CreateTempFile(state.cache, sizeof(state.cache)," in src)
    _assert_invariant("state = panel->preview;" in src)
    _assert_invariant("AppStateCommitPanelPreview(panel, &state)" in src)
    _assert_invariant('"ytnova_preview_"' in src)
    _assert_invariant("/tmp/ytnova_preview_XXXXXX" not in src)


def test_archive_copy_uses_shared_tempfile_creator() -> None:
    src = _read("src/cmd/copy.c")
    _assert_invariant("Path_CreateTempFile(extracted_path," in src)
    _assert_invariant('"/tmp/ytnova_copy_XXXXXX"' not in src)


def test_archive_execute_view_hex_use_shared_tempfile_creator() -> None:
    execute_src = _read("src/cmd/execute.c")
    view_src = _read("src/cmd/view.c")
    hex_src = _read("src/cmd/hex.c")

    _assert_invariant("Path_CreateTempFile(temp_path, sizeof(temp_path), \"ytnova_execute_\"" in execute_src)
    _assert_invariant("Path_CreateTempFile(temp_filename, sizeof(temp_filename), \"ytnova_view_\"" in view_src)
    _assert_invariant("Path_CreateTempFile(temp_filename, sizeof(temp_filename), \"ytnova_hex_\"" in hex_src)

    _assert_invariant("/tmp/ytnova_XXXXXX" not in execute_src)
    _assert_invariant("/tmp/ytnova_view_XXXXXX" not in view_src)
    _assert_invariant("/tmp/ytnova_hex_XXXXXX" not in hex_src)


def test_archive_tempfile_cleanup_paths_remain_present() -> None:
    execute_src = _read("src/cmd/execute.c")
    view_src = _read("src/cmd/view.c")
    hex_src = _read("src/cmd/hex.c")
    preview_src = _read("src/ui/preview_state.c")

    _assert_invariant("if (fd_tmp != -1)" in execute_src)
    _assert_invariant("temp_path[0] != '\\0'" in execute_src)
    _assert_invariant("unlink(temp_path);" in execute_src)

    _assert_invariant("if (fd != -1)" in view_src)
    _assert_invariant("if (temp_filename[0] != '\\0')" in view_src)
    _assert_invariant("unlink(temp_filename);" in view_src)

    _assert_invariant("if (fd != -1)" in hex_src)
    _assert_invariant("if (temp_filename[0] != '\\0')" in hex_src)
    _assert_invariant("unlink(temp_filename);" in hex_src)

    materialize = _function(preview_src, "PreviewMaterializeArchive")
    _assert_invariant("close(fd)" in materialize)
    _assert_invariant(materialize.count("unlink(state.cache);") == 2)
    _assert_invariant("if (result != 0)" in materialize)
    _assert_invariant("if (!AppStateCommitPanelPreview(panel, &state))" in materialize)


def test_tagged_archive_view_temp_root_avoids_fixed_tmp_template_name() -> None:
    src = _read("src/ui/tagged_view.c")
    _assert_invariant("/tmp/ytnova_view_XXXXXX" not in src)
    _assert_invariant("char (*temp_dir_template)[PATH_LENGTH]" in src)
    _assert_invariant(
        re.search(
            r"Path_BuildTempTemplate\(\*temp_dir_template,\s*"
            r"sizeof\(\*temp_dir_template\),",
            src,
        )
        is not None
    )
    _assert_invariant(
        re.search(
            r"PrepareTaggedView\(ctx,\s*s,\s*&temp_dir_template,\s*&temp_dir",
            src,
        )
        is not None
    )
    _assert_invariant('"ytnova_view_")' in src)
    _assert_invariant("*temp_dir_out = mkdtemp(*temp_dir_template);" in src)
    _assert_invariant("recursive_rmdir(temp_dir);" in src)


def test_debug_logging_requires_explicit_env_path_without_tmp_fallback() -> None:
    src = _read("include/ytnova_debug.h")
    _assert_invariant("getenv(YTNOVA_DEBUG_LOG_PATH_ENV)" in src)
    _assert_invariant("if (ytnova_debug_log_path_valid)" in src)
    _assert_invariant("fopen(ytnova_debug_log_path, \"a\")" in src)
    _assert_invariant("/tmp/ytnova_" not in src)


def test_ui_tmp_debug_keystroke_logs_not_present() -> None:
    key_engine = _read("src/ui/key_engine.c")
    ctrl_file = _read("src/ui/ctrl_file.c")
    dir_ops = _read("src/ui/dir_ops.c")
    debug_header = _read("include/ytnova_debug.h")

    _assert_invariant("/tmp/ytnova_wgetch.log" not in key_engine)
    _assert_invariant("/tmp/ytnova_debug_exit.log" not in ctrl_file)
    _assert_invariant("/tmp/ytnova_debug_switch.log" not in dir_ops)
    _assert_invariant("YTNOVA_ENABLE_KEYSTROKE_DEBUG_LOG" in debug_header)
    _assert_invariant("#define YTNOVA_ENABLE_KEYSTROKE_DEBUG_LOG 0" in debug_header)


def test_production_tempfile_creation_remains_secure_and_centralized() -> None:
    sources = _production_sources()
    raw_creators = {}
    for path, source in sources.items():
        _assert_invariant(re.search(r"\b(?:mktemp|tmpnam|tempnam)\s*\(", source) is None)
        _assert_invariant(re.search(
            r'\b(?:open|fopen|freopen|creat)\s*\(\s*"/tmp/ytnova_', source
        ) is None)
        for creator in re.findall(r"\b(?:mkstemp|mkdtemp|tmpfile)\s*\(", source):
            key = (path, creator.split("(")[0].strip())
            raw_creators[key] = raw_creators.get(key, 0) + 1
    # Existing private-directory and atomic-write owners are intentional;
    # new cache paths must use the shared creator rather than adding raw calls.
    _assert_invariant(raw_creators == {
        ("src/core/init.c", "mkstemp"): 1,
        ("src/fs/archive_write.c", "mkstemp"): 1,
        ("src/util/atomic_file.c", "mkstemp"): 1,
        ("src/util/path_utils.c", "mkstemp"): 1,
        ("src/ui/archive_transfer.c", "mkdtemp"): 1,
        ("src/ui/tagged_view.c", "mkdtemp"): 1,
    })
    creator = _function(sources["src/util/path_utils.c"], "Path_CreateTempFile")
    _assert_invariant("Path_BuildTempTemplate(dest, size, name_prefix)" in creator)
    _assert_invariant("fd = mkstemp(dest);" in creator)


def test_preview_cache_cleanup_reaches_both_panes_and_session_boundaries() -> None:
    source = _read("src/ui/preview_state.c")
    invalidate = _function(source, "Preview_InvalidatePanel")
    _assert_invariant("if (state.cache[0])" in invalidate)
    _assert_invariant("unlink(state.cache);" in invalidate)
    _assert_invariant("state.cache[0] = state.archive[0] = state.member[0]" in invalidate)
    _assert_invariant("AppStateCommitPanelPreview(panel, &state)" in invalidate)
    cleanup = _function(source, "Preview_Cleanup")
    _assert_invariant("Preview_InvalidatePanel(ctx->left);" in cleanup)
    _assert_invariant("Preview_InvalidatePanel(ctx->right);" in cleanup)
    target = _function(source, "PreviewCommitTarget")
    _assert_invariant("Preview_InvalidatePanel(panel);" in target)
    _assert_invariant("Preview_InvalidatePanel(panel);" in _function(source, "PreviewMaterializeArchive"))
    transition = _function(_read("src/ui/preview_transition.c"), "Preview_HandleAction")
    _assert_invariant("action == ACTION_REFRESH && ctx->preview_mode" in transition)
    _assert_invariant("Preview_Cleanup(ctx);" in transition)
    quit_cleanup = _function(_read("src/ui/interactions.c"), "UI_CoreQuitCleanupVolumeTree")
    _assert_invariant("Preview_Cleanup(ctx);" in quit_cleanup)
    _assert_invariant("Volume_FreeAll(ctx);" in quit_cleanup)
    _assert_invariant(quit_cleanup.index("Preview_Cleanup(ctx);") < quit_cleanup.index("Volume_FreeAll(ctx);"))


def test_comparison_snapshots_and_archive_member_use_shared_creator_and_cleanup() -> None:
    source = _read("src/ui/compare_view.c")
    read_input = _function(source, "ReadInput")
    _assert_invariant("Path_CreateTempFile(input->snapshot, sizeof(input->snapshot)," in read_input)
    _assert_invariant('"ytnova_diff_"' in read_input)
    _assert_invariant("close(snapshot_fd)" in read_input)
    release = _function(source, "FreeDocument")
    _assert_invariant(re.search(r"(?m)^#define\s+COMPARE_INPUT_COUNT\s+2\s*$", source) is not None)
    _assert_invariant("CompareInput inputs[COMPARE_INPUT_COUNT];" in source)
    _assert_invariant("i < COMPARE_INPUT_COUNT" in release)
    _assert_invariant("if (doc->inputs[i].snapshot[0])" in release)
    _assert_invariant("unlink(doc->inputs[i].snapshot);" in release)
    provider = _function(source, "RunProvider")
    _assert_invariant('Path_CreateTempFile(capture, sizeof(capture), "ytnova_diff_output_",' in provider)
    _assert_invariant("cleanup:\n  close(fd);\n  unlink(capture);" in provider)
    entry = _function(source, "CompareView_Open")
    _assert_invariant("FreeDocument(&doc);" in entry)
    member = _read("src/ui/compare_pair.c")
    prepare = _function(member, "PrepareCompareInput")
    _assert_invariant("Path_CreateTempFile(input->temporary, sizeof(input->temporary)," in prepare)
    _assert_invariant('"ytnova_compare_"' in prepare)
    _assert_invariant("close(output)" in prepare)
    release_pair = _function(member, "ReleasePreparedInputs")
    _assert_invariant("index < 2" in release_pair)
    _assert_invariant("if (inputs[index].temporary[0])" in release_pair)
    _assert_invariant("unlink(inputs[index].temporary);" in release_pair)
    pair = _function(member, "FileCompare_RunPair")
    _assert_invariant("ReleasePreparedInputs(inputs);" in pair)
