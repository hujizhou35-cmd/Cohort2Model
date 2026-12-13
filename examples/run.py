"""Run one or all isolated examples in a new folder."""

import argparse
import json
from pathlib import Path

from fixtures import CASES, generate
from study import run_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[*CASES, "all"], default="all")
    parser.add_argument(
        "--out", required=True, type=Path, help="new directory, will not overwrite a previous run"
    )
    args = parser.parse_args()
    args.out.mkdir(exist_ok=False, parents=True)
    for case in CASES if args.case == "all" else [args.case]:
        work = args.out / case
        generate(case, work / "raw")
        result = run_case(case, work / "raw", work / "results")
        print(json.dumps({case: {k: v["recalculated"] for k, v in result["models"].items()}}, indent=2))


if __name__ == "__main__":
    main()
