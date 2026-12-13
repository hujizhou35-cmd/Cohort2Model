# Methods, related projects and maintenance

[简体中文](methods.zh-CN.md) · [Home](../README.md) · [Verification](validation.md)

A model comparison is useful only if the researcher can trace the cohort, outcome, preprocessing, model, evaluation set and cost. Cohort2Model uses a small set of local checks and asks the host to write and test study-specific code after the researcher has chosen a route. The examples are separate from the Skill and provide no automatic approvals.

## What stays fixed and what is searched

| Stable checks in the package | Decisions made afresh |
| --- | --- |
| Permissions, decisions, file fingerprints and pilot accounting | Permitted locations, resource limits and what can be sent to tools |
| Patient and time checks, actual fitting and evaluation memberships | Population, timing, labels, missingness, transformations, validation and thresholds |
| Recalculation of common metrics and release file parity | Comparable literature, recent models, suitable implementations, cost estimates and uncertainty |

The [search protocol](../skills/cohort2model/references/evidence.md) asks for comparable studies, methodological work, emerging approaches, independent comparisons and official code. An authorized search happens inside the current host. It does not retrieve paywalled methods, guarantee source accuracy or give the Skill a live update service. Record retrieval date, version, source section and inaccessible details. Ask the researcher before revising an approved analysis.

## Methodological anchors

- [TRIPOD+AI](https://www.tripod-statement.org/) informs transparent reporting of clinical prediction studies. [PROBAST+AI](https://pubmed.ncbi.nlm.nih.gov/40127903/) helps assess quality, risk of bias and applicability. Using a checklist alone does not prove compliance.
- The [clinical cross-validation tutorial](https://ai.jmir.org/2023/1/e49023/) and [scikit-learn examples of leakage](https://scikit-learn.org/stable/common_pitfalls.html) motivate evaluating the complete pipeline. In the examples, training memberships travel with the matrices used for imputation, scaling and fitting.
- For [calibration](https://scikit-learn.org/stable/modules/calibration.html), examine whether probabilities agree with observed frequencies. For [survival concordance](https://scikit-survival.readthedocs.io/en/stable/api/generated/sksurv.metrics.concordance_index_censored.html), verify risk direction, comparable pairs and ties. An overall ranking score does not resolve calibration at a horizon. [Competing risks](https://www.bmj.com/content/377/bmj-2021-069249) require additional decisions.
- Use [pydicom pixel documentation](https://pydicom.github.io/pydicom/stable/guides/user/working_with_pixel_data.html) to distinguish stored pixels from calibrated physical values and account for decoding. [WFDB](https://wfdb.readthedocs.io/en/latest/io.html) is a possible reader for other waveform formats. The public waveform study here tests numeric CSV data.

## Where this fits among similar projects

The following public projects are useful references when designing a study. No code or weights from them are bundled. None is a required service.

| Project | What a researcher can take from it |
| --- | --- |
| [OHDSI PatientLevelPrediction](https://github.com/OHDSI/PatientLevelPrediction) | Define a target cohort, outcome, time at risk and validation data explicitly. Consider its established R workflow on OMOP records. |
| [PyHealth](https://github.com/sunlabuiuc/PyHealth) | Inspect how healthcare tasks, input formats and models fit together across clinical records, signals and images. |
| [MONAI](https://github.com/Project-MONAI/MONAI) | Evaluate modality-specific transforms and training workflows for medical imaging. Check the actual geometry and device requirements. |
| [pycox](https://github.com/havakv/pycox) | Compare neural time-to-event approaches when the endpoint, sample size and evaluation support them. |
| [AutoGluon](https://github.com/autogluon/autogluon) | Consider model search or ensembling after fixing splits, metrics and compute budgets. Audit internal preprocessing and model selection. |

The central design choice here is the conversation around those tools. The researcher can decline screening, prioritize a simpler model or change an outcome definition. The lead must reflect that choice in the code and verify actual execution. An author review and a separate worker review are recorded distinctly.

## Maintenance

Update the stable parts when host discovery or plugin manifests change, an interpreter or dependency changes behavior, a check misses an error, or current methodology invalidates a recommendation. Verify source links and supported versions at release. Use a synthetic regression test for a newly discovered defect, compare both install forms, and repeat affected client studies when behavior changes. Preserve prior study environments and decisions separately.
