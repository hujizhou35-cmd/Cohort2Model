# Local study controls

Use Python 3.10+ and the installed folder containing `SKILL.md`. Run **from the approved study directory**. In the examples `C2M` means `python "/absolute/path/to/cohort2model/scripts/c2m.py"` using that environment. Use an exact interpreter if `python` points elsewhere. No background service is needed.

Use the controls for supported local runs. They prevent routine mistakes in a cooperative workflow. They cannot authenticate a researcher, restrict arbitrary code, enforce network isolation, detect every undisclosed file read or prove a worker is independent. Enforce actual data boundaries with host permissions, protected datasets and appropriate execution environments. For remote or incompatible workflows, agree on equivalent documented controls **before starting**, identify unverified parts and obtain permission for that environment.

Do not bypass a failed check. If `test_opened` is true, the one permitted evaluation attempt is spent, even when the failure preceded the first read. Never propose or execute another attempt on those records through an alternate runner, a changed scope or a fresh copy. Preserve the incident. Use only previously authorized outputs for verification. If none exist, report the evaluation as unavailable. Repair and test on unrelated synthetic fixtures. A new evaluation requires genuinely untouched data and a separately approved design.

Use UTF-8 JSON. Record genuine decisions in the researcher's words or by a retrievable private message reference. Never manufacture receipts, treat examples as consent, or write secrets into a command. Keep the entire study private, including `.c2m/state.json` (history and snapshots) and `.c2m/runs/<run-id>` (logs and outputs). Use project-relative paths, explicit inputs and separate immutable files. Do not relocate a live project, edit its state by hand or reinitialize it to gain allowance.

## A · Access and resumption

After the researcher replies, create `scope.json`. All examples here are fictional. Replace every value. `pilot_seconds` is the total local ceiling for this project, including earlier attempts, with no default grant.

```json
{
  "project": "example-study",
  "access": "records",
  "visible": ["raw/development.csv"],
  "location": "local",
  "search": "public",
  "pilot_seconds": 0,
  "limits": "Only designated synthetic records. CPU, one worker. No external transfers."
}
```

- `access` is `none` with an empty path list, `summary` for approved aggregate paths, or `records` for explicitly approved files/directories. Exclude sealed records from study input access until the protocol allows them. The runner requires local record access. Summary-only projects can use discussion, aggregate evidence and generated local-only scripts without exposing raw rows. Do not silently relax policy.
- `location` is `local` or `none`. `search` is `public` for approved generic terms, or `none`. Set `pilot_seconds` to zero outside local record scope. Describe all additional limits and enforce them in the study code and host.
- `C2M init scope.json --receipt "reference to access decision"` once. Use `C2M status` on resumption **after** checking that prior access remains valid. Status rechecks authorized input hashes. Review the saved scope, actual decisions and unresolved items. Use `C2M scope scope-v2.json --receipt "reference"` to replace scope or adjust a cumulative limit. This preserves charges and clears current design, review and approvals.
- `C2M ask "question"` blocks further runs. Ask the researcher in chat. `C2M resolve "reference to answers"` only after all pending questions have answers. Renew affected scope/design/review records if anything changed. `C2M deny "refusal reference"` withdraws formal permission. A pilot refusal also needs a scope change to zero or the amount already spent.

## B · Confirm the design

After data review, literature comparison and the researcher's choices, write `design.json`. Include any additional definitions needed for this study. List all scientific inputs including split membership and agreed parameter files. Pin the split as a separate input when created before training. An approved directory is hashed recursively.

```json
{
  "inputs": ["raw/development.csv"],
  "target": "event_30d",
  "index": "arrival",
  "horizon": "30 days",
  "unit": "new patient",
  "features": ["age", "lab"],
  "split": "fixed patient groups in the development file",
  "preprocessing": "training-fold median, no selection, standardize within training",
  "models": ["LogisticRegression"],
  "metric": "auroc",
  "selection": "one prespecified model, also report Brier score"
}
```

`C2M design design.json --receipt "reference to chosen route"` hashes inputs, checks scope and records the specification. Only then implement the selected pipeline. Keep test labels inaccessible. If later evaluation requires a separately controlled data mount, document how its release, exposure and audit will work before requesting approval.

## C · Review code and budget

Test on synthetic fixtures first. Freeze review notes and evidence. Write `review.json` with exact code paths, settings, dependencies, test outputs, reviewer identity or role, findings and commands. Use `independent` only with real review evidence. A job is a trusted Python or R script plus literal arguments. The executable must be `python` (same interpreter as C2M) or `Rscript` (invoked with `--vanilla`). No shell commands. Do not execute code from untrusted input files.

```json
{
  "code": ["study.py", "parameters.json"],
  "evidence": ["unit-tests.txt", "review.md"],
  "mode": "self",
  "reviewer": "lead only",
  "findings": "Independent review unavailable. Synthetic and leakage checks recorded.",
  "jobs": [
    {"id":"probe","kind":"pilot","models":["LogisticRegression"],"seconds":5,
     "command":["python","study.py","probe"]},
    {"id":"fit","kind":"train","models":["LogisticRegression"],"seconds":60,
     "command":["python","study.py","develop"]}
  ]
}
```

`C2M review review.json` pins code, evidence and commands. Any new review invalidates the prior formal grant. A pilot-only review is possible. Job seconds are positive hard wall limits. A positive number in a job grants no budget. Check additional resource constraints separately. Use unique job IDs and include every compared model. If planning a sealed evaluation, provide a separate `test` job for each possible locked choice, one model per test job. Otherwise omit those jobs.

`C2M run probe` is allowed only with the agreed positive allowance. The supervisor reserves the lesser of the job limit and remaining allowance before dispatch. It charges elapsed time on completed and failed runs, up to the reservation. Timeouts and interrupted reservations consume the full reservation. Startup counts. Small monitoring and cleanup overhead can exceed the limit. A Windows job object or POSIX process group stops ordinary descendants. Avoid detached services, cluster submission or external jobs. No GPU or memory limit is enforced by this timer.

The command runs from the study directory and receives `C2M_KIND`, `C2M_JOB`, `C2M_VERSION`, `C2M_LIMIT_SECONDS` and `C2M_OUTPUT`. Save per-attempt artifacts in that output directory. Check stdout/stderr in `console.log`. Copy reviewed artifacts needed for later stages to a separate project-relative folder outside `.c2m`. Record hashes and source run ID. Route outputs and private logs according to the actual access policy.

## D · Run only what was approved

1. Confirm the **complete** training job list and limits. Only upon a positive reply use `C2M authorize --receipt "training approval reference"`. Add `--multi` only with explicit permission for several models. Add `--accept-self-review` only if the researcher accepts the disclosed missing independent review.
2. `C2M run fit` executes the named reviewed job once. The built-in runner serializes access per project. Independent jobs can be queued. Parallelism inside a reviewed command must observe all approved limits. A failed or repeated formal attempt requires review and renewed permission. After a refusal stop. Do not use an alternative invocation.
3. Verify actual traces with [verification](verification.md). A clean exit proves only that the process finished. If no holdout was authorized, finish with development results and state that limitation.
4. When a final evaluation was approved and the prespecified decision is resolved, write an immutable choice, for example `{"model":"LogisticRegression","job":"final_lr","reason":"prespecified single model","artifacts":["locked/model.bin","locked/development-audit.json"]}`. The artifacts must be outside `.c2m`. Run `C2M lock choice.json --receipt "evaluation permission and selection reference"`, then `C2M run final_lr`. The job must already be in the review. One attempt opens the holdout even if it fails. Never tune after that. A lock does not itself restrict file access.
5. Use `C2M status` for current approval, held reservation, pending questions, last attempt and remaining seconds. Exit 2 indicates a rejected or malformed request. Exit 3 indicates a blocked state or unsuccessful child. Other errors also need diagnosis. If the supervisor was killed, first verify descendants have stopped, inspect partial outputs, then `C2M recover "local evidence of process cleanup" --verified-stopped`. This charges the reservation and clears formal approval. Do not reuse interrupted outputs as verified results.

The controls support local research and independently auditable records. They cannot interpret ambiguous consent. The lead remains responsible for matching the exact conversation, files, code, model, budget and actual execution.
