#!/usr/bin/env python3
"""Opt-in workspace navigator. Only private metadata is written by this tool."""

import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


def atomic(path, data):
    """An interrupted write must leave the previous complete snapshot readable."""
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as f:
        try:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def identity(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise OSError("Directory unavailable or replaced by a link")
    return [info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns]


def digest(path):
    # Never open a FIFO or follow a leaf link substituted during a review.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise OSError("Not a regular file")
        value = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
        if before.st_ctime_ns != os.fstat(fd).st_ctime_ns:
            raise OSError("Changed during review")
        return value.hexdigest()


def directory(panel, relative):
    root = Path(panel["root"])
    if identity(root)[:2] != panel["volume"]:
        raise OSError("Root identity changed. Check the mounted drive.")
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise OSError("Invalid workspace path")
    for name in Path(relative).parts:
        root /= name
        identity(root)
    return root


SKIP_LINK = "skip link"
REVIEW_MATCH = "matching copy; review manually"
KEEP_CHANGED = "changed or unavailable; keep"


class Workspace:
    def __init__(self, base, name, roots):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
            raise ValueError("Use letters, numbers, hyphens and underscores for set names")
        base.mkdir(mode=0o700, parents=True, exist_ok=True)
        if base.is_symlink() or base.stat().st_uid != os.getuid() or base.stat().st_mode & 0o077:
            raise OSError("Workspace storage must be private to this account")
        self.name = name
        self.file = base / (name + ".json")
        self.receipt = base / (name + ".review.json")
        self.stale = []
        if self.file.exists():
            state = json.loads(self.file.read_text())
            self.panels = state["panels"]
            self.active = state["active"]
            if roots and [str(r.resolve()) for r in roots] != [p["root"] for p in self.panels]:
                raise ValueError("Set already exists. Use another set name.")
        else:
            if not roots:
                raise ValueError("Specify at least one root for a new set")
            self.active = 0
            self.panels = []
            for path in roots:
                root = path.resolve(strict=True)
                self.panels.append(dict(root=str(root), volume=identity(root)[:2],
                                        pattern="*", selected="", folder=".", scan={}))
            self.save()

    @property
    def panel(self):
        return self.panels[self.active]

    def save(self):
        atomic(self.file, dict(active=self.active, panels=self.panels))

    def cycle(self):
        self.active = (self.active + 1) % len(self.panels)

    def crumbs(self):
        relative = Path(self.panel["folder"])
        return [str(p) for p in reversed(relative.parents)] + [str(relative)]

    def folder(self):
        return directory(self.panel, self.panel["folder"])

    def entries(self):
        names = []
        for path in self.folder().iterdir():
            if (not path.is_symlink() and path.is_dir()) or fnmatch.fnmatchcase(path.name, self.panel["pattern"]):
                names.append(path.name)
        return sorted(names)

    def scan(self, limit=None):
        """Resume from validated subtrees, discarding detached branches at completion."""
        scan = self.panel["scan"]
        todo = ["."]
        visited = set()
        changed = 0
        self.stale = []
        while todo:
            relative = todo.pop()
            path = directory(self.panel, relative)
            visited.add(relative)
            info = identity(path)
            previous = scan.get(relative)
            if not previous or info != previous["identity"]:
                if previous:
                    self.stale.append(relative)
                children = []
                count = 0
                with os.scandir(path) as stream:
                    for entry in stream:
                        count += 1
                        if entry.is_dir(follow_symlinks=False):
                            children.append(str(Path(relative) / entry.name))
                if identity(path) != info:
                    raise OSError("Directory changed during scan. Resume to recheck.")
                scan[relative] = dict(identity=info, count=count, children=children)
                changed += 1
                if changed % 64 == 0:
                    self.save()
            todo.extend(scan[relative]["children"])
            if limit and changed >= limit and todo:
                self.save()
                return False
        self.panel["scan"] = {key: scan[key] for key in visited}
        self.save()
        return True

    def preview(self):
        source = self.folder()
        target_index = (self.active + 1) % len(self.panels)
        other = self.panels[target_index]
        target = directory(other, other["folder"])
        if source.samefile(target):
            raise ValueError("Choose two different directories for review")
        disk = os.statvfs(target)
        report = dict(source=str(source), target=str(target), items=[], bytes=0,
                      free=disk.f_bavail * disk.f_frsize)
        for name in self.entries():
            origin, dest = source / name, target / name
            item = dict(name=name)
            try:
                info = origin.lstat()
                if stat.S_ISLNK(info.st_mode):
                    item["action"] = SKIP_LINK
                elif not stat.S_ISREG(info.st_mode):
                    item["action"] = "skip non-file"
                elif os.path.lexists(dest):
                    item["action"] = "conflict"
                else:
                    value = digest(origin)
                    item.update(action="copy", sha256=value, size=info.st_size)
                    report["bytes"] += info.st_size
            except OSError:
                item["action"] = "skip unavailable"
            report["items"].append(item)
        atomic(self.receipt, report)
        return report

    def reconcile(self):
        data = json.loads(self.receipt.read_text())
        other = self.panels[(self.active + 1) % len(self.panels)]
        source, target = self.folder(), directory(other, other["folder"])
        if (str(source), str(target)) != (data["source"], data["target"]):
            raise ValueError("Return to the reviewed source and destination first")
        rows = []
        for item in data["items"]:
            name = item["name"]
            if item["action"] != "copy" or Path(name).name != name or name == "..":
                continue
            try:
                same = digest(source / name) == item["sha256"] == digest(target / name)
            except OSError:
                same = False
            rows.append((name, REVIEW_MATCH if same else KEEP_CHANGED))
        return rows
