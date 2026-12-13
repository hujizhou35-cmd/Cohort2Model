"""Verify a single fitted split against an independently fixed assignment."""

from __future__ import annotations

import math
from itertools import groupby
from statistics import fmean

from common import duration, fields, names, number, require, string


def keyed(rows, label):
    require(isinstance(rows, list) and rows, f"missing {label}")
    result = {}
    for row in rows:
        fields(row, "id")
        key = row["id"]
        require(key not in result, f"duplicate {label} id {key}")
        result[key] = row
    return result


def same(actual, expected, label):
    actual, expected = set(actual), set(expected)
    require(
        actual == expected,
        f"{label} extra={sorted(actual - expected)[:5]} missing={sorted(expected - actual)[:5]}",
    )


def audit(plan, trace, *, preflight=False):
    """A development fold or one final evaluation. IDs identify prediction occasions."""
    keys = ["model", "target", "index", "horizon", "metric", "task", "phase"]
    fields(plan, *keys)
    fields(trace, *keys)
    for field in keys:
        require(trace[field] == plan[field], f"changed {field} in executed trace")
    require(plan["phase"] in ("development", "final"), "unknown phase")
    require(plan["task"] in ("binary", "regression", "survival", "other"), "unknown task")
    features = names(plan["features"], "planned features")
    require(not features.intersection({plan["target"]}), "target among predictors")
    same(names(trace["features"], "observed features"), features, "source features")
    train = names(plan["train"], "training members")
    evaluate = names(plan["evaluate"], "evaluation members")
    sealed = names(plan["sealed"], "sealed members", empty=True)
    require(not train & (evaluate | sealed), "training overlaps evaluation or sealed data")
    if plan["phase"] == "development":
        require(not evaluate & sealed, "sealed data in development")
    else:
        require(evaluate == sealed, "final evaluation members differ from locked holdout")
    rows = keyed(trace["records"], "observed records")
    same(rows, train | evaluate, "observed records")
    for key, row in rows.items():
        fields(row, "patient")
        require(duration(row["cutoff"], row["available"]) >= 0, f"future predictor at {key}")
        if "visit" in row or "source_visit" in row or "source_patient" in row:
            fields(row, "visit", "source_visit", "source_patient")
            require(
                (row["patient"], row["visit"]) == (row["source_patient"], row["source_visit"]),
                f"patient or visit mismatch at {key}",
            )
    require(plan["split"] in ("new-patient", "forward"), "specify new-patient or forward")
    train_patients = {rows[k]["patient"] for k in train}
    eval_patients = {rows[k]["patient"] for k in evaluate}
    if plan["split"] == "new-patient":
        shared = train_patients & eval_patients
        require(not shared, f"patient on both sides {sorted(shared)[:5]}")
        if sealed and plan["phase"] == "development":
            hidden = names(plan["sealed_patients"], "sealed patients")
            overlap = (train_patients | eval_patients) & hidden
            require(not overlap, f"sealed patient in development {sorted(overlap)[:5]}")
    else:
        for key in train:
            require(
                duration(rows[key]["label_ready"], rows[key]["cutoff"]) >= 0, f"bad label time at {key}"
            )
        first = min((rows[k]["cutoff"] for k in evaluate), key=lambda x: _time(x))
        for key in train:
            require(
                duration(first, rows[key]["label_ready"]) > 0,
                f"outcome not available before evaluation {key}",
            )
    steps = names(plan["fit_steps"], "learned stages")
    require("model" in steps, "missing model stage")
    subsets = plan.get("fit_subsets", {})
    require(isinstance(subsets, dict) and subsets.keys() <= steps, "unknown fit subset")
    for step in subsets:
        require(names(subsets[step], step) <= train, f"unauthorized subset for {step}")
    if preflight:
        return {"stage": "preflight only", "train": len(train), "evaluate": len(evaluate)}
    require(isinstance(trace["fits"], dict), "missing fit member evidence")
    same(trace["fits"], steps, "learned stages")
    for step in sorted(steps):
        wanted = names(subsets[step], step) if step in subsets else train
        require(wanted <= train, f"unauthorized subset for {step}")
        same(names(trace["fits"][step], f"{step} members"), wanted, f"{step} fit")
    same(names(trace["evaluated"], "actual evaluation"), evaluate, "evaluated members")
    result = {
        "train": len(train),
        "evaluate": len(evaluate),
        "training_patients": len(train_patients),
        "evaluation_patients": len(eval_patients),
        "checked_stages": sorted(steps),
    }
    require("predictions" in trace, "missing predictions for post-fit verification")
    same(keyed(trace["predictions"], "prediction"), evaluate, "prediction membership")
    if plan["task"] != "other":
        result["recalculated"] = metrics(plan["task"], trace["predictions"])
    return result


def _time(x):
    from common import instant

    return instant(x, "cutoff")


def auc(labels, predictions):
    positives = sum(labels)
    negatives = len(labels) - positives
    require(positives and negatives, "AUROC needs both classes")
    below, score = 0, 0.0
    for _, tied in groupby(sorted(zip(predictions, labels)), key=lambda x: x[0]):
        batch = [y for _, y in tied]
        pos = sum(batch)
        neg = len(batch) - pos
        score += pos * (below + 0.5 * neg)
        below += neg
    return score / (positives * negatives)


def c_index(times, events, risks):
    """Harrell C. Higher risk predicts earlier failure. Event precedes censoring at a tie."""
    ranks = {v: i + 1 for i, v in enumerate(sorted(set(risks)))}
    tree = [0] * (1 + len(ranks))

    def insert(i):
        while i < len(tree):
            tree[i] += 1
            i += i & -i

    def count(i):
        total = 0
        while i > 0:
            total += tree[i]
            i -= i & -i
        return total

    points = pairs = size = 0
    cases = sorted(zip(times, events, risks), reverse=True)
    for _, group in groupby(cases, key=lambda x: x[0]):
        batch = list(group)
        for _, event, risk in batch:
            if not event:
                insert(ranks[risk])
                size += 1
        for _, event, risk in batch:
            if event:
                rank = ranks[risk]
                points += count(rank - 1) + count(rank)
                pairs += size
        for _, event, risk in batch:
            if event:
                insert(ranks[risk])
                size += 1
    require(pairs, "no comparable survival pairs")
    return points / (2 * pairs), pairs


def metrics(task, predictions):
    rows = list(keyed(predictions, "prediction").values())
    score = [number(row["score"], "score") for row in rows]
    result = {"n": len(rows)}
    if task == "survival":
        times = [number(row["time"], "time", positive=True) for row in rows]
        events = [number(row["event"], "event") for row in rows]
        require(set(events) <= {0, 1}, "event must be 0 or 1")
        c, pairs = c_index(times, events, score)
        return dict(result, events=sum(events), concordance=c, comparable_pairs=pairs)
    y = [number(row["actual"], "actual") for row in rows]
    residuals = [p - a for p, a in zip(score, y)]
    mse = fmean(v**2 for v in residuals)
    if task == "binary":
        require(
            set(y) <= {0, 1} and all(0 <= p <= 1 for p in score),
            "expected binary outcomes and probabilities",
        )
        return dict(
            result,
            events=sum(y),
            auroc=auc(y, score),
            brier=mse,
            observed=fmean(y),
            mean_probability=fmean(score),
        )
    require(task == "regression", "unknown metric task")
    return dict(result, mae=fmean(map(abs, residuals)), rmse=math.sqrt(mse), mean_error=fmean(residuals))


def match(clinical, sources, lookback, *, file_checker=None):
    """Assess one selected modality per occasion. Resolve series/windows upstream."""
    number(lookback, "lookback", positive=True)
    index = keyed(clinical, "clinical")
    require(isinstance(sources, list), "sources must be a list")
    for entry in index.values():
        fields(entry, "patient", "visit")
        _time(entry["cutoff"])
    acquired = keyed(sources, "modality") if sources else {}
    problems = []
    paired = []
    for key, src in acquired.items():
        fields(src, "patient", "visit")
        if file_checker is not None:
            try:
                file_checker(src)
            except (OSError, KeyError, ValueError) as exc:
                problems.append([key, str(exc)])
        if key not in index:
            problems.append([key, "unknown occasion"])
            continue
        row = index[key]
        fields(row, "patient", "visit")
        if (row["patient"], row["visit"]) != (src["patient"], src["visit"]):
            problems.append([key, "wrong patient or visit"])
        elif duration(src["end"], src["start"]) < 0:
            problems.append([key, "negative duration"])
        elif duration(row["cutoff"], src["end"]) < 0 or duration(row["cutoff"], src["available"]) < 0:
            problems.append([key, "future or delayed modality"])
        elif duration(row["cutoff"], src["start"]) > lookback:
            problems.append([key, "outside lookback"])
        elif duration(src["available"], src["end"]) < 0:
            problems.append([key, "available before acquisition finished"])
        else:
            paired.append(key)
    require(not problems, f"modality errors {problems[:10]} ({len(problems)} total)")
    patients = {string(r["patient"], "patient") for r in index.values()}
    return {
        "eligible": len(index),
        "paired": len(paired),
        "patients": len(patients),
        "patients_with_modality": len({index[k]["patient"] for k in paired}),
        "identity_check": "clinical + manifest + file" if file_checker else "clinical + manifest only",
        "coverage": len(paired) / len(index),
        "missing": sorted(index.keys() - acquired.keys()),
    }
