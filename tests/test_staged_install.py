"""The real install/uninstall recipe owns only its staged asset manifest."""
import gettext
import gzip
import os
from pathlib import Path
import shutil
import stat
import subprocess

import pytest


@pytest.fixture
def staged_package(tmp_path):
    repository = Path.cwd()
    project = tmp_path / "project"
    project.mkdir()
    shutil.copy2(repository / "Makefile", project / "Makefile")
    shutil.copytree(repository / "etc", project / "etc")
    shutil.copytree(repository / "po", project / "po")
    (project / "scripts").mkdir()
    for name in ("generate_help_assets.py", "compile_mo.py"):
        shutil.copy2(repository / "scripts" / name, project / "scripts" / name)
    (project / "src" / "core").mkdir(parents=True)
    (project / "src" / "cmd").mkdir()
    shutil.copy2(repository / "src/cmd/commands.c", project / "src/cmd/commands.c")
    (project / "build").mkdir()
    binary = project / "build" / "ytnova"
    binary.write_text("#!/bin/sh\nprintf '%s\\n' fixture-ytnova\n")
    binary.chmod(0o755)
    prefix = tmp_path / "nominal-prefix"
    stage = tmp_path / "stage"
    home = tmp_path / "home"
    home.mkdir()
    environment = os.environ.copy()
    environment.pop("SUDO_USER", None)
    environment["HOME"] = str(home)
    # The command table is generator data here; this recipe fixture supplies
    # its own executable and does not compile a partial application.
    args = ["make", "SRCS=", f"DESTDIR={stage}", f"PREFIX={prefix}"]

    def run(target, *, extra_env=None, check=True):
        invocation_env = {**environment, **(extra_env or {})}
        result = subprocess.run([*args, target], cwd=project, env=invocation_env,
                                capture_output=True, text=True)
        if check:
            assert result.returncode == 0, result.stdout + result.stderr
        return result

    run("install")
    installed = stage / prefix.relative_to(prefix.anchor)
    return project, prefix, installed, run


def test_staged_install_contains_complete_runtime_assets(staged_package):
    project, _prefix, installed, _run = staged_package
    expected = {
        Path("bin/ytnova"), Path("share/man/man1/ytnova.1.gz"),
        Path("share/ytnova/ytnova.commands"),
        Path("share/ytnova/ytnova.applications"),
        Path("share/ytnova/ytnova.themes"),
    }
    expected.update(Path("share/ytnova/commands") / path.name
                    for path in (project / "etc" / "commands").glob("*.conf"))
    expected.update(Path("share/locale") / path.stem / "LC_MESSAGES/ytnova.mo"
                    for path in (project / "po").glob("*.po"))
    actual = {path.relative_to(installed) for path in installed.rglob("*")
              if path.is_file()}
    assert actual == expected
    for relative in expected:
        mode = stat.S_IMODE((installed / relative).stat().st_mode)
        assert mode == (0o755 if relative == Path("bin/ytnova") else 0o644)
    assert (installed / "bin/ytnova").read_bytes() == (project / "build/ytnova").read_bytes()
    assert subprocess.check_output([str(installed / "bin/ytnova")]) == subprocess.check_output([str(project / "build/ytnova")])
    assert gzip.decompress((installed / "share/man/man1/ytnova.1.gz").read_bytes()) == (project / "build/ytnova.1").read_bytes()
    for name in ("ytnova.commands", "ytnova.applications", "ytnova.themes"):
        assert (installed / "share/ytnova" / name).read_bytes() == (project / "etc" / name).read_bytes()
    for preset in (project / "etc/commands").glob("*.conf"):
        assert (installed / "share/ytnova/commands" / preset.name).read_bytes() == preset.read_bytes()
    for catalog in (installed / "share/locale").glob("*/LC_MESSAGES/ytnova.mo"):
        with catalog.open("rb") as source:
            assert gettext.GNUTranslations(source).info()


def test_staged_uninstall_removes_its_translation_catalogs(staged_package):
    _project, _prefix, installed, run = staged_package
    catalogs = list((installed / "share/locale").rglob("ytnova.mo"))
    assert catalogs
    run("uninstall")
    assert all(not path.exists() for path in catalogs)
    assert not list(installed.rglob("ytnova*"))


def test_staged_uninstall_preserves_foreign_assets(staged_package):
    _project, _prefix, installed, run = staged_package
    foreign = [installed / "share/ytnova/commands/site-local.conf",
               installed / "share/locale/de/LC_MESSAGES/other-package.mo"]
    for path in foreign:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"unrelated-package-data")
    run("uninstall")
    assert all(path.read_bytes() == b"unrelated-package-data" for path in foreign)


def test_staged_uninstall_never_removes_unstaged_directories(staged_package):
    _project, prefix, _installed, run = staged_package
    unstaged = [prefix, prefix / "share", prefix / "share/man", prefix / "bin"]
    for path in unstaged:
        path.mkdir(parents=True, exist_ok=True)
    run("uninstall")
    assert all(path.is_dir() for path in unstaged)


@pytest.mark.parametrize("asset", ["preset", "catalog"])
def test_staged_uninstall_reports_owned_file_removal_failure(
    staged_package, tmp_path, asset
):
    project, _prefix, installed, run = staged_package
    presets = sorted((project / "etc/commands").glob("*.conf"))
    target = (installed / "share/ytnova/commands" / presets[0].name if asset == "preset"
              else installed / "share/locale/de/LC_MESSAGES/ytnova.mo")
    remaining_presets = [installed / "share/ytnova/commands" / path.name
                         for path in presets[1:]]
    theme = installed / "share/ytnova/ytnova.themes"
    assert target.is_file()
    tools = tmp_path / "tools"
    tools.mkdir()
    failing_rm = tools / "rm"
    failing_rm.write_text(
        '#!/bin/sh\n'
        'for argument do\n'
        '  if [ "$argument" = "$FAIL_RM_PATH" ]; then exit 73; fi\n'
        'done\n'
        'exec "$REAL_RM" "$@"\n'
    )
    failing_rm.chmod(0o755)
    result = run("uninstall", check=False, extra_env={
        "PATH": str(tools) + os.pathsep + os.environ["PATH"],
        "FAIL_RM_PATH": str(target),
        "REAL_RM": shutil.which("rm"),
    })
    assert result.returncode != 0, result.stdout + result.stderr
    assert target.is_file()
    if asset == "preset":
        assert remaining_presets
        assert all(path.is_file() for path in remaining_presets)
        assert theme.is_file()
