"""Small, fixed workflows for testing software on generated files only."""

from __future__ import annotations

import importlib.metadata
import platform
import sys
from pathlib import Path

import numpy as np
from fixtures import save_json, write_csv
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, mean_absolute_error, mean_squared_error, roc_auc_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/cohort2model/scripts"))
from common import digest, inside, load, require, snapshot  # noqa: E402
from inspect_data import dicom, embedded_keys, read_table, signal_profile, table  # noqa: E402
from verify import audit, keyed, match, metrics  # noqa: E402

TABULAR = ["age", "marker"]
WAVE = ["spread", "slope"]
IMAGE = ["contrast", "texture"]


def waveform(path, src):
    qc = signal_profile(path, "second", "ppg", src["hz"], [-2, 2])
    require(qc["rate_relative_error"] < 0.005, f"wrong sample rate {src['id']}")
    require(not (qc["gaps_over_1.5_periods"] or qc["rail_hits"]), f"gap or clipping {src['id']}")
    require(qc["amplitude"]["sd_population"] > 0.01, f"flat channel {src['id']}")
    samples = np.loadtxt(path, delimiter=",", skiprows=1, usecols=(0, 1))
    require(
        samples[0, 0] == 0 and samples.shape == (240, 2) and src["end"] - src["start"] == 6,
        f"unexpected window {src['id']}",
    )
    # Patient groups already exist. Two disjoint 3-second windows stay with their patient.
    windows = samples[:, 1].reshape(2, 120)
    summary = {
        "spread": float(np.mean(np.std(windows, axis=1))),
        "slope": float(np.mean(np.abs(np.diff(windows, axis=1)))),
    }
    return summary, qc


def image(path, src):
    import pydicom

    qc = dicom(path)
    ds = pydicom.dcmread(path)
    require((ds.PatientID, ds.StudyID) == (src["patient"], src["visit"]), f"DICOM mismatch {src['id']}")
    require(
        ds.AcquisitionDate == "20000101" and ds.AcquisitionTime == "115950" and src["start"] == -10,
        f"DICOM acquisition time mismatch {src['id']}",
    )
    require(
        qc["spacing_mm"] == [0.7, 0.7]
        and qc["orientation"] == [1, 0, 0, 0, 1, 0]
        and qc["shape"] == [32, 32]
        and qc["photometric"] == "MONOCHROME2",
        f"wrong geometry {src['id']}",
    )
    pixels = ds.pixel_array.astype(float)
    require(np.std(pixels) > 0, f"constant image {src['id']}")
    center = pixels[9:23, 9:23]
    return {"contrast": float(center.mean() - pixels.mean()), "texture": float(center.std())}, qc


def prepare(case, raw):
    info = load(raw / "origin.json")
    require(info["fictional"] is True and info["case"] == case, "only generated examples are supported")
    split = load(raw / "groups.json")
    data = keyed(list(read_table(raw / "cohort.csv")), "clinical")
    require(len(data) == len(split) == info["n"], "unexpected cohort size")
    require(
        len({r["patient"] for r in data.values()}) == len(data), "duplicate patient in single-visit fixture"
    )
    require(
        set(split) == {r["patient"] for r in data.values()}
        and set(split.values()) == {"train", "evaluate"},
        "unexpected patient membership",
    )
    qc = {
        "table": table(raw / "cohort.csv", "patient"),
        "excluded_features": ["later_result", "later_ready"],
        "sources": {},
        "failures": [],
    }
    for key, row in data.items():
        row["cutoff"] = int(row["cutoff"])
        row["available"] = int(row["marker_ready"])
        require(row["available"] <= row["cutoff"] == 0, f"unavailable predictor {key}")
        row["age"] = float(row["age"])
        row["marker"] = float(row["marker"]) if row["marker"] else np.nan
        if case == "regression":
            require(row["unit"] == "mmHg", f"inconsistent unit {key}")
            row["pressure"] = float(row["pressure"])
        elif case == "survival":
            last = int(row["last_contact"])
            death = int(row["event_date_day"]) if row["event_date_day"] else None
            row["days"], row["event"] = int(row["days"]), int(row["event"])
            require(
                0 < row["days"] <= last <= 365
                and row["event"] == int(death is not None)
                and row["days"] == (death if death is not None else last),
                f"event or censoring conflict {key}",
            )
        else:
            row["event_30d"] = int(row["event_30d"])
            require(row["event_30d"] in (0, 1), f"unknown event {key}")
    if case in ("ppg", "imaging", "fusion"):
        sources = load(raw / "sources.json")

        def verify_file(source):
            path = inside(raw, source["file"])
            if case == "imaging":
                import pydicom

                ds = pydicom.dcmread(path, stop_before_pixels=True)
                require(
                    (ds.PatientID, ds.StudyID) == (source["patient"], source["visit"]), "DICOM key mismatch"
                )
            else:
                embedded_keys(path, source, "participant", "visit")

        qc["coverage"] = match(list(data.values()), sources, 120, file_checker=verify_file)
        if case == "ppg":
            require(not qc["coverage"]["missing"], "incomplete waveform-only example")
        seen = set()
        for src in sources:
            key = src["id"]
            path = inside(raw, src["file"])
            features, detail = (image if case == "imaging" else waveform)(path, src)
            signature = detail.get("pixels_hash") or digest(path)
            require(signature not in seen, f"duplicate modality {key}")
            seen.add(signature)
            data[key].update(features)
            data[key].update(
                source_patient=src["patient"], source_visit=src["visit"], source_ready=src["available"]
            )
            qc["sources"][key] = detail
    return data, split, qc


def variants(case):
    if case == "ppg":
        return {"wave": WAVE}
    if case in ("imaging", "fusion"):
        extra, name = (IMAGE, "image") if case == "imaging" else (WAVE, "wave")
        return {"table_all": TABULAR, "table_matched": TABULAR, name: extra, "combined": TABULAR + extra}
    return {"table": TABULAR}


def expected(case, label, features, records, groups):
    task = case if case in ("regression", "survival") else "binary"
    target, metric, model, horizon = {
        "regression": ("pressure", "mae", "Ridge", "24h"),
        "survival": ("event", "concordance", "CoxPH", "365d"),
        "binary": ("event_30d", "auroc", "LogisticRegression", "30d"),
    }[task]
    ids = [key for key, row in records.items() if label in {"table", "table_all"} or "source_ready" in row]
    members = {
        side: sorted(key for key in ids if groups[records[key]["patient"]] == side)
        for side in ("train", "evaluate")
    }
    steps = (["median"] if "marker" in features else []) + ["scale", "model"]
    return dict(
        task=task,
        target=target,
        metric=metric,
        model=model,
        horizon=horizon,
        index="index visit",
        phase="development",
        features=features,
        split="new-patient",
        sealed=[],
        fit_steps=steps,
        **members,
    )


def fit(case, spec, data, output):
    """Log the IDs travelling with each matrix at fit time. No selector in this example."""
    train, evaluate = [list(map(data.__getitem__, spec[k])) for k in ("train", "evaluate")]
    features = list(spec["features"])
    using_source = bool(set(features) & set(IMAGE + WAVE))
    observed = []
    for row in train + evaluate:
        record = {k: row[k] for k in ("id", "patient", "cutoff")}
        record["available"] = (
            row["available"] if not using_source else max(row["source_ready"], row["available"])
        )
        if using_source:
            record.update({key: row[key] for key in ("visit", "source_visit", "source_patient")})
        observed.append(record)
    audit(spec, dict(spec, records=observed), preflight=True)
    fits = {}

    def matrix(rows):
        return np.array([[r[name] for name in features] for r in rows], dtype=float)

    def ids(rows):
        return [r["id"] for r in rows]

    def learn(name, estimator, matrix, members, *labels):
        require(len(matrix) == len(members), "matrix alignment")
        fits[name] = ids(members)
        return estimator.fit(matrix, *labels)

    x, z = matrix(train), matrix(evaluate)
    if "marker" in features:
        imputer = learn("median", SimpleImputer(strategy="median"), x, train)
        x, z = imputer.transform(x), imputer.transform(z)
    scaler = learn("scale", StandardScaler(), x, train)
    x, z = scaler.transform(x), scaler.transform(z)
    require(np.isfinite(x).all() and np.isfinite(z).all(), "nonfinite design")
    task = spec["task"]
    target = {"regression": "pressure", "binary": "event_30d", "survival": "event"}[task]
    y = np.array([r[target] for r in train])
    actual = np.array([r[target] for r in evaluate])
    if task == "survival":
        from statsmodels.duration.hazard_regression import PHReg

        times = [r["days"] for r in train]
        fits["model"] = ids(train)
        model = PHReg(times, x, status=y, ties="breslow").fit(disp=False)
        scores = z @ model.params
        model_name = "CoxPH"
        write_csv(
            output / "cox_design.csv",
            [
                {
                    "id": r["id"],
                    "group": side,
                    "days": r["days"],
                    "event": r[target],
                    **dict(zip(features, vector.tolist())),
                }
                for side, rows, mat in [("train", train, x), ("evaluate", evaluate, z)]
                for r, vector in zip(rows, mat)
            ],
        )
        save_json(output / "cox_coefficients.json", model.params.tolist())
    elif task == "regression":
        model = learn("model", Ridge(alpha=1), x, train, y)
        scores = model.predict(z)
        model_name = type(model).__name__
    else:
        model = learn("model", LogisticRegression(max_iter=500), x, train, y)
        scores = model.predict_proba(z)[:, 1]
        model_name = type(model).__name__
    predictions = [
        dict(
            id=r["id"],
            score=float(p),
            **(dict(event=r["event"], time=r["days"]) if task == "survival" else {"actual": r[target]}),
        )
        for r, p in zip(evaluate, scores)
    ]
    trace = dict(
        task=task,
        target=target,
        model=model_name,
        features=features,
        index="index visit",
        phase="development",
        horizon={"binary": "30d", "regression": "24h", "survival": "365d"}[task],
        metric={"binary": "auroc", "regression": "mae", "survival": "concordance"}[task],
        fits=fits,
        records=observed,
        evaluated=ids(evaluate),
        predictions=predictions,
    )
    audited = audit(spec, trace)
    calc = audited["recalculated"]
    if task == "survival":
        # An independent O(n²) reference for this tiny example.
        pairs = [
            (a, b)
            for a in predictions
            for b in predictions
            if a["event"] and (a["time"] < b["time"] or (a["time"] == b["time"] and not b["event"]))
        ]
        ref = {
            "concordance": np.mean(
                [float(a["score"] > b["score"]) + 0.5 * (a["score"] == b["score"]) for a, b in pairs]
            )
        }
    elif task == "binary":
        ref = {"auroc": roc_auc_score(actual, scores), "brier": brier_score_loss(actual, scores)}
    else:
        ref = {
            "mae": mean_absolute_error(actual, scores),
            "rmse": np.sqrt(mean_squared_error(actual, scores)),
        }
    for name, value in ref.items():
        require(np.isclose(value, calc[name], rtol=1e-10, atol=1e-12), f"metric disagreement {name}")
    if task != "regression":
        audited["train_events"] = int(y.sum())
    save_json(output / "trace.json", trace)
    save_json(output / "predictions.json", predictions)
    require(metrics(task, load(output / "predictions.json")) == calc, "saved metric mismatch")
    return audited


def run_case(case, raw, results):
    data, groups, qc = prepare(case, raw)
    results.mkdir(exist_ok=False)
    save_json(results / "qc.json", qc)
    save_json(results / "inputs.json", snapshot(raw, [item.name for item in raw.iterdir()]))
    packages = ("numpy", "scipy", "scikit-learn")
    if case == "imaging":
        packages += ("pydicom",)
    if case == "survival":
        packages += ("statsmodels",)
    report = {
        "case": case,
        "synthetic": True,
        "n": len(data),
        "seed": load(raw / "origin.json")["seed"],
        "failures": [],
        "python": platform.python_version(),
        "versions": {p: importlib.metadata.version(p) for p in packages},
        "models": {},
    }
    if "coverage" in qc:
        report["coverage"] = {k: v for k, v in qc["coverage"].items() if k != "missing"}
    aligned = None
    for name, features in variants(case).items():
        directory = results / name
        directory.mkdir()
        spec = expected(case, name, features, data, groups)
        if name not in ("table_all", "table"):
            actual = (spec["train"], spec["evaluate"])
            require(aligned is None or aligned == actual, "unmatched comparison")
            aligned = actual
        save_json(directory / "fold.json", spec)
        report["models"][name] = fit(case, load(directory / "fold.json"), data, directory)
    save_json(results / "summary.json", report)
    return report
