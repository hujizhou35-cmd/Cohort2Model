import json
import random

import pytest
from capacity import estimate
from common import duration, load, snapshot
from inspect_data import signal_profile, table
from verify import audit, match, metrics


def test_quantities_and_quote():
    item = dict(name="one", folds=3, seeds=2, trials=4, low_seconds_per_fit=5, high_seconds_per_fit=15)
    scenario = dict(device="synthetic", basis="test", rows=[item])
    assert estimate(scenario)["compute_only"] is None
    scenario["quote"] = dict(
        currency="USD",
        per_hour=3,
        provider="fiction",
        url="https://example.org",
        date="2000-01-01",
        region="test",
    )
    output = estimate(scenario)
    assert output["serial_seconds"] == [120, 360] and output["fits"] == 24
    assert output["compute_only"]["cost"] == pytest.approx([0.1, 0.3])
    for v in (0, 1.2, True, -2):
        item["folds"] = v
        with pytest.raises(ValueError):
            estimate(scenario)


def test_metrics_ties_and_censoring():
    data = [
        dict(id=str(i), time=t, event=d, score=s)
        for i, (t, d, s) in enumerate([(1, 1, 2), (2, 0, 3), (3, 1, 1), (3, 0, 1)])
    ]
    result = metrics("survival", data)
    assert result["comparable_pairs"] == 4 and result["concordance"] == 0.625
    arr = [dict(id=str(i), actual=i, score=0.5) for i in (0, 1)]
    assert metrics("binary", arr)["auroc"] == 0.5
    assert metrics("regression", arr)["rmse"] == 0.5
    with pytest.raises(ValueError):
        metrics("binary", arr[:1])
    with pytest.raises(ValueError):
        metrics("survival", data[1:2])
    arr[0]["score"] = float("nan")
    with pytest.raises(ValueError):
        metrics("regression", arr)


def test_source_time_and_match():
    rows = [dict(id="x", patient="A", visit="1", cutoff=0), dict(id="y", patient="B", visit="1", cutoff=0)]
    src = dict(id="x", patient="A", visit="1", start=-5, end=-3, available=-1)
    assert match(rows, [src], 10)["missing"] == ["y"]
    for issue in [dict(patient="B"), dict(visit="other"), dict(available=1), dict(start=-11), dict(end=2)]:
        with pytest.raises(ValueError):
            match(rows, [dict(src, **issue)], 10)
    with pytest.raises(ValueError):
        match(rows, [src, src], 10)
    assert duration("2020-11-01T00:00:00Z", "2020-11-01T08:00:00+08:00") == 0
    with pytest.raises(ValueError):
        duration("2020-11-01T00:00:00", "2020-11-01T00:00:00Z")


def test_forward_validation():
    plan = dict(
        task="regression",
        phase="development",
        target="y",
        features=["x"],
        model="A",
        index="start",
        metric="mae",
        horizon="5",
        train=["one"],
        evaluate=["two"],
        sealed=[],
        fit_steps=["model"],
        split="forward",
    )
    trace = dict(
        plan,
        fits={"model": ["one"]},
        evaluated=["two"],
        records=[
            dict(id="one", patient="1", available=1, cutoff=2, label_ready=7),
            dict(id="two", patient="1", available=8, cutoff=9),
        ],
    )
    assert audit(plan, trace, preflight=True)["train"] == 1
    trace["records"][0]["label_ready"] = 9
    with pytest.raises(ValueError):
        audit(plan, trace, preflight=True)


def test_excel_and_wave_qc(tmp_path):
    import openpyxl

    path = tmp_path / "table.xlsx"
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(["id", "x"])
    sheet.append(["1", 1])
    sheet.append(["2", -99])
    book.save(path)
    assert table(path, "id", missing=["-99"])["columns"]["x"]["missing"] == 1
    sheet["B3"] = "=B2+5"
    book.save(path)
    with pytest.raises(ValueError, match="formulas"):
        table(path)
    signal = tmp_path / "s.csv"
    signal.write_text("t,x\n0,0\n0.1,0.4\n0.2,1\n0.5,1\n")
    q = signal_profile(signal, "t", "x", 10, [0, 1])
    assert (q["rail_hits"], q["gaps_over_1.5_periods"], q["flat_pairs"]) == (3, 1, 1)
    signal.write_text("t,x\n0,0\n0,0.4\n")
    with pytest.raises(ValueError, match="non-increasing"):
        signal_profile(signal, "t", "x", 10)


def test_json_and_snapshot(tmp_path):
    file = tmp_path / "study.json"
    file.write_text('{"n":1,"n":2}')
    with pytest.raises(ValueError):
        load(file)
    file.write_text(json.dumps({"n": 1}))
    assert list(snapshot(tmp_path, ["study.json"])) == ["study.json"]
    with pytest.raises(ValueError):
        snapshot(tmp_path, ["../study.json"])


def test_concordance_against_explicit_patient_pairs():
    """Exercise ties and censoring with a deliberately slow independent calculation."""
    rng = random.Random(743901)
    for _ in range(100):
        rows = [(rng.randrange(1, 6), rng.randrange(2), rng.randrange(4)) for _ in range(20)]
        points = [
            0.5 if a == b else float(a > b)
            for t, event, a in rows
            for u, other_event, b in rows
            if event and (t < u or (t == u and not other_event))
        ]
        data = [
            dict(id=str(i), time=t, event=event, score=score) for i, (t, event, score) in enumerate(rows)
        ]
        if points:
            result = metrics("survival", data)
            assert result["comparable_pairs"] == len(points)
            assert result["concordance"] == pytest.approx(sum(points) / len(points))
        else:
            with pytest.raises(ValueError, match="no comparable"):
                metrics("survival", data)
