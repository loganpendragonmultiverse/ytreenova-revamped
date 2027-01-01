#!/usr/bin/env python3
"""Keyboard navigation for named, recoverable directory sets."""

import argparse
import curses
import os
from pathlib import Path
import subprocess

from workspace_data import Workspace


def draw(window, workspace, message, rows, pos):
    height, width = window.getmaxyx()
    window.erase()
    panel = workspace.panel
    lines = [
        f"{workspace.name}  Root {workspace.active+1}/{len(workspace.panels)}  {panel['root']}",
        f"{panel['folder']}  Filter {panel['pattern']}  {len(panel['scan'])} directories",
        "Tab roots  Enter open  b crumbs  / filter  s scan  v native  p preview  r reconcile  q quit",
        message,
    ]
    start = max(0, pos - max(1, height - 6))
    lines.extend(("> " if i == pos else "  ") + row for i, row in enumerate(rows[start:start + height], start))
    for y, line in enumerate(lines[:height - 1]):
        safe = "".join(c if c.isprintable() else "?" for c in line)
        try:
            window.addnstr(y, 0, safe, max(1, width - 1))
        except curses.error:
            break
    window.refresh()


def navigate(window, workspace):
    message = "Scan rechecks saved metadata. Preview writes only a local receipt."
    sheet = None
    mode = ""
    pos = 0
    while True:
        panel = workspace.panel
        if sheet is None:
            try:
                rows = workspace.entries()
            except OSError as error:
                rows, message = [], str(error)
            pos = rows.index(panel["selected"]) if panel["selected"] in rows else 0
        else:
            rows = sheet
        draw(window, workspace, message, rows, pos)
        key = window.getch()
        try:
            if key in (ord("q"), 27):
                if sheet is None:
                    return
                sheet, mode = None, ""
            elif key in (curses.KEY_UP, curses.KEY_DOWN):
                pos = min(max(0, pos + (1 if key == curses.KEY_DOWN else -1)), max(0, len(rows) - 1))
                if rows and sheet is None:
                    panel["selected"] = rows[pos]
            elif key in (10, 13, curses.KEY_ENTER) and rows:
                if mode == "crumb":
                    panel.update(folder=rows[pos], selected="")
                    sheet, mode = None, ""
                elif sheet is None:
                    child = workspace.folder() / rows[pos]
                    if not child.is_symlink() and child.is_dir():
                        panel.update(folder=str(Path(panel["folder"]) / child.name), selected="")
            elif sheet is None:
                if key == 9:
                    workspace.cycle()
                elif key == ord("b"):
                    sheet = workspace.crumbs()
                    mode, pos = "crumb", max(0, len(sheet) - 2)
                    message = "Choose a parent with arrows and Enter."
                elif key == ord("/"):
                    window.move(3, 0)
                    window.clrtoeol()
                    window.addstr("Filter: ")
                    curses.echo()
                    try:
                        panel["pattern"] = window.getstr(128).decode() or "*"
                    finally:
                        curses.noecho()
                elif key == ord("s"):
                    workspace.scan()
                    message = f"Refreshed {len(workspace.stale)} stale directories. " + ", ".join(workspace.stale[:3])
                elif key == ord("v"):
                    folder = workspace.folder()
                    curses.def_prog_mode()
                    curses.endwin()
                    try:
                        subprocess.run(["ytnova", "-f", panel["pattern"], str(folder)], check=False)
                    finally:
                        curses.reset_prog_mode()
                elif key == ord("p"):
                    report = workspace.preview()
                    message = f"To {report['target']} · {report['bytes']} bytes needed, {report['free']} free"
                    sheet = [f"{r['action']}  {r['name']}" for r in report["items"]]
                    pos = 0
                elif key == ord("r"):
                    sheet = [f"{status}  {name}" for name, status in workspace.reconcile()]
                    message, pos = "Review only. Matching content does not prove ownership.", 0
            if sheet is None and key not in (curses.KEY_UP, curses.KEY_DOWN):
                workspace.save()
        except (ValueError, OSError) as error:
            message = str(error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("roots", type=Path, nargs="*")
    args = parser.parse_args()
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    try:
        workspace = Workspace(base / "ytnova-workspaces", args.name, args.roots)
        try:
            curses.wrapper(navigate, workspace)
        finally:
            workspace.save()
    except (OSError, ValueError) as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        print("Checkpoint saved.")


if __name__ == "__main__":
    main()
