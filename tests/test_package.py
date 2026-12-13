"""Check the actual attachments and the examples shipped inside the Skill."""

import json
import re
import subprocess
import sys
from zipfile import ZipFile

import pytest

from tools.package import SKILL, VERSION, build


def test_two_installs_and_preview(tmp_path):
    hashes = build(tmp_path / "dist")
    assert hashes == build(tmp_path / "second")
    assert hashes == build(tmp_path / "dist", verify_only=True)
    assert len(hashes) == 3
    preview = (tmp_path / "dist/SKILL.md").read_bytes()
    runs = []
    for archive, prefix in [("skill", "cohort2model"), ("zip", "skills/cohort2model")]:
        base = tmp_path / archive
        with ZipFile(next((tmp_path / "dist").glob(f"*.{archive}"))) as bundle:
            bundle.extractall(base)
        skill = base / prefix
        assert (skill / "SKILL.md").read_bytes() == preview
        script = skill / "scripts/c2m.py"
        response = subprocess.run(
            [sys.executable, str(script), "--version"], cwd=base, check=True, capture_output=True, text=True
        )
        assert response.stdout.strip() == f"Cohort2Model {VERSION}"
        examples = json_examples(skill / "references/verification.md")
        assert len(examples) == 2
        for name, data in zip(["fold.json", "trace.json"], examples):
            (base / name).write_text(json.dumps(data), encoding="utf-8")
        response = subprocess.run(
            [sys.executable, str(script), "audit", "fold.json", "trace.json"],
            cwd=base,
            check=True,
            capture_output=True,
            text=True,
        )
        runs.append(json.loads(response.stdout))
    assert runs[0] == runs[1]
    assert runs[0]["recalculated"]["brier"] == pytest.approx(0.07625)


def json_examples(path):
    return [
        json.loads(text)
        for text in re.findall(r"```json\n(.*?)\n```", path.read_text(encoding="utf-8"), re.S)
    ]


def test_examples_and_relative_links():
    from capacity import estimate
    from ledger import jobs_for, scope_valid

    for path in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
        for link in re.findall(r"\]\(([^)#]+)", path.read_text(encoding="utf-8")):
            if "://" not in link:
                target = (path.parent / link).resolve()
                assert target.is_relative_to(SKILL) and target.is_file()
    scope, design, review = json_examples(SKILL / "references/controls.md")
    scope_valid(scope)
    assert set(jobs_for(review, set(design["models"]), review["code"])) == {"probe", "fit"}
    assert estimate(json_examples(SKILL / "references/compute.md")[0])["fits"] == 12
