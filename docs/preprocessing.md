# Fair and AER preprocessing

`scripts/preprocess_affairs.py` reads the committed Fair and AER CSVs separately,
without network access. Source definitions and category codes are in
[Dataset sources and variables](datasets.md); the exact label mappings are in
`CODEBOOKS` in the script.

## Usage and inputs

With the dependencies in `requirements.txt` installed, run:

```text
python scripts/preprocess_affairs.py
python -m pytest
```

Inputs are `data/raw/affairs_women_1974.csv` (6,366 records) and
`data/raw/affairs_both_1969.csv` (601 records). Paths resolve from the repository
root. Outputs default to `data/processed/`; use `--output-dir PATH` to change the
destination. No raw or GSS files are modified, and no surveys are combined.

Every record, including repeated profiles, is retained in input order. Both
inputs are validated before writing: missing/nonfinite values, undocumented
codes, malformed or blank records, empty inputs, and schema changes fail with a
nonzero exit. There is no imputation, sampling, or deduplication. Output uses
UTF-8, LF line endings, and fixed column order; repeated runs and equivalent
LF/CRLF inputs produce identical files.

## Output schemas

Each `{prefix}` below is `fair_1974` or `aer_1969`: eight CSVs and one JSON file.
Every CSV has integer `source_row`, the one-based input record position excluding
the header. It is an alignment key within a survey, not a respondent ID.

| Filename | Contents and intended use |
| --- | --- |
| `{prefix}_cleaned.csv` | All source values under standardized names, decoded string categories, `source_row`, and integer `had_affair`. Retains numeric codes and alternative representations for deliberate feature selection. |
| `{prefix}_discretized.csv` | `source_row`, the categorical predictors listed below, then `had_affair`. Default view for future categorical analyses, using one representation per predictor. |
| `{prefix}_clustering_features.csv` | `source_row` and the same categorical predictors; neither outcome column. All default predictors are categorical. |
| `{prefix}_outcomes.csv` | `source_row`, the original numeric `affairs` measure, and integer `had_affair` (0/1). For evaluation after clustering. |
| `affairs_feature_schema.json` | Per survey: input path, row count, alignment key, feature/outcome filenames, and ordered numeric/categorical feature lists. `numeric_features` is empty for both surveys. |

`had_affair = int(affairs > 0)`, with 2,053 positives in Fair and 150 in AER.
The original measure is preserved without rounding; its meaning differs between
surveys. Neither `affairs` nor `had_affair` belongs in clustering predictors.

Cleaned files keep source-column order after `source_row`, with these renames:

| Fair source -> cleaned | AER source -> cleaned |
| --- | --- |
| `rate_marriage` -> `marriage_quality_code` | `rating` -> `marriage_happiness_code` |
| `yrs_married` -> `years_married` | `yearsmarried` -> `years_married` |
| `children` -> `children_count_code` | `children` -> `has_children` (yes/no string) |
| `religious` -> `religiousness_code` | `religiousness` -> `religiousness_code` |
| `educ` -> `education_code` | `education` -> `education_code` |
| `occupation` -> `occupation_fair_code` | `occupation` -> `occupation_hollingshead_code` |
| `occupation_husb` -> `husband_occupation_fair_code` | N/A |

`age`, `affairs`, and AER `gender` retain their names. Numeric source fields stay
numeric; `*_code` fields become integers except Fair `children_count_code`.
Decoded string columns are appended, followed by `had_affair`. Fair also retains
the derived `has_children` string in its cleaned file.

## Transformations and feature selection

| Survey | Default categorical predictors, in CSV/JSON order |
| --- | --- |
| Fair | `age_group`, `years_married_group`, `children_count_group`, `marriage_quality`, `religiousness`, `education_level`, `occupation_fair`, `husband_occupation_fair` |
| AER | `age_group`, `years_married_group`, `gender`, `has_children`, `marriage_happiness`, `religiousness`, `education_level`, `occupation_hollingshead` |

- Discretization decodes source categories without fitting cutoffs or merging
  levels. Marriage ratings, religiousness scales, and occupation systems keep
  their survey-specific meanings. AER occupation labels identify reverse
  Hollingshead codes without inventing job titles.
- Age and marriage duration are grouped codes in both surveys. Fair age 42 means
  40 or over; duration codes 13, 16.5, and 23 also encode the oldest child's age.
  Their labels retain those distinctions, following the
  [Redbook codebook transcription, page 3](https://www.doviak.net/courses/statistics/Fair-JPE-1978_data-descriptions.pdf#page=3).
  Default features use categories so differences between code numbers are never
  interpreted as precise distances. Numeric codes remain in cleaned files.
- Fair child count 5.5 represents five or more. Its cleaned `has_children` is
  derived from a positive child-count code. Discretized and clustering views
  include only `children_count_group`; AER includes only `has_children` because
  it has no child count. For a Fair presence-only analysis, replace the count
  group with `has_children` from the cleaned file using `source_row`. Do not mine
  both together: their deterministic relationship is not independent evidence.

Load feature CSVs with `index_col="source_row"` and use the JSON categorical
feature list. Standard K-Prototypes requires numerical as well as categorical
features, so these categorical-only defaults are not direct K-Prototypes input.
Use a categorical method, or separately justify and validate a numeric encoding
from the cleaned file before choosing K-Prototypes. No artificial continuous
feature is added to satisfy an algorithm. Keep surveys separate and join cluster
assignments to outcomes by `source_row` only after fitting. No clustering,
association-rule mining, or EDA is performed here.
