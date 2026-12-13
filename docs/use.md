# Working with a cohort

[简体中文](use.zh-CN.md) · [Home](../README.md) · [Installation](install.md)

## The first exchange

You can ask for discussion only. No file is needed to describe a research question.

> I want to predict readmission within 30 days of discharge. Start with a plan. You may see a data dictionary and institution-approved aggregate counts only. No record-level access or pilots. Public literature queries may use the condition, timing and endpoint. Ask which clinical choices are unresolved.

The assistant should clarify the population, intended use, patient or encounter unit, time of prediction, label, horizon, measurement availability and follow-up. For an executable study, also agree on who can see the data, file locations, allowed public search terms, permitted output, compute and the cumulative pilot limit. These choices apply to this project alone.

| Permission | What it allows |
| --- | --- |
| Discussion only | Use your description, without inspecting the project. |
| Summaries only | Work from approved summaries. If allowed, supply code for a controlled local process that returns only checked aggregates. |
| Design and programming | Generate the chosen pipeline and test it with unrelated synthetic inputs, within agreed file permissions. |
| Local resource probe | The lead may measure a small approved development subset, within a cumulative limit. Failed attempts count. |
| Formal training | Only the specifically approved jobs, parameters, location and budget. Multi-model comparison needs explicit agreement. |
| Sealed evaluation | A single authorized evaluation after development choices are locked. The same holdout cannot be used to refine the model. |

Record-level access does not imply permission to transfer, publish, rent, train or spend. The host may send file contents and tool responses to an external model. If that is prohibited, do not grant the host record access. Account for subagent context, search queries, filenames, file previews, DICOM headers, embedded annotations, free text, small cells, logs and backups. Work in a private project directory outside the Skill. Keep protected evaluation labels separately controlled.

## What a useful decision looks like

Suppose a lab was collected before prediction but reported afterwards. First determine the intended clock. If the report was unavailable, the measured value cannot enter that prediction. Consider predictors already available, a justified missingness rule or a different prediction time. Moving the prediction time changes the study and needs your decision.

For values genuinely missing at prediction, compare train-fold median/mode, a model that can use missing data, iterative or random forest imputation, multiple imputation and complete cases when defensible. Discuss the reason for missingness, information available at inference, stability and extra work. A compact set of clinically prespecified predictors can be retained without screening. Compare that route to regularization or a wrapper such as Boruta when useful. No hidden selector should replace the route you declined.

Ask for a table of similar studies and recent candidate methods with dates, direct links, accessible sections, study size, workflow, validation and transfer limits. When a full text, current package or journal metric cannot be checked, the assistant should say so. New literature is sought during the study. The installed Skill itself does not update automatically.

## Before committing compute

The lead should explain why a statistical model, machine learning or deep learning is worth testing here. Review the total number of fits, metric, thresholds, validation and tie rule, hardware, actual measurements, unmeasured assumptions and expected cost. Make the cumulative time limit explicit. You can choose zero pilots, one model or several named alternatives. For example:

> Keep the variables we agreed on. Skip selection. Compare the regularized baseline and the tree model on the same development folds. Show me time and memory estimates. Do not start formal training until I approve the exact list.

A report of self-review means no independent reviewer was available. Before formal training the lead should repeat this limitation and request acceptance. Ask to see the actual independent review evidence when available. When a pilot reaches its limit, choose whether to stop, approve a new cumulative limit or change the design. A large training estimate is a reason to discuss options. It does not authorize rental.

## Review and resume

Ask for raw-to-analysis provenance, counts before and after exclusions, a field dictionary, decisions with sources, environment and seed, scripts, frozen patient split, tests, reviewer findings, failed attempts, prediction files and independently recalculated metrics. For multimodal comparisons, ask for both available coverage and paired performance.

The [control guide](../skills/cohort2model/references/controls.md) describes the local record and commands. Check `status` only after confirming that access remains valid. A changed input, method, script or review requires checking and refreshing the affected approvals. A supervisor cannot prove a message is genuine or stop scripts launched outside it. Use host, account and storage controls for real isolation.

**Reproducing a result after a one-time evaluation.** If `test_opened` is true, the evaluation was used, including an attempt that failed before writing results. Where authorized, compare the locked files and use `audit` on the saved plan and trace to recompute metrics. If predictions are missing, state what is unavailable. Never copy the cohort, reinitialize a project or switch runners to get another attempt. Test code changes with unrelated simulated data. A new evaluation needs untouched participants and a separate approved design.

Do not attach private logs, data or patient screenshots to a GitHub issue. A minimal synthetic example, version, client and sanitized error are usually enough.
