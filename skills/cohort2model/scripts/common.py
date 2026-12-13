"""Strict parsing and local paths shared by Cohort2Model checks."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, label, *, positive=False):
    require(type(value) in (int, float) and math.isfinite(value), f"{label} must be a finite number")
    if positive:
        require(value > 0, f"{label} must be positive")
    return value


def string(value, name):
    require(isinstance(value, str) and value.strip(), f"missing or empty {name}")
    return value.strip()


def fields(item, *names):
    require(isinstance(item, dict), "expected a JSON object")
    for name in names:
        string(item.get(name), name)


def names(items, label, *, empty=False):
    require(isinstance(items, list) and (empty or items), f"{label} must be a list of names")
    for value in items:
        require(value == string(value, label), f"whitespace in {label}")
    require(len(items) == len(set(items)), f"duplicate name or member in {label}")
    return set(items)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def unique_pairs(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, f"duplicate JSON key {key}")
        data[key] = value
    return data


def load(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        data = json.load(stream, object_pairs_hook=unique_pairs)
    canonical(data)  # reject nonstandard NaN or infinity
    return data


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def instant(value, name):
    """A timestamp with zone, or a finite offset on a documented common clock."""
    if isinstance(value, str):
        date = datetime.fromisoformat(value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else ""))
        require(date.utcoffset() is not None, f"{name} needs a timezone")
        return date.timestamp()
    return number(value, name)


def duration(end, start):
    require(isinstance(end, str) == isinstance(start, str), "mixed timestamp and offset")
    return instant(end, "end") - instant(start, "start")


def inside(root, relative):
    """Prevent accidental traversal in project manifests. This is not a sandbox."""
    root = Path(root).resolve()
    path = Path(string(relative, "relative path"))
    require(not path.anchor and path.parts and ".." not in path.parts, f"invalid path {path}")
    cursor = root
    for part in path.parts:
        cursor = cursor / part
        require(
            part.lower() != ".c2m"
            and not cursor.is_symlink()
            and not getattr(cursor, "is_junction", lambda: False)(),
            f"unsafe path {cursor.name}",
        )
    where = cursor.resolve(strict=True)
    require(where != root and where.is_relative_to(root), f"path leaves project {path}")
    return where


def snapshot(root, entries):
    """Hash files and the complete membership of declared directories."""
    root = Path(root).resolve()
    result = {}
    for entry in sorted(names(entries, "paths")):
        base = inside(root, entry)
        files = [base] if base.is_file() else sorted(base.rglob("*"))
        found = False
        for item in files:
            key = item.relative_to(root).as_posix()
            item = inside(root, key)
            if item.is_dir():
                continue
            require(item.is_file(), f"not a regular file {key}")
            require(key not in result, f"overlapping inputs {key}")
            result[key] = digest(item)
            found = True
        require(found, f"no files in {entry}")
    return result
