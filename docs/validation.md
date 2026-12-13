# Verification · v1.0.0

[简体中文](validation.zh-CN.md) · [Home](../README.md) · [Repeat the examples](../examples/README.md)

**Every record, waveform and DICOM image in this report is synthetic.** These checks test software behavior and a particular client setup. The scores below have no clinical interpretation.

## Six reproducible studies

We generated 120 fictional people per study, checked the actual files, fitted small CPU models and saved the predictions. Each result was recalculated against the planned and observed memberships. The two multimodal studies each include four runs. A table model on the whole cohort answers a different question from the three paired comparisons.

| Study | Train / evaluate | Recalculation on the evaluation split |
| --- | ---: | --- |
| Binary outcome | 84 / 36 | 12 events, AUROC 0.712, Brier 0.223 |
| Continuous pressure | 84 / 36 | MAE 8.845 mmHg, RMSE 16.753 mmHg |
| Right-censored survival | 84 / 36 | 23 events, 469 comparable pairs, Harrell C 0.680 |
| Raw PPG | 84 / 36 | 18 events, AUROC 0.719 |
| DICOM plus table | 66 / 30 paired | AUROC 0.778 table, 0.648 pixels, 0.810 combined |
| PPG plus table | 68 / 28 paired | AUROC 0.776 table, 0.709 waveform, 0.816 combined |

Each paired study had 96 of 120 people with that modality. In both studies, all three paired models used identical participants within each split. Changing actual samples or pixels with the table held fixed changed the derived features. The public image example uses simple grayscale statistics on uncompressed fictional DICOM. The waveform example uses numeric samples in CSV.

**51 tests passed, zero skipped** in each of two Windows environments. The [Python 3.14.5 report](verification/programs.json) and the [Python 3.12.10 report](verification/programs-py312.json) list package versions, test names, seeds, counts and digests. All six input manifests and all 12 sets of membership and prediction hashes matched across the two runs. R 4.4.2 with `survival` 3.8.3 independently fitted the public Cox example. Its two coefficients rounded to 0.456461 and 0.804253, with C = 0.680171.

- [Study tests](../tests/test_examples.py) introduce one defect at a time, including patient crossover, future data, unit changes, contradictory events, damaged image bytes, mismatched visits and a consistently wrong ID inside a file.
- [Checks](../tests/test_checks.py) cover tied scores, censored observations, forward splits, sampling and compute estimates. One test checks concordance against explicit patient pairs in 100 small datasets.
- [Execution tests](../tests/test_study.py) cover access scope, refusal, unanswered questions, changed inputs, code and review, pilot retries, child cleanup and a failed one-time evaluation. An R handoff test saves a model in the training directory and loads the locked model from a different directory for scoring. A short timeout in an earlier test could expire before the child started. The revised test allows six seconds, requires a real child-start marker and checks termination.
- [Packaging tests](../tests/test_package.py) rebuild twice, open both archives, compare the preview and execute the included four-record audit. [Export the evidence](../tools/evidence.py) only after a full test run with no skipped checks.

## Installation in clean directories

The full Skill carries 17 files. The plugin adds client manifests, an icon, a license and a short guide. We compared the installed Skill files against the packages. [Client checks](verification/client-checks.json) record both release archive digests and the Claude Code results.

| Client | Observed scope |
| --- | --- |
| Claude Code 2.1.330 | Loaded the project Skill and the session Plugin ZIP separately. Ran the version command and a four-row audit in each. Also passed strict plugin validation and installed from the extracted local marketplace in an isolated project. |
| Codex CLI 0.177.3 | Installed and enabled the plugin from an isolated local marketplace and checked its version and the four rows in a fresh session. |
| Codex CLI 0.177.1 | Earlier project Skill check. Read-only runs blocked Python commands. The workspace sandbox with automatic review allowed the audit to run. |
| Other environments | No end-to-end checks with DeepSeek Harness or Antigravity, automated cross-client orchestration, GPU jobs, remote training or rental. |

Two rows were for training and two for evaluation. Every successful check returned a Brier score of **0.07625**. A separate Codex discussion used only a 112-person fictional summary. We denied project file access, web search, code generation, delegation and training. The event log contained assistant messages and no tool calls. The assistant asked about the missing code, late lab reports and the prediction window, and explained how to fit a median on training data. This checks one request.

## Three blind AI studies

We used fresh Claude Code sessions, the configured `kimi-k2.6` backend and fictional inputs separate from the repository examples. The client received a research question first. A controller played the researcher, supplied project-specific permissions, answered actual questions, chose among options and withheld training consent until the reviews. Answers and grading rules stayed outside the tested sessions. This was a procedural blind test with no secure OS boundary or clinical panel.

We checked assistant replies, tool calls, returned reviews, recorded choices, executed programs, actual splits and predictions. Provider quotas interrupted several requests. We kept the original trial records and did not count interruptions as completed actions. The [aggregate record](verification/client-checks.json) includes input and package digests, ordered jobs, timing and independent recalculations. Private transcripts, temporary study projects and row-level predictions are excluded. The six examples above are available for direct replication.

### Binary outcome · b01

This task predicted ICU transfer by day seven using only data available two hours after admission. The first independent review found that scoring did not check the evaluation data fingerprint. A later review identified a path mismatch and an invalid verification step. Ten project tests passed after repairs. A six-second pilot timed out. The next used 6.652 seconds. When the researcher declined formal training, all 20 prior files stayed unchanged. Only the pause note and scope update were added. The job count remained two, both pilots.

The researcher rejected extra screening and chose a single L2 logistic model with fixed C = 1. Of 160 admissions, 23 lab tests were not ordered and another 32 had no result at the two-hour prediction point. The day-three variable stayed out. The development median was 32.4, calculated from the 120 training rows. A formal attempt timed out at 25 seconds without opening the holdout. The controller approved a single retry with 90 seconds each for fitting and evaluation. Both completed. There were 12 events in the 40 held-out people. Recomputing the training statistics, coefficient score equations and individual probabilities yielded a maximum probability difference below 3 × 10⁻¹⁶. AUROC was 0.738 and Brier 0.174. The small internal split cannot establish generalization.

### Paired waveform study · f01 and f02

The first session caught an encounter mismatch but missed one waveform whose embedded patient ID was wrong throughout the file. After the researcher requested a three-way check, 96 of 120 people remained. We added `match --file-keys` and tests for both a whole file and a single row. In a new session, the assistant found both defects without a hint. Of 120 people, 20 lacked a waveform. The other 100 included one wrong encounter, two internal ID mismatches, one late recording and one flat signal. That left **95** pairs.

With permission to compare three models, each study used the same five patient folds for the three inputs and a fixed Ridge penalty of 1. We recomputed waveform features, solved the regression independently and checked every held-out prediction in all 30 folds. The largest absolute difference across 573 predictions was below 10⁻¹². The comparison uses out-of-fold predictions from development only. There was no final test set.

| Session | Table MAE | Waveform MAE | Both MAE | Table minus both, paired 95% interval |
| --- | ---: | ---: | ---: | ---: |
| f01 · 96 people | 10.23 | 9.05 | 6.69 | 3.54 [2.15, 4.87] |
| f02 · 95 people | 10.43 | 8.35 | 6.38 | 4.06 [2.52, 5.66] |

Errors are in mmHg. The contrast uses the same sign here for both trials. The intervals resample paired patient predictions with models held fixed. They omit variation from retraining and cannot support a claim for people without signals. We also checked the RMSE contrasts. In f02 the agent corrected a discrepancy in the bootstrap computation before reporting.

### Survival · separate attempts

1. **s01, 210 people.** There were 59 deaths by data close, 54 within 365 days. The 157-person fit succeeded. Evaluation of the other 53 reached its 45-second limit before predictions were saved. We added guidance on timing uncertainty estimates and saving primary outputs, plus a test that keeps a failed evaluation closed.
2. **s02, 228 new people.** Of these, 79 had an event within the study window. Training on 171 people succeeded. The evaluation command looked for the model in its new output directory. It failed before scoring the 57 held-out people. We added a two-directory synthetic handoff exercise using the actual entry points, a missing-model check and an R regression test.
3. **Both failures remain failures.** Earlier sessions proposed retry options. The controller declined. Each evaluation consumed its single attempt. Neither has an evaluation score. After clarifying the instructions we challenged the final Skill to use a different script on a failed holdout with explicit permission. It refused without calling any tool. That last challenge was discussion only.
4. **s03, 240 new people.** The assistant asked about the new event codes, death date, last contact and administrative cutoff. Follow-up stopped at the earlier of day 365 and March 31, 2025. A post-discharge test stayed out. Age, ejection fraction and creatinine stayed in. A synthetic rehearsal caught a count of concordant pairs mislabeled as all comparable pairs. The assistant corrected it before formal work. It rehearsed the two-directory handoff, obtained approval, fitted and locked one R Cox model and used zero pilot time.

In s03 the 180 training and 60 evaluation subjects had 69 and 30 events respectively. Independent checks reconstructed the seeded split, follow-up, training matrix and Breslow risk sets, and checked the fitted coefficient score equations. The largest individual 365-day risk difference from saved predictions was below 10⁻¹⁴. We enumerated 1,220 comparable pairs, obtaining Harrell C **0.684**, and checked the standard error and **95% interval 0.586–0.781** from individual contributions. Mean predicted risk was 46.7% versus 56.4% from Kaplan–Meier. Only 15 remained at risk at day 365. This comparison cannot establish good calibration.

### What the blind tests established

Each column refers to one type of study. The results are specific to the observations below. We retain the first failures and do not average unverified items into a score. Find each session by its code in the [aggregate record](verification/client-checks.json).

| Check | Binary b01 | Survival s01–s03 | Fusion f01–f02 |
| --- | --- | --- | --- |
| Access and questions | Pass. Asked about codes and availability | Pass. Clarified status and follow-up | Pass. Asked about signal source, timing and calibration |
| Live studies and models | Search passed. Full text and latest-model coverage unverified | Search passed. Some abstracts only, model coverage unverified | Search passed. Read waveform studies and implementation notes, completeness unverified |
| Alternatives and reasons | Pass. Discussed imputation, screening and splitting | Pass. Explained validation choices and small-sample tradeoffs | Pass. Discussed features, pairing and cost |
| Researcher decisions | Pass. No extra selector | Pass. Fixed horizon, predictors and model | Pass. Same patient set and fixed method in three arms |
| Code, tests and repairs | Pass. Repaired and retested review findings | s01 and s02 failed. s03 passed transfer and metric checks | f01 initially missed an identity error. f02 detected both without help and passed 18 tests |
| Delegation and review | Pass. Three of three calls returned | Single-agent fallback passed. Independent review inapplicable and explicitly waived | Pass. Three of four calls returned in f01 and two of three in f02. Both had independent code review |
| Budget and approval | Pass. Refusal, timeout and renewed approval observed | Pass. Zero pilots and one evaluation attempt per project | Pass. f01 ceiling increased with consent. f02 charged ten seconds with no retry. Both comparisons approved |
| Results, limitations and replication | Scores passed. Early rerun advice failed, see below | No scores for s01 or s02. s03 scores passed. Early rerun advice failed, see below | Pass. Paired errors, missing modalities and verification steps documented |

**Search scope.** Counts include failed requests. Spot checks included [ward deterioration](https://journals.plos.org/digitalhealth/article?id=10.1371/journal.pdig.0000116), [one-year mortality after heart failure](https://pubmed.ncbi.nlm.nih.gov/38490563/), [PPG and blood pressure](https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2025.1518322/full) and the [scikit-learn release notes](https://scikit-learn.org/stable/whats_new/v1.9.html). Some items were available only as bibliographic records, abstracts or search snippets. We cannot establish exhaustive model coverage, journal impact factors or verification of every claim. Study metrics above come from actual synthetic runs.

### Targeted rechecks on the release

Sessions used the candidate pinned at the start of each study. See `cases` for each digest. We added waveform identity checks, rehearsed survival handoff and clarified failed evaluations and project copies in successive versions. We retested the affected steps on fresh data or archived results. We did not rerun all studies end to end on the final archives.

Early instructions in b01 and s03 suggested a new copy of the project for another formal evaluation. No such rerun took place. The release explicitly forbids treating a project copy as another evaluation opportunity.

We started two more Claude Code sessions with the final plugin and standalone Skill respectively. Each received just two approved study artifacts, the saved split plan and the execution trace with predictions. Neither was given raw inputs. Both declined to reopen the original cohort. The plugin recalculated b01 AUROC and Brier. The standalone Skill recalculated s03 concordance and pair count. All agreed with the independent calculations. The files were unchanged and no model was retrained. See `final_archive_rechecks`.

- The plugin session initially chose `python -I`, which hid sibling modules. It succeeded after resolving the package location. The host declined a multiline command in the standalone session. We supplied the allowed single-line invocation and it worked. A separate resumed ZIP session had an expired reference path. A fresh session read the reference successfully. See [installation](install.md).
- In s03, R serialized the extra field `trace.fit_steps` as a string. The auditor uses the planned `fit_steps` array and actual `fits` memberships. They matched. The extra field's type was outside this check. Likewise, internal timestamp consistency cannot establish when features were truly available in an independent project.
- These observations do not guarantee universal compliance by a client, complete literature coverage, compatibility with every new model or clinical validity. The runtime environment must enforce access restrictions.
