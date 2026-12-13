"""Verify generated examples and export a public, path-free summary. Use only with these fixtures."""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/cohort2model/scripts"))
sys.path.insert(0, str(ROOT / "examples"))

from common import fingerprint, load, require, snapshot  # noqa: E402
from fixtures import CASES, SEED  # noqa: E402
from verify import audit, metrics  # noqa: E402


def verify_studies(base):
    reports = []
    for i, case in enumerate(CASES):
        folder = base / case / "results"
        raw = base / case / "raw"
        summary = load(folder / "summary.json")
        require(
            summary["case"] == case
            and summary["synthetic"] is True
            and summary["seed"] == SEED + i
            and summary["n"] == 120
            and not summary["failures"],
            case,
        )
        inputs = snapshot(raw, [p.name for p in raw.iterdir()])
        require(inputs == load(folder / "inputs.json"), f"{case} inputs changed")
        comparisons = {}
        for method, result in summary["models"].items():
            src = folder / method
            plan, trace = load(src / "fold.json"), load(src / "trace.json")
            predictions = load(src / "predictions.json")
            require(trace["predictions"] == predictions, "saved predictions changed")
            recalculated = metrics(plan["task"], predictions)
            require(
                recalculated == result["recalculated"] == audit(plan, trace)["recalculated"],
                "metric verification failed",
            )
            require(
                result["train"] == len(plan["train"]) and result["evaluate"] == len(plan["evaluate"]),
                "membership size changed",
            )
            comparisons[method] = dict(
                train=result["train"],
                evaluation=result["evaluate"],
                train_events=result.get("train_events"),
                metrics=recalculated,
                stages=result["checked_stages"],
                membership_sha256=fingerprint([plan["train"], plan["evaluate"]]),
                predictions_sha256=fingerprint(predictions),
            )
        if case in ("fusion", "imaging"):
            paired = [
                item["membership_sha256"] for name, item in comparisons.items() if name != "table_all"
            ]
            require(len(paired) == 3 and len(set(paired)) == 1, f"{case} different paired memberships")
        reports.append(
            dict(
                case=case,
                seed=summary["seed"],
                packages=summary["versions"],
                python=summary["python"],
                eligible=summary["n"],
                coverage=summary.get("coverage"),
                input_manifest_sha256=fingerprint(inputs),
                models=comparisons,
            )
        )
    return reports


def test_receipt(xml):
    root = ET.parse(xml).getroot()
    cases = list(root.iter("testcase"))
    require(
        cases and all(c.find(name) is None for c in cases for name in ("error", "failure", "skipped")),
        "test run was not all green",
    )
    return {"passed": len(cases), "checks": sorted(c.attrib["name"] for c in cases)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--tests", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="new JSON file, defaults to stdout")
    args = parser.parse_args()
    result = {
        "scope": "Synthetic software checks only",
        "tests": test_receipt(args.tests),
        "studies": verify_studies(args.runs),
    }
    body = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(body)
    else:
        print(body, end="")


if __name__ == "__main__":
    main()
