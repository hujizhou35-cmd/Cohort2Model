# Six synthetic studies

[简体中文](README.zh-CN.md) · [Home](../README.md) · [Machine-readable results](../docs/verification/programs.json)

Run these examples from the **source repository**. They are outside the installable Skill. Each creates 120 fictional patients from a fixed seed, writes its own raw files, checks eligibility and chronological availability, fits small CPU models, saves predictions and verifies the scores. There is no external dataset, API call or training service. The example assumptions and parameters have no standing in a new study.

## Run one example

Use a fresh Python 3.12 environment. Activate it before installing the example dependencies. The following commands run from the repository root.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on macOS/Linux. On Windows `py -3.12 -m venv .venv` selects that interpreter explicitly.

```sh
python -m pip install -r examples/requirements.txt
python examples/run.py --case fusion --out work/first
```

The output directory must be new. Each rerun keeps its own evidence. All six can be run together with `python examples/run.py --case all --out work/all`.

| Case | Inputs and demonstration fit | A deliberately invalid variant |
| --- | --- | --- |
| `binary` | Arrival variables, training-only median and scaling, logistic regression | A result becomes available after prediction |
| `regression` | Continuous pressure in mmHg, ridge regression, valid extreme retained | One measurement changes units |
| `survival` | Event and last contact through 365 days, Cox PH with Breslow ties | Event code disagrees with dates |
| `ppg` | Raw 40 Hz samples, two non-overlapping three-second windows per person, logistic regression on simple features | A false sample rate or crossed patient windows |
| `imaging` | Synthetic 32 × 32 DICOM pixels, intensity features and clinical comparison | Late image, duplicate patient or unreadable pixel data |
| `fusion` | Clinical table plus raw PPG, matched table, signal and combined models | Wrong visit or an internally consistent file belonging to the wrong person |

The developer tests introduce the faults. The regular example command only runs the positive path. The bundled studies deliberately keep model complexity low. They demonstrate data handling and reproducibility, not competitive benchmarks.

## Paired comparison

In `work/first/fusion/`, start with `results/qc.json` and `results/summary.json`. All 120 have a table. Of those, 96 have a recording. The all-table analysis has 84 training and 36 evaluation patients. The paired models share 68 training and 28 evaluation patients. The three paired evaluation lists are identical, even though the all-table result rounds to the same AUROC as the combined model.

| What to verify | File inside a case |
| --- | --- |
| Source rows, fixed group and seed | `raw/cohort.csv`, `raw/groups.json` and `raw/origin.json` |
| Raw file fingerprints and QC | `results/inputs.json` and `results/qc.json` |
| Planned assignment versus actual transforms and predictions | `results/<method>/fold.json` and `trace.json` |
| Recalculate independently | `results/<method>/predictions.json` |

```sh
python skills/cohort2model/scripts/c2m.py audit work/first/fusion/results/combined/fold.json work/first/fusion/results/combined/trace.json
python skills/cohort2model/scripts/c2m.py metrics work/first/fusion/results/combined/predictions.json --task binary
```

For an additional independent Cox fit, run `Rscript --vanilla examples/check_survival.R work/all/survival/results/table/cox_design.csv` with R and the `survival` package. It prints two coefficients, Harrell C, training and evaluation counts. The predictors in this design matrix are already standardized against training data.

## Rebuild the evidence

```sh
python -m pytest -q --junitxml=work/tests.xml
python tools/evidence.py --runs work/all --tests work/tests.xml --out work/verification.json
python tools/package.py
python tools/package.py --verify-only
```

The tests include process termination, separate consent, changed input and code, sealed-set access, leakage, identity checks, raw-content mutation, calibration arithmetic and package parity. R tests skip when Rscript is absent. The evidence exporter requires a complete test run without skips and an unused output filename. It recomputes metrics, checks saved assignments and raw file digests, and exports a path-free summary. Library versions can affect exact hashes or last digits. Compare the recorded versions and patient counts before interpreting differences.

[Verification details](../docs/validation.md) · [Fixtures](fixtures.py) · [Study implementation](study.py) · [Adverse cases](../tests/test_examples.py)
