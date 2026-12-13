# Models, resources and fair comparison

## Connect the recommendation to the cohort

Start with a defensible reference. Compare sample size and event count at the patient level, predictor dimension, missingness, clustering, follow-up, possible nonlinearities, information in raw inputs, transportability, latency, audit needs, deployment and hardware. Give each candidate a role and a concrete reason to spend time on it. Check new methods in the current literature and actual package documentation. The following are examples, not a fixed menu.

| Setting | Plausible routes | What would change the decision |
| --- | --- | --- |
| Tabular classification or regression | Regression with prespecified nonlinear terms or shrinkage, boosted trees, ensembles, verified tabular neural or pretrained models | Events and independent observations, missingness, rare levels, calibration, cost of inference and validity of pretraining |
| Censored time to event | Cox with assumption checks, flexible survival models, survival forests/boosting or validated deep survival methods | Estimand, delayed entry, proportional hazards, censoring distribution, follow-up at target horizons, competing risks |
| Signal or image | Extracted features, frozen encoders, smaller convolutional networks, fine-tuning or full training | Label alignment, effective patient count, memory per batch, domain gap, allowed calibration and shortcut features |
| Multimodal | Early combination, intermediate representations, late fusion, explicit fallback | Paired denominator, missing patterns, required inputs at prediction time and extra benefit on the same people |

Recommend Python for integrated preprocessing, device libraries and most ML pipelines. Offer R where a validated statistical model, survival analysis or imputation procedure suits the question better. For an existing codebase, respect its language. Explain the tradeoff and confirm any substantive choice or dependency cost.

## From measurement to a budget

1. Ask which machine and device are allowed. `C2M machine` reports local CPU, storage, Python, selected packages, optional `psutil` memory and available NVIDIA tooling. Check the actual framework, driver, RAM, usable VRAM, disk, data loading, quotas and competing processes. Null means unknown. Free GPU memory is not measured peak usage.
2. Use a reviewed bounded development-only pilot on a representative small subset with the intended shapes, precision and preprocessing. Set thread and worker caps in code. Observe initialization, steady-state batch or fit time, I/O, resident memory and device peak allocated/reserved memory. Use framework synchronization and counters where appropriate. The supervisor samples summed descendant RSS when possible. It may double-count shared memory or miss short peaks. No test evaluation or selection by pilot score.
3. Estimate a range per feasible combination. Account for preprocessing repeated within folds, model fits, seeds, trials, inner and outer folds, early stopping, calibration, refit and inference. Include one-off costs explicitly. Parallel time depends on actual contention, available memory and scheduling. Do not multiply all menu options as if they were approved.
4. For remote alternatives compare whether workloads fit and what was measured on each device. A local CPU may suffice. For larger training, compare suitable GPUs such as a 4090 or the appropriate memory variant of an A100 when relevant. Do not assume a speedup from the model name. Check transfer and storage approval, usable VRAM headroom, precision, interconnect, regional availability and reproducibility. Mark unmeasured devices as estimates.
5. With permission, look up live rates on the provider's own page. State date, region, currency, instance, GPU count, billing units, interruption risk, storage, transfer, setup and teardown assumptions. Cite the offer. When absent, give a formula and leave the cost unknown. A recommendation grants no authorization to create, reserve, transfer or pay.

`C2M estimate workload.json` sums serial compute intervals. The following fictional time range covers 12 fits with no price claim.

```json
{
  "device":"example CPU", "basis":"illustrative timing range",
  "rows":[{"name":"one approved route","folds":3,"seeds":2,"trials":2,
           "low_seconds_per_fit":15,"high_seconds_per_fit":30}]
}
```

Optionally add a verified `quote` object with `provider`, `date`, `region`, `currency`, `url` and numeric `per_hour` for that entire device configuration. The calculator multiplies hours by that rate. It does not verify a quote or account for other fees.

## Put one decision before the researcher

Show a short table of approved preprocessing candidates, model names, parameter ranges, validation design, fit totals, location, budget, time, storage, primary metric, tie rule and review state. Specify what is excluded and when to stop. Ask whether to run one, several named alternatives or none. The lead records their actual response. If a new model, new site or changed budget appears, clearly distinguish it from the original plan and ask first.

## Interpret results

- Compare complete pipelines on identical development assignments with equivalent information and a justified tuning budget. All learned transformations, calibration, resampling, imbalance handling and threshold choices stay inside development. Use nested validation when estimating a tuned procedure's performance without an independent evaluation. Preserve training versus evaluation times and memberships.
- For binary outcomes, check discrimination (including precision-recall for sparse positives), prevalence, calibration curves, calibration intercept/slope where estimable, Brier score and decision-specific threshold performance. AUC alone cannot establish useful probabilities. For multiclass declare averaging, class ordering and class-specific uncertainty.
- For continuous outcomes report MAE and RMSE in the original units, bias, residual patterns, tails and intervals. Specify weighting when people contribute multiple measurements.
- For time-to-event data state the horizon, follow-up, numbers at risk and censoring assumptions. Report an appropriate concordance measure and time-specific discrimination, calibration and prediction error when support permits. Check the censoring distribution and time support for weighted estimators. Avoid extrapolating an unsupported horizon. Respect competing events.
- Show paired differences, confidence intervals and clinically meaningful thresholds when estimable. Resample at the independent unit, often the patient or cluster. Describe site, time and subgroup limitations. Report failed fits and excluded cases. Prefer the prespecified simpler option or report a tie when the improvement is uncertain. Avoid post-hoc threshold optimization on sealed data.

Lock preprocessing, hyperparameters, model, inference policy and decision threshold using development evidence. If approved, evaluate once on the sealed set. Do not iterate on those results. Label internal development, temporal testing, independent external validation and clinical use accurately. See [calibration guidance](https://scikit-learn.org/stable/modules/calibration.html) and [concordance conventions](https://scikit-survival.readthedocs.io/en/stable/api/generated/sksurv.metrics.concordance_index_censored.html).
