"""Check stacked modal presentation on a real off-screen curses terminal."""

import os
import shlex
import subprocess


def test_shadow_clips_and_restores_underlay(tmp_path):
    driver = tmp_path / "modal"
    subprocess.run([
        *shlex.split(os.environ.get("CC", "cc")), "-std=c99", "-D_GNU_SOURCE",
        "-ffunction-sections", "-fdata-sections", "-Iinclude",
        "tests/modal_shadow_driver.c", "src/ui/dialog.c",
        "-Wl,--gc-sections", "-lncursesw", "-o", str(driver),
    ], check=True)
    subprocess.run([str(driver)], check=True, capture_output=True)
