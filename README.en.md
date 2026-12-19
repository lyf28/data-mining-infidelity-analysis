# Data Mining: Factors Associated with Infidelity

Study associations between recorded infidelity outcomes and demographic, marital, religious, and family characteristics.
The repository contains survey data, integrity checks, and analysis scripts. Results describe associations, not causes.
The project's findings, report figures, limitations and ethics are summarized in Traditional Chinese in
[README.md](README.md). A draft of the final presentation and its speaker script is in
[presentation/](presentation/README.md).

## Datasets

| Dataset | File | Records | Variables |
| --- | --- | --- | --- |
| Fair / Redbook, 1974 | `data/raw/affairs_women_1974.csv` | 6,366 | 9 |
| AER / Psychology Today, 1969 | `data/raw/affairs_both_1969.csv` | 601 | 9 |
| GSS project extract, 1991-2022 | `data/raw/gss_clean_full.csv` | 25,225 | 25 |
| GSS sex-balanced subset | `data/processed/gss_clean_balanced.csv` | 21,337 | 25 |

Outcome definitions and study populations differ across sources. The GSS files
are transformed project extracts; the subset is approximately sex-balanced.

## Repository structure

```text
data/raw/         Survey CSVs
data/processed/   Fair/AER preprocessing outputs and GSS subset
data/splits/      Discovery/holdout assignments
scripts/          Acquisition, dataset validation, and analysis
tests/            Automated checks
docs/             Dataset definitions and methods
rules/            Candidate rules and their format
results/          Saved analysis outputs
reports/figures/  Report figures (Fair/AER EDA and the final summary)
presentation/     Final presentation draft: slide source, PDF/PPTX exports, speaker script
requirements.txt  Python dependencies
```

## Installation

Use Python 3.10 or newer. From the repository root:

```text
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` on Windows PowerShell or
`source .venv/bin/activate` on macOS/Linux, then install dependencies:

```text
python -m pip install -r requirements.txt
```

## Usage

```text
python scripts/validate_datasets.py
python scripts/validate_datasets.py --details
python scripts/preprocess_affairs.py
python scripts/eda_affairs.py
python -m pytest
```

Validation is offline and read-only; `--details` prints per-column JSON diagnostics.
Exit 1 indicates integrity errors; exit 0 may include descriptive warnings.
Preprocessing writes separate Fair and AER cleaned, discretized, and outcome-free
`*_clustering_features.csv` files. Grouped survey codes are treated as categories; see
[preprocessing schemas and usage](docs/preprocessing.md) for feature selection and
K-Prototypes limitations.
Executing `python scripts/get_affairs_data.py` replaces any existing Fair/AER CSVs
in `data/raw/`. Use committed copies for validation. To rebuild the GSS files, download the official
GSS 1972-2024 cumulative Stata file into `data/external/gss/` (not committed), then run
`python scripts/gss_prepare.py` and `python scripts/build_clean_gss.py`
(see [GSS extraction](docs/gss_extraction.md)).

For existing analyses, run `python scripts/validate_rules.py` (GSS rules and tree)
or `python scripts/external_validation.py` (older survey comparisons). Both write
to `results/validation/`; see the analysis documentation below for options.
Task E: `python scripts/mine_rules_by_sex.py` mines rules for married men and women
on the discovery split (writes `rules/E_by_sex.csv` and `results/rules_by_sex/`), and
`python scripts/cluster_marriage_types.py` clusters the 1969 and 1974 surveys into
marriage types (writes `results/clustering/`). `python scripts/interaction_by_sex.py`
checks task E's interaction hypotheses (`hypotheses/E_interactions.csv`) on the
discovery split; task D adds `--split holdout`. Robustness: `python scripts/rule_robustness.py`
(bootstrap, settings, weights and era for the task E rules) and `python scripts/cluster_checks.py`
(years-married control and latent class analysis for the clusters). `python scripts/model_comparison.py`
fits adjusted logistic regressions and compares four classifiers on the holdout split
(writes `results/models/`). `python scripts/final_report.py`
draws the report figures (`reports/figures/final/`) and summary tables (`results/final/`) from the
committed results; rerun it after any upstream result changes.

## Documentation

- [Findings in Traditional Chinese (中文分析報告)](README.md)
- [Dataset sources and variables](docs/datasets.md)
- [Data quality and balancing](docs/data_quality.md)
- [Fair and AER preprocessing](docs/preprocessing.md)
- [Fair and AER exploratory analysis](docs/eda.md)
- [Fair (1978) literature review](docs/literature_review.md)
- [Rule validation](docs/rule_validation.md)
- [External survey comparisons](docs/external_validation.md)
- [Rules by sex and sex contrast](docs/rules_by_sex.md)
- [Marriage-type clustering](docs/clustering.md)
- [Interaction hypotheses for task D](docs/interactions.md)
- [Robustness of the task E rules](docs/robustness.md)
- [Multivariable models](docs/models.md)
