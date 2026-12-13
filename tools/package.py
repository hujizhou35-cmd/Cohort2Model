"""Build the three release assets from an explicit set of source files."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "cohort2model"
VERSION = "1.0.0"
SKILL = ROOT / "skills" / NAME
SKILL_FILES = [
    "LICENSE",
    "SKILL.md",
    "agents/openai.yaml",
    *[
        f"references/{n}.md"
        for n in (
            "cohort",
            "collaboration",
            "modalities",
            "evidence",
            "controls",
            "compute",
            "verification",
        )
    ],
    *[
        f"scripts/{n}.py"
        for n in ("c2m", "capacity", "common", "inspect_data", "ledger", "supervisor", "verify")
    ],
]
PLUGIN_FILES = [
    "LICENSE",
    ".claude-plugin/icon.png",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
]


def check(ok, why):
    if not ok:
        raise ValueError(why)


def payload():
    actual = {
        p.relative_to(SKILL).as_posix()
        for p in SKILL.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"
    }
    check(actual == set(SKILL_FILES), f"update the Skill file list {actual ^ set(SKILL_FILES)}")
    for file in PLUGIN_FILES:
        if file.endswith("plugin.json"):
            info = json.loads((ROOT / file).read_text(encoding="utf-8"))
            check(info["version"] == VERSION and info["name"] == NAME, file)
    check(f'version: "{VERSION}"' in (SKILL / "SKILL.md").read_text(encoding="utf-8"), "Skill version")
    check((SKILL / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes(), "license mismatch")
    for p in [*(SKILL / f for f in SKILL_FILES), *(ROOT / f for f in PLUGIN_FILES)]:
        check(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT), f"unsafe entry {p}")
    return {name: (SKILL / name).read_bytes() for name in SKILL_FILES}


def write_zip(path, mapping):
    with ZipFile(path, "w") as out:
        for name, data in sorted(mapping.items()):
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            out.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def verify_zip(path, expected):
    with ZipFile(path) as archive:
        names = archive.namelist()
        check(archive.testzip() is None and len(names) == len(set(names)), "bad archive")
        check(set(names) == set(expected), f"entry list changed in {path.name}")
        for entry in names:
            p = PurePosixPath(entry)
            check(
                not p.is_absolute() and ".." not in p.parts and "\\" not in entry and ":" not in entry,
                f"unsafe ZIP path {entry}",
            )
            check(archive.read(entry) == expected[entry], f"payload mismatch {entry}")


def build(out, *, verify_only=False):
    shared = payload()
    standalone = {f"{NAME}/{n}": data for n, data in shared.items()}
    plugin = {f"skills/{n}": data for n, data in standalone.items()}
    plugin.update({n: (ROOT / n).read_bytes() for n in PLUGIN_FILES})
    plugin["README.md"] = (ROOT / "PLUGIN.md").read_bytes()
    full = out / f"{NAME}-v{VERSION}.skill"
    bundle = out / f"{NAME}-plugin-v{VERSION}.zip"
    preview = out / "SKILL.md"
    if not verify_only:
        out.mkdir(parents=True, exist_ok=True)
        for path in (full, bundle, preview):
            check(
                not path.is_symlink() and path.resolve().parent == out.resolve(), f"bad destination {path}"
            )
        write_zip(full, standalone)
        write_zip(bundle, plugin)
        preview.write_bytes(shared["SKILL.md"])
    verify_zip(full, standalone)
    verify_zip(bundle, plugin)
    check(preview.read_bytes() == shared["SKILL.md"], "preview mismatch")
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [full, bundle, preview]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build(args.out, verify_only=args.verify_only), indent=2))
