# Verification loop and data contracts

Use `C2M` as defined in [local controls](controls.md). These checks operate on **explicitly supplied local JSON files**. They do not consult access settings for standalone arithmetic and audit commands. Check permission first. IDs, predictions and diagnostic messages may be sensitive. Keep them in the approved environment and return only permitted aggregate results.

## What to prove

1. Freeze the design, membership and applicable codebook outside the pipeline under test. Write tests for a valid miniature, a wrong unit, a post-index value, a missing endpoint, duplicated people, an unseen category and each relevant timing or modality failure. For supervised preprocessing inject an evaluation-only extreme and verify the fitted statistic is invariant.
2. Before fitting, validate actual rows and feature availability against the fixed split. After fitting, capture members passed through each learned operation and the actual outputs at the point of use. Include imputation, scaling, filtering, sampling, embeddings, calibration, early stopping and tuning as applicable. Audit each inner and outer split separately. Keep validation used for tuning out of final performance estimates. See [scikit-learn leakage examples](https://scikit-learn.org/stable/common_pitfalls.html) and this [clinical cross-validation tutorial](https://ai.jmir.org/2023/1/e49023/).
3. Record observed columns, transformations, settings, times, subject counts, failures, seeds, software versions, environment and hashes. Verify the actual response vector against the source endpoint and the intended observation window. Programmatic equality of a label name cannot validate its meaning. Compare learned parameters with an independent calculation on a small fixture. If the researcher skipped selection, inspect for substitutes, including implicit top-k, importance cutoffs or unapproved univariate tests.
4. Distinguish program failure, scientific mismatch and missing evidence. Fix a technical issue, add a failing regression case, then rerun that case and adjacent checks. If an issue requires a new study choice, alters an authorization or persists without an explainable fix, stop the affected step, report the evidence and ask. Never change the endpoint, cohort, metric, split or budget simply to make a check pass. Repeat independent review when the implementation changes.

## Split and run evidence

Use opaque **strings** as IDs. A row ID identifies one prediction occasion. A patient ID can repeat. Use numeric offsets on one documented clock or timezone-aware ISO timestamps. `available` means latest availability among the actual features, not the time a specimen was taken. Check each feature's timestamp in the project code.

Example `fold.json`, written **before** fitting from the approved assignment:

```json
{
  "task":"binary", "model":"LogisticRegression", "target":"event_30d",
  "index":"arrival", "horizon":"30 days", "metric":"auroc", "phase":"development",
  "features":["lab"], "split":"new-patient", "train":["a","b"], "evaluate":["c","d"],
  "sealed":[], "fit_steps":["median","model"]
}
```

Corresponding `trace.json`, assembled from observations at execution, with deliberately tiny fictional data:

```json
{
  "task":"binary", "model":"LogisticRegression", "target":"event_30d",
  "index":"arrival", "horizon":"30 days", "metric":"auroc", "phase":"development",
  "features":["lab"],
  "records":[
    {"id":"a","patient":"p1","cutoff":0,"available":-15},
    {"id":"b","patient":"p2","cutoff":0,"available":-2},
    {"id":"c","patient":"p3","cutoff":0,"available":-1},
    {"id":"d","patient":"p4","cutoff":0,"available":-3}
  ],
  "fits":{"median":["a","b"],"model":["a","b"]}, "evaluated":["c","d"],
  "predictions":[{"id":"c","actual":0,"score":0.25},{"id":"d","actual":1,"score":0.7}]
}
```

- `C2M audit fold.json prefit.json --preflight` checks the definition, proposed steps, actual input records, split and times. The prefit file has the same contextual fields and records as the trace. Omit fits, evaluated and predictions. This cannot verify training.
- `C2M audit fold.json trace.json` additionally checks observed fit members per operation, evaluation and prediction membership and returns recomputed metrics. Never synthesize observed members by copying the planned list. Capture index arrays alongside matrices, with joins and ordering verified. Use `fit_subsets` in the plan for a prespecified stage fitted to a strict subset, e.g. `{"calibrate":["a","b"]}` keyed by stage name. The model stage must be called `model`.
- For `new-patient` with nonempty sealed IDs in development include `sealed_patients` as a list of distinct corresponding protected patient aliases. Verify the mapping separately. For `forward`, include `label_ready` per train record. All training outcomes must precede the first evaluation prediction. Check enrollment/lookback overlap in project code. For `phase` of `final`, evaluate exactly the sealed IDs.
- For a linked modality add `visit`, `source_visit` and `source_patient` to each linked record. Use `C2M match pairs.json` before fusion. Example `{"clinical":[{"id":"a","patient":"p1","visit":"v1","cutoff":0}],"sources":[{"id":"a","patient":"p1","visit":"v1","start":-9,"end":-2,"available":-1}],"lookback":10}`. Use seconds with ISO dates. Without `--file-keys` only the manifest and clinical table are checked. With embedded keys use `C2M match pairs.json --file-keys participant visit`, replacing the column names. Each source needs a `file` path within record scope. This checks every data row of small CSV/TSV or single-sheet XLSX inputs. For DICOM, check the actual header against an approved mapping. Count missing modalities separately. Resolve one-to-many joins before this check.
- `C2M metrics predictions.json --task binary` expects just the array of predictions. For binary use 0/1 actual values and probabilities, for `regression` continuous actual and predicted values in the same units, for `survival` positive `time`, `event` 0/1 and `score` with higher indicating earlier failure. Harrell C gives half credit for tied risks and treats an event as preceding a censoring at equal time. For unsupported tasks use `task: other` in the audit, supply prediction IDs and implement suitable independent metric checks. Checks with no comparable pairs or a single binary class need a reported limitation.
- These are focused invariants. They do not check all forms of bias, raw membership provenance, changing clocks, hidden transformations, repeated-resampling multiplicity, model internals or the truth of a stated endpoint. Use additional project-specific checks for these cases. Compare reported and recomputed metrics with an explicit tolerance. Never call a missing check a pass.

## Handoff

Return the exact rerun order from raw input through final metrics. Include versions, field definitions, cohort flow, approved decisions, split hashes, search log, code, runtime and metric evidence, reviewer findings, failed and omitted attempts, resource use and limitations. For cross-language steps preserve ID strings, factor references, missing codes, row order, timezone, risk direction, scaling, censoring conventions and saved fold assignment. Compare one actual matrix and outcome vector across the boundary. The same seed in two languages does not guarantee the same partition.
