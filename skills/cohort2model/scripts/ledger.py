"""Versioned local study decisions, reproducible commands and a cumulative pilot ledger."""

from __future__ import annotations

import os
import re
import sys
import time
import uuid
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path

from common import (
    canonical,
    digest,
    fields,
    fingerprint,
    inside,
    load,
    names,
    now,
    number,
    require,
    snapshot,
    string,
)
from supervisor import supervise


@contextmanager
def exclusive(home):
    """A crash releases this OS lock. An unfinished reservation still needs review."""
    home.mkdir(mode=0o700, exist_ok=True)
    require(not home.is_symlink() and home.resolve() == home, "unexpected study directory")
    with (home / "lease").open("a+b") as handle:
        if not handle.tell():
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def put(path, data):
    tmp = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
    with tmp.open("x", encoding="utf-8") as output:
        output.write(canonical(data) + "\n")
        output.flush()
        os.fsync(output.fileno())
    os.replace(tmp, path)


def receipt(message):
    entry = string(message, "researcher's decision or reference")
    require(
        entry.lower() not in {"pending", "unknown", "no", "none", "null", "tbd", "false", "n/a"},
        "record an actual decision or its local reference",
    )
    return entry


def scope_valid(scope):
    fields(scope, "project", "access", "location", "search", "limits")
    require(scope["access"] in ("none", "summary", "records"), "access must be none, summary or records")
    require(scope["location"] in ("none", "local"), "the supervisor only manages local runs")
    require(scope["search"] in ("none", "public"), "search must be none or public")
    names(scope["visible"], "visible paths", empty=True)
    for name in scope["visible"]:
        path = Path(name)
        require(
            path.parts and not path.anchor and ".." not in path.parts and path.parts[0].lower() != ".c2m",
            "use explicit project-relative paths",
        )
    require((scope["access"] == "none") == (not scope["visible"]), "check access and visible paths")
    seconds = number(scope["pilot_seconds"], "cumulative pilot_seconds")
    require(seconds >= 0, "negative budget")
    if scope["access"] != "records" or scope["location"] != "local":
        require(seconds == 0, "local record access required for pilots")


def jobs_for(review, models, code):
    fields(review, "mode", "reviewer", "findings")
    require(review["mode"] in ("independent", "self"), "review mode must be independent or self")
    names(review["evidence"], "test and review evidence")
    jobs = {}
    require(isinstance(review["jobs"], list) and review["jobs"], "no jobs")
    for item in review["jobs"]:
        fields(item, "id", "kind")
        key, kind = item["id"], item["kind"]
        require(re.fullmatch("[a-zA-Z0-9_-]+", key) and key not in jobs, f"bad or duplicate job {key}")
        require(kind in {"pilot", "train", "test"}, f"bad kind in {key}")
        number(item["seconds"], f"seconds in {key}", positive=True)
        chosen = names(item["models"], f"models in {key}")
        require(chosen <= models, f"unapproved model in {key}")
        if kind == "pilot":
            require(len(chosen) == 1, "one resource probe per pilot job")
        if kind == "test":
            require(len(chosen) == 1, "only the locked choice can use sealed data")
        cmd = item["command"]
        require(
            isinstance(cmd, list) and len(cmd) >= 2 and all(isinstance(t, str) for t in cmd),
            f"use an argument array for {key}",
        )
        require(
            cmd[0] in ("python", "Rscript")
            and not cmd[1].startswith("-")
            and Path(cmd[1]).as_posix() in code,
            f"pin the Python or R entry file for {key}",
        )
        jobs[key] = item
    return jobs


class Study:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        self.home = self.root / ".c2m"
        self.path = self.home / "state.json"
        require(self.home.resolve() == self.home, "unexpected study directory")
        self.data = load(self.path) if self.path.exists() else {}

    def ready(self, recover=False):
        require(self.data.get("format") == 1, "no compatible project, use init once")
        require(self.data["root"] == str(self.root), "project location changed, review permissions")
        if not recover:
            require(not self.data.get("active"), "interrupted reservation, verify processes before recover")

    def save(self, action, **details):
        self.data["history"].append({"at": now(), "action": action, **deepcopy(details)})
        put(self.path, self.data)

    def change_scope(self, args):
        scope = load(args.file)
        scope_valid(scope)
        decision = receipt(args.receipt)
        if args.action == "init":
            require(not self.data and not self.path.exists(), "project already exists")
            self.data = dict(
                format=1,
                root=str(self.root),
                uid=uuid.uuid4().hex,
                spent=0.0,
                history=[],
                runs=[],
                pending=[],
                test_opened=False,
            )
        else:
            self.ready()
            require(scope["project"] == self.data["scope"]["project"], "use a new directory per project")
        self.data.update(scope=scope, design=None, review=None, permission=None, lock=None)
        self.save(args.action, scope=scope, receipt=decision)

    @property
    def remaining(self):
        return max(0.0, self.data["scope"]["pilot_seconds"] - self.data["spent"])

    def permitted(self, path, *, summary=False):
        self.ready()
        scope = self.data["scope"]
        require(
            scope["access"] in ({"records", "summary"} if summary else {"records"}),
            "record-level access not approved",
        )
        target = Path(path)
        require(
            any(target.is_relative_to(Path(item)) for item in scope["visible"]), "outside visible inputs"
        )
        return inside(self.root, path)

    def pin(self, path):
        relative = Path(path).absolute().relative_to(self.root).as_posix()
        file = inside(self.root, relative)
        return {"file": relative, "sha256": digest(file), "spec": load(file), "version": uuid.uuid4().hex}

    def design(self, args):
        d = self.pin(args.file)
        item = d["spec"]
        fields(item, "target", "index", "horizon", "unit", "split", "preprocessing", "metric", "selection")
        names(item["models"], "models")
        names(item["features"], "approved source features")
        for entry in names(item["inputs"], "inputs"):
            self.permitted(entry)
        d["inputs"] = snapshot(self.root, item["inputs"])
        d["receipt"] = receipt(args.receipt)
        self.data.update(design=d, review=None, permission=None, lock=None)
        self.save("design", design=d)

    def check(self, level="review"):
        self.ready()
        design, review = self.data["design"], self.data["review"]
        require(design, "confirmed design required")
        self.check_pin(design)
        require(
            snapshot(self.root, design["spec"]["inputs"]) == design["inputs"],
            "inputs changed, renew design and review",
        )
        if level == "design":
            return
        require(review, "test and review evidence required")
        self.check_pin(review)
        for group in ("code", "evidence"):
            require(
                snapshot(self.root, review["spec"][group]) == review[group],
                f"{group} changed, review again and renew run approval",
            )
        if level == "test":
            lock = self.data.get("lock")
            require(lock, "no final selection lock")
            self.check_pin(lock)
            require(
                snapshot(self.root, lock["spec"]["artifacts"]) == lock["artifacts"],
                "selection artifacts changed",
            )

    def check_pin(self, pin):
        require(
            digest(inside(self.root, pin["file"])) == pin["sha256"], f"changed {pin['file']}, renew record"
        )

    def review(self, args):
        self.check("design")
        pin = self.pin(args.file)
        spec = pin["spec"]
        for group in ("code", "evidence"):
            pin[group] = snapshot(self.root, spec[group])
        require(not (pin["code"].keys() & pin["evidence"].keys()), "code and evidence overlap")
        pin["jobs"] = jobs_for(spec, set(self.data["design"]["spec"]["models"]), pin["code"])
        pin["design_version"] = self.data["design"]["version"]
        self.data.update(review=pin, permission=None, lock=None)
        self.save("review", review=pin)

    def authorize(self, args):
        self.check()
        require(not self.data["pending"], "resolve open decisions before approving runs")
        review = self.data["review"]
        require(self.data["scope"]["location"] == "local", "local execution not allowed")
        require(
            review["spec"]["mode"] == "independent" or args.accept_self_review,
            "disclose missing independent review and obtain acceptance",
        )
        jobs = [job for job in review["jobs"].values() if job["kind"] == "train"]
        require(jobs, "missing training jobs")
        models = sorted({name for job in jobs for name in job["models"]})
        require(len(models) == 1 or args.multi, "explicit approval of multiple models required")
        require(
            not self.data["test_opened"], "test already opened, do not resume development on this holdout"
        )
        grant = dict(
            version=review["version"],
            models=models,
            jobs=[j["id"] for j in jobs],
            max_train_seconds=sum(j["seconds"] for j in jobs),
            receipt=receipt(args.receipt),
        )
        self.data.update(permission=grant, lock=None)
        self.save("authorize", permission=grant)

    def lock(self, args):
        self.check()
        grant = self.data.get("permission")
        require(
            grant and not self.data["test_opened"], "no current grant or sealed evaluation already begun"
        )
        require(not self.data["lock"], "selection already locked")
        done = {
            run["job"]
            for run in self.data["runs"]
            if run["version"] == grant["version"] and run["status"] == "ok" and run["kind"] == "train"
        }
        require(done == set(grant["jobs"]), "complete approved development runs first")
        lock = self.pin(args.file)
        spec = lock["spec"]
        fields(spec, "model", "reason", "job")
        job = self.data["review"]["jobs"].get(spec["job"])
        require(
            job
            and job["kind"] == "test"
            and job["models"] == [spec["model"]]
            and spec["model"] in grant["models"],
            "test job must match a trained, locked model",
        )
        lock["artifacts"] = snapshot(self.root, spec["artifacts"])
        lock["receipt"] = receipt(args.receipt)
        self.data["lock"] = lock
        self.save("lock", selection=lock)

    def run(self, args):
        self.check()
        state = self.data
        require(state["scope"]["location"] == "local", "local execution not approved")
        require(not state["pending"], "resolve open decisions before running")
        require(not state["test_opened"], "holdout already opened, do not rerun or tune")
        review = state["review"]
        job = review["jobs"].get(args.job)
        require(job, "unknown job")
        kind = job["kind"]
        seconds = job["seconds"]
        if kind == "pilot":
            require(not state["lock"], "selection already locked")
            require(self.remaining > 0, "no pilot budget left")
            seconds = min(seconds, self.remaining)
        else:
            grant = state["permission"]
            require(grant and grant["version"] == review["version"], "current training permission required")
            if kind == "test":
                self.check("test")
                require(state["lock"]["spec"]["job"] == args.job, "wrong sealed job")
            else:
                require(args.job in grant["jobs"] and not state["lock"], "outside approved training")
                require(
                    not any(
                        r["job"] == args.job and r["version"] == review["version"] for r in state["runs"]
                    ),
                    "job already attempted, review and renew before any retry",
                )
        command = list(job["command"])
        command[1] = str(inside(self.root, command[1]))
        if command[0] == "python":
            command[0] = sys.executable
        else:
            command.insert(1, "--vanilla")
        token = uuid.uuid4().hex
        out = self.home / "runs" / token
        out.mkdir(parents=True, exist_ok=False)
        env = dict(
            os.environ,
            C2M_OUTPUT=str(out),
            C2M_KIND=kind,
            C2M_JOB=args.job,
            C2M_LIMIT_SECONDS=str(seconds),
            C2M_VERSION=review["version"],
        )
        active = dict(
            job=args.job,
            kind=kind,
            version=review["version"],
            id=token,
            started=now(),
            limit_seconds=seconds,
            command_sha256=fingerprint(job),
        )
        if kind == "pilot":
            state["spent"] += seconds  # reserve first, refund unused time only on clean accounting
        if kind == "test":
            state["test_opened"] = True
        state["active"] = active
        self.save("reserved", reservation=active)

        def started(pid):
            active["wrapper_pid"] = pid
            self.save("started", pid=pid, run=token)

        result = dict(status="interrupted")
        t0 = time.monotonic()
        try:
            result = supervise(command, self.root, out / "console.log", seconds, env, t0, started)
        except (KeyboardInterrupt, OSError, RuntimeError) as exc:
            result.update(error=type(exc).__name__)
            raise
        finally:
            elapsed = time.monotonic() - t0
            charged = seconds if result["status"] in {"timeout", "interrupted"} else min(elapsed, seconds)
            if kind == "pilot":
                state["spent"] = max(0.0, state["spent"] - seconds + charged)
            active.update(result, ended=now(), elapsed_seconds=elapsed, charged_seconds=charged)
            if result["status"] == "ok":
                try:
                    self.check_pin(review)
                    if kind == "test":
                        self.check_pin(state["lock"])
                    state["active"] = None
                    self.check("test" if kind == "test" else "review")
                except (ValueError, OSError, KeyError) as exc:
                    active.update(status="changed", error=str(exc))
            state["active"] = None
            state["runs"].append(active)
            self.save("finished", run=active)
        return active

    def apply(self, args):
        action = args.action
        if action in ("init", "scope"):
            self.change_scope(args)
        elif action == "status":
            self.ready(recover=True)
        else:
            self.ready(recover=action == "recover")
            if action in ("design", "review", "authorize", "lock", "run"):
                run = getattr(self, action)(args)
                if run:
                    return {"run": run, "remaining": self.remaining}
            elif action == "recover":
                item = self.data.get("active")
                require(item and args.verified_stopped, "verify no children remain before recovery")
                item.update(status="unconfirmed", ended=now(), charged_seconds=item["limit_seconds"])
                self.data["runs"].append(item)
                self.data.update(active=None, permission=None, lock=None)
                self.save("recover", run=item, evidence=string(args.message, "recovery evidence"))
            elif action == "deny":
                self.data.update(permission=None, lock=None)
                self.save("deny", reason=string(args.message, "reason"))
            elif action == "ask":
                question = string(args.message, "open question")
                self.data["pending"].append(question)
                self.save("ask", question=question)
            elif action == "resolve":
                require(self.data["pending"], "no pending decisions")
                self.data["pending"] = []
                self.save("resolve", receipt=receipt(args.message))
            else:
                raise ValueError("unknown study action")
        return self.summary()

    def summary(self):
        s = self.data
        review, design = s.get("review"), s.get("design")
        issue = None
        if design:
            try:
                self.check("test" if s.get("lock") else ("review" if review else "design"))
            except (ValueError, OSError, KeyError) as exc:
                issue = str(exc)
        return dict(
            project=s["scope"]["project"],
            access=s["scope"]["access"],
            spent=s["spent"],
            remaining=self.remaining,
            pending=s["pending"],
            blocked=issue,
            active=s.get("active"),
            design=design and design["version"],
            review=review and review["spec"]["mode"],
            jobs=list(review["jobs"]) if review else [],
            approved=bool(s["permission"] and not issue and not s["pending"] and not s["test_opened"]),
            locked=bool(s["lock"]) and not issue,
            test_opened=s["test_opened"],
            last=s["runs"][-1] if s["runs"] else None,
        )
