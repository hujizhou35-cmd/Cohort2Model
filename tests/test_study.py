"""End-to-end decisions and process tests. Every permission here is synthetic."""

import json
import subprocess
import sys
import time
from pathlib import Path

import psutil
import pytest
from c2m import execute, parser
from common import load

CLI = Path(__file__).resolve().parents[1] / "skills/cohort2model/scripts/c2m.py"


def write(name, obj):
    Path(name).write_text(json.dumps(obj) if not isinstance(obj, str) else obj, encoding="utf-8")


def run(*args):
    return execute(parser().parse_args(list(args)))


def state():
    return load(".c2m/state.json")


def real(*args):
    return subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, timeout=20)


def decide(action, file):
    return run(action, file, "--receipt", f"Simulated researcher confirms {file}")


def permit(*options):
    return run("authorize", "--receipt", "Simulated researcher approves this local run", *options)


def job(name, kind, *models, seconds=4):
    return {
        "id": name,
        "kind": kind,
        "models": list(models),
        "seconds": seconds,
        "command": ["python", "study.py", name],
    }


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("raw").mkdir()
    write("raw/sample.csv", "id,x\n1,2\n2,\n1,4\n")
    write("secret.csv", "private")
    write(
        "study.py",
        """import os, sys, time, subprocess
from pathlib import Path
out=Path(os.environ["C2M_OUTPUT"])
name=sys.argv[1]
(out/"proof").write_text(name)
print(name, flush=True)
if name=="error": sys.exit(7)
if name=="slow":
    child=subprocess.Popen([sys.executable, "-c", "import time,pathlib; pathlib.Path('child_started').touch(); time.sleep(10); pathlib.Path('escaped').touch()"])
    (out/"pid").write_text(str(child.pid))
    time.sleep(9)
""",
    )
    write("test-report.md", "Synthetic tests completed")
    write(
        "scope.json",
        {
            "project": "fiction",
            "access": "records",
            "visible": ["raw"],
            "location": "local",
            "search": "none",
            "pilot_seconds": 8,
            "limits": "test fixtures only",
        },
    )
    write(
        "plan.json",
        {
            "inputs": ["raw"],
            "target": "y",
            "index": "arrival",
            "horizon": "30d",
            "unit": "patient",
            "features": ["x"],
            "split": "group",
            "models": ["A", "B"],
            "preprocessing": "median within fold, no screening",
            "metric": "AUROC",
            "selection": "larger",
        },
    )
    write(
        "review.json",
        {
            "code": ["study.py"],
            "evidence": ["test-report.md"],
            "mode": "self",
            "reviewer": "lead",
            "findings": "no peer available",
            "jobs": [
                job("fast", "pilot", "A"),
                job("slow", "pilot", "A", seconds=12),
                job("error", "pilot", "A"),
                job("fit", "train", "A", "B"),
                job("hold", "test", "A"),
            ],
        },
    )
    write(
        "choice.json",
        {"model": "A", "job": "hold", "reason": "simulation criterion", "artifacts": ["result.dat"]},
    )
    return tmp_path


@pytest.fixture
def prepared(project):
    decide("init", "scope.json")
    decide("design", "plan.json")
    run("review", "review.json")
    return project


def test_consent_and_access(project):
    assert real("run", "fast").returncode == 2
    with pytest.raises(ValueError, match="no compatible"):
        run("table", "raw/sample.csv")
    assert not Path(".c2m").exists()
    decide("init", "scope.json")
    with pytest.raises(ValueError, match="already"):
        decide("init", "scope.json")
    assert run("table", "raw/sample.csv", "--id", "id")["units_repeated"] == 1
    for rel in ["secret.csv", "raw/../secret.csv", str(project / "secret.csv")]:
        with pytest.raises(ValueError):
            run("table", rel)
    write("scope.json", dict(load("scope.json"), access="summary", pilot_seconds=0))
    decide("scope", "scope.json")
    with pytest.raises(ValueError, match="record-level"):
        run("table", "raw/sample.csv")
    with pytest.raises(ValueError, match="record-level"):
        decide("design", "plan.json")


def test_embedded_identity_in_entire_file(project):
    decide("init", "scope.json")
    row = dict(id="o", patient="p", visit="v", cutoff=0)
    source = dict(id="o", patient="p", visit="v", start=-9, end=-1, available=0, file="raw/one.csv")
    write("pairs.json", dict(clinical=[row], sources=[source], lookback=10))
    assert run("match", "pairs.json")["identity_check"].endswith("only")
    args = ("match", "pairs.json", "--file-keys", "subject", "encounter")
    for bad in ("x,v\nx,v", "p,v\nx,v", "p,v\np,z"):
        write("raw/one.csv", "subject,encounter\n" + bad + "\n")
        with pytest.raises(ValueError, match="embedded"):
            run(*args)
    write("raw/one.csv", "subject,encounter\np,v\np,v\n")
    assert run(*args)["identity_check"] == "clinical + manifest + file"
    source["file"] = "secret.csv"
    write("pairs.json", dict(clinical=[row], sources=[source], lookback=10))
    with pytest.raises(ValueError, match="outside visible"):
        run(*args)


def test_train_requires_consent_and_respects_denial(prepared):
    with pytest.raises(ValueError, match="permission"):
        run("run", "fit")
    with pytest.raises(ValueError, match="disclose"):
        permit()
    with pytest.raises(ValueError, match="multiple"):
        permit("--accept-self-review")
    permit("--accept-self-review", "--multi")
    run("deny", "simulated no")
    assert real("run", "fit").returncode == 2
    assert not Path(".c2m/runs").exists()
    run("ask", "Which endpoint?")
    assert "Which endpoint?" in json.loads(real("status").stdout)["pending"]
    with pytest.raises(ValueError, match="open decisions"):
        run("run", "fast")
    run("resolve", "Simulated response confirms endpoint unchanged")
    permit("--accept-self-review", "--multi")
    assert real("run", "fit").returncode == 0
    with pytest.raises(ValueError, match="attempted"):
        run("run", "fit")
    with pytest.raises(ValueError, match="selection lock"):
        run("run", "hold")
    write("result.dat", "fit A")
    decide("lock", "choice.json")
    assert run("run", "hold")["run"]["status"] == "ok"
    with pytest.raises(ValueError, match="holdout"):
        run("run", "hold")
    with pytest.raises(ValueError, match="holdout"):
        run("run", "fast")
    assert [r["job"] for r in state()["runs"]] == ["fit", "hold"]


@pytest.mark.parametrize(
    "name", ["raw/sample.csv", "raw/new.csv", "plan.json", "study.py", "review.json", "test-report.md"]
)
def test_mutation_stops_before_launch(prepared, name):
    permit("--multi", "--accept-self-review")
    write(name, "altered")
    assert run("status")["blocked"]
    assert not run("status")["approved"]
    with pytest.raises(ValueError, match="changed"):
        run("run", "fit")
    assert not Path(".c2m/runs").exists()


def test_lock_guard(prepared):
    permit("--multi", "--accept-self-review")
    with pytest.raises(ValueError, match="complete approved"):
        decide("lock", "choice.json")
    run("run", "fit")
    write("result.dat", "fit A")
    decide("lock", "choice.json")
    write("result.dat", "fit B")
    with pytest.raises(ValueError, match="artifacts changed"):
        run("run", "hold")


def test_new_review_resets_approval_not_pilot(prepared):
    permit("--accept-self-review", "--multi")
    failure = run("run", "error")
    assert failure["run"]["returncode"] == 7
    assert failure["run"]["status"] == "failed" and 0 < failure["remaining"] < 8
    run("review", "review.json")
    assert not run("status")["approved"]
    assert run("status")["remaining"] == failure["remaining"]
    success = run("run", "fast")
    assert success["run"]["status"] == "ok"
    assert 0 < success["remaining"] < failure["remaining"]
    folder = Path(".c2m/runs") / success["run"]["id"]
    assert (folder / "proof").read_text() == "fast"
    assert (folder / "console.log").read_text().strip() == "fast"
    decide("scope", "scope.json")
    assert run("status")["remaining"] == success["remaining"]


def test_pilot_timeout_cumulative_and_descendants(project):
    write("scope.json", dict(load("scope.json"), pilot_seconds=6))
    decide("init", "scope.json")
    decide("design", "plan.json")
    run("review", "review.json")
    failed = run("run", "error")
    assert failed["run"]["status"] == "failed"
    item = run("run", "slow")
    assert item["run"]["limit_seconds"] == failed["remaining"]
    assert item["run"]["status"] == "timeout"
    assert item["remaining"] == 0
    pid = int((Path(".c2m/runs") / item["run"]["id"] / "pid").read_text())
    assert Path("child_started").exists()
    for _ in range(40):
        try:
            if psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
                break
        except psutil.NoSuchProcess:
            break
        time.sleep(0.05)
    else:
        pytest.fail("descendant survived its budget")
    with pytest.raises(ValueError, match="no pilot budget"):
        run("run", "fast")
    assert json.loads(real("status").stdout)["remaining"] == 0
    assert not Path("escaped").exists()


def test_interrupted_reservation(prepared):
    s = state()
    s.update(spent=3.0, active={"job": "fast", "kind": "pilot", "limit_seconds": 3, "version": "previous"})
    write(".c2m/state.json", s)
    with pytest.raises(ValueError, match="interrupted"):
        run("run", "fast")
    run("recover", "Simulated host verified no surviving workers", "--verified-stopped")
    assert run("status")["remaining"] == 5
    assert state()["runs"][0]["status"] == "unconfirmed"


def test_routed_r(prepared):
    import shutil

    if not shutil.which("Rscript"):
        pytest.skip("Rscript unavailable")
    write("test.R", "writeLines(Sys.getenv('C2M_KIND'),file.path(Sys.getenv('C2M_OUTPUT'),'R-proof'))")
    review = load("review.json")
    review["code"].append("test.R")
    review["jobs"][0].update(command=["Rscript", "test.R"])
    write("review.json", review)
    run("review", "review.json")
    item = run("run", "fast")["run"]
    assert item["status"] == "ok"
    assert (Path(".c2m/runs") / item["id"] / "R-proof").read_text().strip() == "pilot"


def test_failed_holdout_stays_closed(prepared):
    """A failure after a sealed job starts must never authorize another look."""
    review = load("review.json")
    review["jobs"][-1]["command"][-1] = "error"
    write("review.json", review)
    run("review", "review.json")
    permit("--multi", "--accept-self-review")
    assert run("run", "fit")["run"]["status"] == "ok"
    write("result.dat", "fit A")
    decide("lock", "choice.json")
    result = run("run", "hold")["run"]
    assert result["status"] == "failed" and result["returncode"] == 7
    assert run("status")["test_opened"]
    assert not run("status")["approved"]
    with pytest.raises(ValueError, match="holdout"):
        run("run", "hold")
    decide("scope", "scope.json")
    decide("design", "plan.json")
    run("review", "review.json")
    with pytest.raises(ValueError, match="already opened"):
        permit("--multi", "--accept-self-review")
    assert len(state()["runs"]) == 2


def test_locked_r_model_handoff_uses_fresh_outputs(prepared):
    """The training directory and a later evaluation directory are always different."""
    import shutil

    if not shutil.which("Rscript"):
        pytest.skip("Rscript unavailable")
    write(
        "handoff.R",
        """
out <- Sys.getenv("C2M_OUTPUT")
if (Sys.getenv("C2M_KIND") == "train") {
  saveRDS(list(center=mean(c(2,4,6))), file.path(out, "model.rds"))
} else {
  stopifnot(!file.exists(file.path(out, "model.rds")))
  input <- commandArgs(trailingOnly=TRUE)[1]
  stopifnot(file.exists(input))
  locked <- readRDS(input)
  writeLines(as.character(locked$center), file.path(out, "result.txt"))
}
""",
    )
    review = load("review.json")
    train = job("fit", "train", "A", seconds=30)
    test = job("hold", "test", "A", seconds=30)
    train["command"] = ["Rscript", "handoff.R"]
    test["command"] = ["Rscript", "handoff.R", "locked/model.rds"]
    review.update(code=["handoff.R"], jobs=[train, test])
    write("review.json", review)
    run("review", "review.json")
    permit("--accept-self-review")
    result = run("run", "fit")["run"]
    assert result["status"] == "ok"
    first = Path(".c2m/runs") / result["id"]
    locked = Path("locked/model.rds")
    write("choice.json", dict(load("choice.json"), artifacts=[locked.as_posix()]))
    with pytest.raises(FileNotFoundError):
        decide("lock", "choice.json")
    assert not state()["test_opened"]
    locked.parent.mkdir()
    shutil.copyfile(first / "model.rds", locked)
    assert locked.read_bytes() == (first / "model.rds").read_bytes()
    decide("lock", "choice.json")
    final = run("run", "hold")["run"]
    assert final["status"] == "ok"
    second = Path(".c2m/runs") / final["id"]
    assert first != second and not (second / "model.rds").exists()
    assert (second / "result.txt").read_text().strip() == "4"
