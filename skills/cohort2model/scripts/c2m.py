#!/usr/bin/env python3
"""Cohort2Model 1.0.0 · local checks for one authorised study."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from capacity import estimate, machine
from common import load, require
from ledger import Study, exclusive
from verify import audit, match, metrics


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", action="version", version="Cohort2Model 1.0.0")
    commands = cli.add_subparsers(dest="action", required=True)

    def sub(name, help_text, file=False, receipt=False):
        cmd = commands.add_parser(name, help=help_text, description=help_text)
        if file:
            cmd.add_argument("file", help="UTF-8 JSON file")
        if receipt:
            cmd.add_argument(
                "--receipt", required=True, help="actual researcher decision or local reference"
            )
        return cmd

    sub("init", "start a new study in this directory after agreeing access", True, True)
    sub("scope", "replace permissions, retain cumulative use, invalidate approvals", True, True)
    sub("status", "check current pins, questions, budget and last run")
    for verb, help_text in [
        ("ask", "record a blocking question"),
        ("resolve", "record answers to all pending questions"),
        ("deny", "withdraw approval for formal training and evaluation"),
        ("recover", "settle an interrupted reservation after checking descendants"),
    ]:
        cmd = sub(verb, help_text)
        cmd.add_argument("message")
        if verb == "recover":
            cmd.add_argument("--verified-stopped", action="store_true", required=True)
    sub("design", "pin confirmed protocol and permitted input files", True, True)
    sub("review", "pin code, tests, review and exact candidate commands", True)
    auth = sub("authorize", "record explicit permission for listed formal training jobs", receipt=True)
    auth.add_argument("--multi", action="store_true", help="explicit permission for multiple models")
    auth.add_argument(
        "--accept-self-review", action="store_true", help="researcher accepts absence of independent review"
    )
    sub("lock", "pin development decision, chosen artifacts and one final evaluation", True, True)
    sub("run", "main agent only, execute one reviewed job under its limit").add_argument("job")
    sub("machine", "inspect local compute capacity and package versions")
    sub("estimate", "sum serial time and optional compute costs", True)
    pairing = sub("match", "check selected modality per occasion and report coverage", True)
    pairing.add_argument(
        "--file-keys",
        nargs=2,
        metavar=("PATIENT", "VISIT"),
        help="check both columns on every row of each approved source file",
    )
    check = sub("audit", "compare a fixed split with an observed execution trace")
    check.add_argument("plan")
    check.add_argument("trace")
    check.add_argument(
        "--preflight", action="store_true", help="check assignments and times only, before fit"
    )
    calc = sub("metrics", "recalculate metrics from a JSON array of predictions", True)
    calc.add_argument("--task", choices=["binary", "regression", "survival"], required=True)
    table = sub("table", "profile a CSV, TSV or XLSX with record access")
    table.add_argument("path")
    table.add_argument("--id")
    table.add_argument("--sheet")
    table.add_argument(
        "--missing", action="append", default=[], help="additional agreed missing code, repeatable"
    )
    signal = sub("signal", "check a single numeric waveform CSV or TSV with record access")
    signal.add_argument("path")
    signal.add_argument("--time", required=True, help="time column in seconds")
    signal.add_argument("--channel", required=True)
    signal.add_argument("--hz", type=float, required=True)
    signal.add_argument("--rails", nargs=2, type=float, help="known hardware minimum and maximum")
    sub("dicom", "decode and profile pixels of one DICOM with record access").add_argument("path")
    return cli


def execute(args):
    action = args.action
    root = Path.cwd().resolve()
    if action == "machine":
        return machine(root)
    if action == "estimate":
        return estimate(load(args.file))
    if action == "audit":
        return audit(load(args.plan), load(args.trace), preflight=args.preflight)
    if action == "metrics":
        return metrics(args.task, load(args.file))
    if action == "match":
        item = load(args.file)
        checker = None
        if args.file_keys:
            from inspect_data import embedded_keys

            study = Study(root)

            def checker(source):
                return embedded_keys(study.permitted(source["file"]), source, *args.file_keys)

        return match(item["clinical"], item["sources"], item["lookback"], file_checker=checker)
    if action in {"signal", "table", "dicom"}:
        from inspect_data import dicom, signal_profile, table

        path = Study(root).permitted(args.path)
        if action == "table":
            return table(path, args.id, args.sheet, args.missing)
        if action == "signal":
            return signal_profile(path, args.time, args.channel, args.hz, args.rails)
        return dicom(path)
    if action == "status":
        return Study(root).apply(args)
    if action != "init":
        require((root / ".c2m/state.json").is_file(), "no project here")
    with exclusive(root / ".c2m"):
        return Study(root).apply(args)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = execute(args)
        print(json.dumps(result, allow_nan=False, ensure_ascii=False, indent=2))
        if result.get("blocked") or result.get("run", {}).get("status", "ok") != "ok":
            return 3
        return 0
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        ImportError,
        OverflowError,
        subprocess.SubprocessError,
    ) as exc:
        print(
            json.dumps({"stopped": str(exc), "reason": type(exc).__name__}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
