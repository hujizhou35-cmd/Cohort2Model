# Cohort, timing and outcomes

## Establish the decision point

Finish one sentence with the researcher. “For **whom**, using information available **when**, predict **what** over **how long**, to inform **which action**?” Pin the deployment setting, intended sites and new versus returning patients. Separate model development, validation of an existing frozen model, updating and exploratory work. For validation, obtain the exact model release, transformations, output definition and locked thresholds. Do not retrain a validation-only model.

Draw the actual sequence, including delays. In a hospital example, arrival, specimen collection, report availability, prediction, intervention, event, last contact and data close are all different. A specimen drawn before prediction may be unusable if the result appears later. Ask which clock, zone, boundary rule, reporting delay and correction history apply. Resolve conflicting dates with the source owner. Separate target construction from feature extraction. Exclude identifiers, proxies and care decisions revealing the future unless the intended decision explicitly occurs later.

## Reconstruct the denominators

- Inspect the permitted codebook, schemas, files and data source versions. Identify patient, encounter, specimen, series and window keys. Validate uniqueness, duplicate exports, repeated visits, site-specific coding and join cardinality. Do not assume different IDs mean different people. Record suspected cross-ID duplicates without guessing identity.
- Keep an ordered flow with incoming people, episodes, rows, events and reason for each exclusion. Reconcile counts before and after joins. Show overlapping reasons and whether counts are sequential. Flag sparse labels, missing follow-up, shifts by site/time and subgroup coverage.
- Define patient/group, site, temporal or combined splits before data-dependent choices. For new patients, assign the patient and linked duplicates first, then derive windows or slices inside that group. For forward prediction, ensure historical labels were observable before validation and prevent overlapping horizons from carrying information forward. Preserve a genuine external cohort for its intended use.
- Restrict exploratory summaries and learned decisions to development data. For a sealed set use only authorized integrity and split metadata. Keep its labels and values physically separate when feasible.

## Produce a field dictionary

For **each** field report original name, plain meaning or “unknown”, grain, source, storage versus scientific type, unit, valid codes, timestamp of availability, missing encodings and counts, representative aggregate range/frequencies when permitted, role, proposed transform, reason and confidence. Clearly distinguish facts, inferred semantics and questions. Avoid raw rare values and small disclosive cells. Document field provenance up through derived features.

`c2m.py table raw/cohort.csv --id patient --missing -99` summarizes approved small CSV/TSV/XLSX inputs. Supply a code only after its meaning is confirmed. Use `--sheet` when needed. The command checks field widths and formulas, gives observed types, finite numeric summaries and repeated ID counts. It reads one file into memory. It cannot infer clinical semantics. Use project code for large tables, column-specific missing codes, linked dates, precision/leading zero issues, categorical levels and missingness patterns. Keep original files unchanged.

## Resolve ambiguity by outcome

| Task | Clarify before committing | Checks that change the analysis |
| --- | --- | --- |
| Binary or multiclass | Positive class, target adjudication, horizon and how a negative is known | Check coding, mutually exclusive labels, insufficient follow-up, imbalance and the decision threshold's intended use. Never silently mark an unknown outcome negative. |
| Continuous | Units and conversion source, measurement protocol, horizon, lower or upper detection limits | Plot or summarize tails and paired units. Distinguish valid extremes, censored measurements and entry errors. Verify conversions with known examples. Retain valid extremes or offer sensitivity analyses. |
| Time to event | Origin, entry, event codes, competing events, last contact, administrative cutoff and target times | Reconstruct duration from dates. Flag events before entry, after cutoff or after last known follow-up. Report risk sets, events and censoring by horizon. Resolve zero durations, delayed entry, competing events and informative loss before choosing a simple model. |

For a right-censored study, verify exactly what an absent event date means. A person observed event-free for 60 days is not known to be event-free at day 365. A ranking score is different from a calibrated probability at day 365. If death prevents the studied event, decide whether the goal is a cause-specific rate or real-world cumulative incidence. Choose estimation and evaluation accordingly. Do not coerce competing events into an ordinary binary negative or pretend independent censoring is guaranteed.

### Before opening a survival holdout

**Rehearse the model handoff before seeking approval.** Use a separate synthetic fixture, the actual CLI entry points and two different, initially empty output directories. Set `C2M_OUTPUT` to the first for fitting. Copy the resulting model and preprocessing state to the fixture's locked folder, verify their hashes, then start a fresh evaluation process with `C2M_OUTPUT` set to the second. Pass a separate, explicit model input such as `--model=locked/model.rds`. The evaluation output directory starts empty on every job. A single-process test or two commands sharing one directory can hide this error.

Check that a missing model fails before any outcome access. With the synthetic locked model present, require predictions for every evaluation subject, observed fit IDs, a reproducible metric and the expected report in the second folder. Use enough numeric precision for ties and risk scores to survive serialization. Before real evaluation check the approved command, model location and hash without reading evaluation data. Resolve failures on the fixture first.

Budget prediction, time-dependent scoring, calibration, resampling and writing artifacts separately. On **newly generated, unrelated synthetic rows**, exercise the exact evaluation code, packages and intended number of resamples or time a representative block and include overhead and uncertainty. This is a software test, not permission to probe the study. Do not time any step on protected records without a pilot grant. If no credible estimate fits the cap, show the tradeoff and ask before opening the holdout.

After a single authorized prediction pass, persist the approved audit trail and a protected, immutable evaluation snapshot before optional expensive uncertainty calculations, if permitted. Predefine how to handle interruptions. Never reopen, refit or tune on an exposed holdout. Distinguish a missing interval from an unavailable primary evaluation and do not fabricate missing results.

## Cleaning and design choices to put on the table

1. **Eligibility and duplicates.** Present clinically justified restrictions, a reproducible index visit rule, repeated-measure designs or retaining one measurement per decision. Quantify who changes groups or disappears.
2. **Missingness.** Distinguish unmeasured, not applicable, unavailable at prediction, acquisition failure, lost follow-up and unknown labels. Show pattern by site, time and outcome where allowed. Ask why data are absent. Consider complete cases with defensible assumptions, train-fold median/mode, missing indicators when transportable, native missing handling, iterative/multiple imputation, or nonlinear imputation such as a random forest. Explain runtime, stability, handling on a new patient and uncertainty. Never use downstream labels to fill predictors at prediction time. For multiple imputation specify fold construction, pooling and how prediction for a new case works.
3. **Units and unusual values.** Compare source verification, prespecified correction, retaining with robust loss, medically justified capping and sensitivity analysis. Avoid automatic row deletion by percentile. Fit learned thresholds on training data.
4. **Features.** Retain a prespecified set when feasible. Compare no additional screening, clinical restriction, regularization, dimension reduction, stability filters, or a wrapper such as Boruta. Explain all-relevant versus parsimonious goals, instability with correlated variables and cost. A decision to skip selection rules out an unapproved substitute. Fit any supervised screening inside the training fold.
5. **Complexity.** Consider available events, distinct patients, missingness, candidate degrees of freedom, validation precision and expected deployment shift. Discuss shrinking the model, collecting more observations or limiting the question when signal is scarce. Do not promise generalization from a fixed events-per-variable rule.

For reporting see [TRIPOD+AI](https://www.tripod-statement.org/). For quality, bias and applicability use [PROBAST+AI](https://pubmed.ncbi.nlm.nih.gov/40127903/). A [guide to validation with competing risks](https://www.bmj.com/content/377/bmj-2021-069249) discusses how the estimand changes evaluation.
