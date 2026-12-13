"""One change per attack on a normal, runnable fixture. No real study inputs."""

import shutil
import subprocess
from pathlib import Path

import pytest
from common import digest, load
from fixtures import CASES, generate, save_json, write_csv
from inspect_data import read_table
from study import image, prepare, run_case, waveform
from verify import audit, metrics


@pytest.fixture(scope="module")
def examples(tmp_path_factory):
    work = tmp_path_factory.mktemp("synthetic")
    for case in CASES:
        d = work / case
        generate(case, d / "raw")
        run_case(case, d / "raw", d / "results")
    return work


@pytest.mark.parametrize("case", CASES)
def test_happy_path_and_one_defect(case, examples, tmp_path):
    actual = examples / case / "results"
    summary = load(actual / "summary.json")
    assert summary["n"] == 120 and not summary["failures"] and summary["synthetic"]
    raw = tmp_path / "raw"
    shutil.copytree(examples / case / "raw", raw)
    for model, stats in summary["models"].items():
        folder = actual / model
        plan, trace = load(folder / "fold.json"), load(folder / "trace.json")
        assert "later_result" not in plan["features"] and "later_ready" not in trace["features"]
        assert not set(plan["train"]) & set(plan["evaluate"])
        assert audit(plan, trace)["recalculated"] == stats["recalculated"]
        assert metrics(plan["task"], load(folder / "predictions.json")) == stats["recalculated"]
        assert stats["train"] + stats["evaluate"] == (
            96 if case in ("imaging", "fusion") and model != "table_all" else 120
        )
        assert set(trace["fits"]) == (
            {"median", "scale", "model"} if "marker" in plan["features"] else {"scale", "model"}
        )
    if case in ("imaging", "fusion"):
        assert summary["coverage"]["patients_with_modality"] == 96
        assert summary["coverage"]["patients"] == 120
        assert len(summary["models"]) == 4
        assert (
            load(actual / "combined/fold.json")["evaluate"]
            == load(actual / "table_matched/fold.json")["evaluate"]
        )
    if case == "regression":
        assert load(actual / "qc.json")["table"]["columns"]["pressure"]["numeric_only"]["max"] >= 211
    if case in ("binary", "regression", "survival"):
        path = raw / "cohort.csv"
        entries = list(read_table(path))
        key, value, expected = {
            "binary": ("marker_ready", 2, "unavailable predictor"),
            "regression": ("unit", "kPa", "inconsistent unit"),
            "survival": (
                "event",
                1 - int(entries[0]["event"]) if case == "survival" else 0,
                "event or censoring conflict",
            ),
        }[case]
        entries[0][key] = value
        write_csv(path, entries)
    else:
        path = raw / "sources.json"
        entries = load(path)
        key, value, expected = {
            "ppg": ("hz", 20, "wrong sample rate"),
            "imaging": ("available", 1, "future or delayed modality"),
            "fusion": ("visit", "wrong", "wrong patient or visit"),
        }[case]
        entries[0][key] = value
        save_json(path, entries)
    with pytest.raises(ValueError, match=expected) as issue:
        run_case(case, raw, tmp_path / "blocked")
    assert "O0000" in str(issue.value) and not (tmp_path / "blocked").exists()
    shutil.copyfile(examples / case / "raw" / path.name, path)
    assert len(prepare(case, raw)[0]) == 120


@pytest.mark.parametrize("case", ["ppg", "imaging"])
def test_pixels_or_samples_are_used(case, examples, tmp_path):
    raw = examples / case / "raw"
    before = digest(raw / "cohort.csv")
    src = load(raw / "sources.json")[0]
    path = tmp_path / src["file"]
    shutil.copyfile(raw / src["file"], path)
    func = waveform if case == "ppg" else image
    old, qc = func(path, src)
    if case == "ppg":
        samples = list(read_table(path))
        samples[0]["ppg"] = float(samples[0]["ppg"]) + 0.3
        write_csv(path, samples)
    else:
        import pydicom

        ds = pydicom.dcmread(path)
        pixels = ds.pixel_array.copy()
        pixels[12, 12] += 300
        ds.PixelData = pixels.tobytes()
        ds.save_as(path)
    new, check = func(path, src)
    assert old != new and qc != check
    assert digest(raw / "cohort.csv") == before


def test_wrong_person_inside_well_formed_file(examples, tmp_path):
    raw = tmp_path / "raw"
    shutil.copytree(examples / "fusion/raw", raw)
    src = load(raw / "sources.json")[0]
    file = raw / src["file"]
    rows = list(read_table(file))
    for row in rows:
        row["participant"] = "OTHER"
    write_csv(file, rows)
    with pytest.raises(ValueError, match="embedded patient mismatch"):
        run_case("fusion", raw, tmp_path / "none")
    assert not (tmp_path / "none").exists()


def test_bad_image_fails(examples, tmp_path):
    from inspect_data import dicom

    raw = examples / "imaging" / "raw"
    src = load(raw / "sources.json")[0]
    broken = tmp_path / "empty.dcm"
    broken.write_bytes((raw / src["file"]).read_bytes()[:-1024])
    with pytest.raises(ValueError, match="pixel decode"):
        dicom(broken)


def test_duplicated_patient_and_crossed_ppg_windows(examples, tmp_path):
    raw = tmp_path / "raw"
    shutil.copytree(examples / "imaging" / "raw", raw)
    entries = list(read_table(raw / "cohort.csv"))
    entries[0]["patient"] = entries[1]["patient"]
    write_csv(raw / "cohort.csv", entries)
    with pytest.raises(ValueError, match="duplicate patient"):
        prepare("imaging", raw)
    folder = examples / "ppg" / "results" / "wave"
    trace, plan = load(folder / "trace.json"), load(folder / "fold.json")
    trace["records"][-1]["patient"] = trace["records"][-1]["source_patient"] = trace["records"][0][
        "patient"
    ]
    with pytest.raises(ValueError, match="patient on both sides"):
        audit(plan, trace)


@pytest.mark.parametrize(
    "defect",
    [
        "target",
        "index",
        "horizon",
        "model",
        "metric",
        "features",
        "median",
        "selector",
        "missing",
        "stage",
        "prediction",
        "time",
        "sealed",
        "evaluate",
    ],
)
def test_runtime_execution_disagrees(examples, defect):
    folder = examples / "binary/results/table"
    plan, trace = load(folder / "fold.json"), load(folder / "trace.json")
    if defect == "features":
        trace["features"].append("later_result")
    elif defect == "median":
        trace["fits"]["median"].append(trace["evaluated"][0])
    elif defect == "selector":
        trace["fits"]["Boruta"] = trace["fits"]["model"]
    elif defect == "missing":
        trace["fits"]["scale"] = trace["fits"]["scale"][:-1]
    elif defect == "stage":
        del trace["fits"]["model"]
    elif defect == "prediction":
        trace["predictions"][1]["id"] = trace["predictions"][0]["id"]
    elif defect == "time":
        trace["records"][3]["available"] = 1
    elif defect == "sealed":
        plan["sealed"] = [plan["evaluate"][0]]
    elif defect == "evaluate":
        trace["evaluated"][0] = plan["train"][0]
    else:
        trace[defect] = "different"
    with pytest.raises(ValueError):
        audit(plan, trace)


@pytest.mark.skipif(not shutil.which("Rscript"), reason="optional independent R comparison")
def test_cox_against_r(examples):
    folder = examples / "survival/results/table"
    result = subprocess.run(
        [
            "Rscript",
            "--vanilla",
            str(Path(__file__).resolve().parents[1] / "examples/check_survival.R"),
            str(folder / "cox_design.csv"),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    a, b, c, n, m = map(float, result.stdout.split())
    report = load(folder.parent / "summary.json")["models"]["table"]
    assert [a, b] == pytest.approx(load(folder / "cox_coefficients.json"), abs=1e-8)
    assert c == pytest.approx(report["recalculated"]["concordance"], abs=1e-8)
    assert (n, m) == (report["train"], report["evaluate"])
