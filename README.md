# Data Mining: Factors Associated with Infidelity

A collaborative project exploring associations between recorded infidelity outcomes and demographic, marital, religious, and family characteristics. Research questions include which conditions co-occur with the outcome, how combinations differ across datasets, and how the GSS sample varies across years. The focus is descriptive association and future predictive exploration; the project does not establish causality.

## Datasets

Counts and unweighted positive-outcome percentages are reproduced by the validator. Sources differ in population and outcome definition, so prevalence estimates are not directly comparable.

| File | Records | Variables | Target | Positive |
| --- | --- | --- | --- | --- |
| `data/raw/affairs_women_1974.csv` | 6,366 | 9 | `affairs > 0` | 32.249% |
| `data/raw/affairs_both_1969.csv` | 601 | 9 | `affairs > 0` | 24.958% |
| `data/raw/gss_clean_full.csv` | 25,225 | 25 | Stored `had_affair = 1` | 17.562% |
| `data/processed/gss_clean_balanced.csv` | 21,337 | 25 | Stored `had_affair = 1` | 18.344% |

GSS files are transformed project extracts with translated categories and undocumented recodes. The balanced subset matches full-data rows on `(year, id)`. In 1991 it has 382 men and 383 women; the other 16 years have equal counts. Weights are present but their original identity is undocumented. See [datasets](docs/datasets.md) for sources and [data quality](docs/data_quality.md) for findings.

## Repository structure

```text
data/
    raw/
        affairs_women_1974.csv
        affairs_both_1969.csv
        gss_clean_full.csv
    processed/
        gss_clean_balanced.csv
docs/
    datasets.md
    data_quality.md
    literature_review.md
scripts/
    get_affairs_data.py
    validate_datasets.py
tests/
    test_validate_datasets.py
requirements.txt
README.md
```

## Environment setup

Use Python 3.10 or newer; this change was checked with Python 3.13.1. From the repository root:

```text
python -m venv .venv
```

Activate it for your shell:

| Shell | Command |
| --- | --- |
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` |
| macOS/Linux | `source .venv/bin/activate` |

Then install dependencies:

```text
python -m pip install -r requirements.txt
```

Substitute `python3` if that is your system's Python command. Requirements contain pandas (validation), statsmodels (existing acquisition), and pytest (tests), plus their required dependencies. Validation/tests use committed files offline. Version ranges are bounded rather than frozen; recheck inferred types and report bytes when changing versions.

## Data acquisition and provenance

All four CSVs are committed. Use and preserve those copies for this task.

The existing acquisition script obtains bundled statsmodels Fair data and AER data via Rdatasets. In a separate acquisition checkout where its two output files are absent:

```text
python scripts/get_affairs_data.py
```

The script writes both Fair/AER paths and overwrites existing files. Do not run it against the preserved project copies. AER acquisition requires internet. Acquisition logic is unchanged in this phase.

No GSS acquisition, cleaning, or balancing procedure is committed. GSS files arrived in `b8a0bdc`; Fair/AER and their script in `5c02e73`. Obtain the original GSS release, mappings, filters, and balancing code from the provider before reproduction. An official release alone will not reproduce these project extracts.

## Dataset validation

From the repository root:

```text
python scripts/validate_datasets.py
python -m pytest
git diff --check
git status
```

The validator reports shapes, dtypes, missingness, repeated profiles, targets, prevalence, and category distributions. GSS checks include composite keys, all-field subset matching, weights, internal consistency, sex counts by year, and composition changes. It does not modify CSVs and resolves inputs relative to the repository containing the script.

For deterministic JSON with numeric ranges and all categorical composition changes:

```text
python scripts/validate_datasets.py --json
```

To regenerate the quality report from validation results:

```text
python scripts/validate_datasets.py --write-report
```

That option writes only `docs/data_quality.md`. Tests check report reproducibility and exercise malformed files, invalid targets, missing required values, duplicate keys, subset mismatches, and warnings.

Exit **1** means a critical integrity failure. Exit **0** permits warnings: missing GSS covariates, repeated Fair/AER profiles without IDs, approximate balance, and unresolved provenance. Fair/AER shape/category violations, invalid targets/weights/keys, and subset failures are critical. Reported GSS totals are reference-count warnings rather than an official sampling specification. See the report's check policy.

## Documentation

- [Dataset dictionaries, sources, and limitations](docs/datasets.md)
- [Reproducible data quality report](docs/data_quality.md)
- [Initial literature review: Fair (1978)](docs/literature_review.md)

## Project status and next steps

Phase A includes existing acquisition, dataset documentation, offline integrity validation, and an initial primary-source literature review. Current files pass implemented critical checks with documented warnings. GSS transformation provenance, the 1991 balance exception, and some measurement details remain unresolved.

Next, confirm those issues with the provider and agree on populations, targets, mappings, missingness, and weights. Preprocessing, EDA visualizations, association rules, decision trees, and clustering are **planned and not implemented**. Evaluate each source separately before harmonization and distinguish sample associations from population inference.

## Contribution workflow

Use a dedicated feature branch and English code/documentation. Preserve CSVs, keep changes within their phase, use reproducible statistics, and distinguish observations from verified definitions. This change uses `docs/dataset-validation`.

Run validation, pytest, and `git diff --check`; inspect `git status` and review documentation against outputs. Do not silently regenerate data or repair ambiguous recodes. The repository owner handles review, commits, pushes, pull requests, and merges for this task.
