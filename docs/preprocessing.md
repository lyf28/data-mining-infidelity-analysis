# Fair and AER preprocessing

`scripts/preprocess_affairs.py` reads the two committed survey CSVs offline and
writes separate outputs for each survey. It does not acquire data, pool surveys,
or run analyses. Raw CSVs, GSS files, and existing analysis scripts are unchanged.

## Reproduce

From the repository root, with the dependencies in `requirements.txt` installed:

```text
python scripts/preprocess_affairs.py
python -m pytest
git diff --check
```

An optional `--output-dir PATH` writes the generated files to another directory.
Input paths always resolve from the script's repository root, even when the
command runs elsewhere. Repeated runs overwrite only the nine named outputs.
CSV files use UTF-8, LF line endings, fixed column order, and original record order.
Scoped `.gitattributes` rules preserve LF for these generated artifacts on checkout;
equivalent LF and CRLF inputs produce identical outputs.
No random sampling, deduplication, imputation, or data-dependent binning occurs.

Both inputs are validated before any outputs are written. Missing values,
nonfinite numbers, unknown category codes, negative outcomes, malformed CSV
records (including blank records), empty inputs, and schema changes cause an
error and a nonzero exit. Valid repeated profiles are retained: neither source
has respondent IDs that could justify removing them.

## Inputs and target

| Prefix used in outputs | Input file | Records | Positive targets |
| --- | --- | --- | --- |
| `fair_1974` | `data/raw/affairs_women_1974.csv` | 6,366 | 2,053 |
| `aer_1969` | `data/raw/affairs_both_1969.csv` | 601 | 150 |

`had_affair` is integer **1 if `affairs > 0`, otherwise 0**. The original `affairs`
value is retained without rounding. Fair's measure concerns time in affairs;
AER's is a grouped past-year intercourse frequency. The same binary rule does
not make their reference periods or populations equivalent. AER frequency codes
are restricted to 0, 1, 2, 3, 7, and 12; 7 represents 4-10 times and 12 collapses
monthly, weekly, and daily answers. Neither is an exact count.
See the [statsmodels dictionary](https://www.statsmodels.org/stable/datasets/generated/fair.html)
and [AER dictionary](https://search.r-project.org/CRAN/refmans/AER/html/Affairs.html).

Every output includes integer `source_row`, the one-based data-record position
in its input CSV, excluding the header. This is an alignment key, not a survey
respondent ID. It is unique within a dataset; use `(dataset, source_row)` when
tracking outputs from both surveys. Reordering the input changes these keys.

## Output files and schemas

All files below are saved under `data/processed/`. Each `{prefix}` expands to
`fair_1974` or `aer_1969`, producing eight CSVs plus one JSON file.

| Filename | Schema and intended use |
| --- | --- |
| `{prefix}_cleaned.csv` | All source fields under the names below, decoded categorical fields, `source_row`, and `had_affair`. Preserves numeric source codes for later feature selection. Contains outcomes; do not pass the entire table to clustering. |
| `{prefix}_discretized.csv` | `source_row`, `age_group`, `years_married_group`, the dataset's categorical feature columns below, and `had_affair`. Fair also includes `children_count_group` and `has_children` before the target. Predictors are all strings. Intended for future categorical analyses; the target remains explicitly separate from predictors. |
| `{prefix}_kprototypes_features.csv` | `source_row`, then the numeric and categorical features listed below in that order. Contains neither `affairs` nor `had_affair`. Intended for future mixed-feature clustering after removing the alignment key. |
| `{prefix}_outcomes.csv` | `source_row` (integer), `affairs` (source numeric measure), `had_affair` (integer 0/1). Join cluster assignments to this file by `source_row` only after fitting. |
| `affairs_feature_schema.json` | One entry per prefix: input path, row count, key column, feature/outcome filenames, ordered numeric feature names, and ordered categorical feature names. Records the feature types that CSV cannot encode. |

The cleaned schema starts with `source_row`, followed by source columns in input
order with these renames. Numeric values remain numeric; `*_code` fields are
integers except `children_count_code`, whose top category is 5.5.

| Fair source | Cleaned column | AER source | Cleaned column |
| --- | --- | --- | --- |
| `rate_marriage` | `marriage_quality_code` | `rating` | `marriage_happiness_code` |
| `yrs_married` | `years_married` | `yearsmarried` | `years_married` |
| `children` | `children_count_code` | `children` | `has_children` (string yes/no) |
| `religious` | `religiousness_code` | `religiousness` | `religiousness_code` |
| `educ` | `education_code` | `education` | `education_code` |
| `occupation` | `occupation_fair_code` | `occupation` | `occupation_hollingshead_code` |
| `occupation_husb` | `husband_occupation_fair_code` | N/A | N/A |

`age` and `affairs` keep their names in both datasets; AER also retains string
`gender` (`male`/`female`). No gender is inferred or added to Fair.

Decoded string columns are then appended in this order:

- Fair: `marriage_quality`, `age_group`, `years_married_group`,
  `children_count_group`, `religiousness`, `education_level`, `occupation_fair`,
  `husband_occupation_fair`, `has_children`, then integer `had_affair`.
- AER: `marriage_happiness`, `age_group`, `years_married_group`, `religiousness`,
  `education_level`, `occupation_hollingshead`, then integer `had_affair`.

## Transformation rules

The source datasets already use grouped numeric measurements. Discretization
decodes those categories without imposing arbitrary new cutoffs or combining
levels. The original approximations remain available in the cleaned files.
Definitions follow [Fair (1978), Table 1](https://fairmodel.econ.yale.edu/rayfair/pdf/1978a200.pdf#page=9),
the package dictionaries above, and the readable
[Redbook codebook transcription, pages 3-4](https://www.doviak.net/courses/statistics/Fair-JPE-1978_data-descriptions.pdf#page=3).

### Marriage satisfaction and religiousness

| Code | Fair `marriage_quality` | AER `marriage_happiness` | Fair `religiousness` | AER `religiousness` |
| --- | --- | --- | --- | --- |
| 1 | `very_poor` | `very_unhappy` | `not_religious` | `anti_religious` |
| 2 | `poor` | `somewhat_unhappy` | `mildly_religious` | `not_at_all_religious` |
| 3 | `fair` | `average` | `fairly_religious` | `slightly_religious` |
| 4 | `good` | `happier_than_average` | `strongly_religious` | `somewhat_religious` |
| 5 | `very_good` | `very_happy` | N/A | `very_religious` |

Keep each survey's rating wording and religiousness scale. These are self-reports,
not the GSS attendance categories, and no shared three-level recode is applied.

### Age, marriage duration, and children

Age codes shared by both surveys are 17.5 -> `under_20`, 22 -> `20_24`,
27 -> `25_29`, 32 -> `30_34`, and 37 -> `35_39`. Fair's 42 -> `40_plus`;
AER's 42 -> `40_44`, 47 -> `45_49`, 52 -> `50_54`, and 57 -> `55_plus`.
The open-ended endpoints must not be treated as exact ages.

| Fair years code | `years_married_group` | AER years code | `years_married_group` |
| --- | --- | --- | --- |
| 0.5 | `under_1_year` | 0.125 | `up_to_3_months` |
| 2.5 | `1_4_years` | 0.417 | `4_6_months` |
| 6 | `5_7_years` | 0.75 | `6_12_months` |
| 9 | `8_10_years` | 1.5 | `1_2_years` |
| 13 | `over_10_years_oldest_child_under_12` | 4 | `3_5_years` |
| 16.5 | `over_10_years_oldest_child_12_17` | 7 | `6_8_years` |
| 23 | `over_10_years_oldest_child_18_plus` | 10 | `9_11_years` |
| N/A | N/A | 15 | `12_plus_years` |

Fair's last three duration codes incorporate the oldest child's age; they are
not independent exact marriage lengths. AER's month-category wording retains
the source's boundary ambiguity. No precise dates or ages are reconstructed.

Fair child codes 0, 1, 2, 3, 4, 5.5 become `none`, `one`, `two`, `three`, `four`,
`five_plus` in `children_count_group`. `has_children` is `yes` for a positive
code and `no` for zero. AER stores only child presence; its yes/no values stay
unchanged. No child count is invented for AER.

### Education and occupation

Education codes map to `education_level`: 9 -> `grade_school`, 12 -> `high_school`,
14 -> `some_college`, 16 -> `college_graduate`, 17 -> `some_graduate_school`,
20 -> `advanced_degree`. AER additionally permits 18 -> `masters_degree`.
These are education categories; codes are not assumed to be exact years studied.
The labels abbreviate the descriptions in the package dictionaries.

Fair's occupation labels apply to both respondent and husband:

| Code | Stored label | Included work |
| --- | --- | --- |
| 1 | `student` | Student |
| 2 | `farming_semi_or_unskilled_work` | Farming, agriculture, semi-skilled or unskilled work |
| 3 | `white_collar` | White-collar work |
| 4 | `teaching_care_arts_technical_or_skilled_work` | Teachers, counselors, social workers, nurses, artists, writers, technicians, skilled workers |
| 5 | `management_administration_or_business` | Management, administration, business |
| 6 | `advanced_degree_profession` | Professional work requiring an advanced degree |

AER occupation codes 1-7 become `hollingshead_reverse_1` through
`hollingshead_reverse_7`. The [AER dictionary](https://search.r-project.org/CRAN/refmans/AER/html/Affairs.html)
identifies reverse Hollingshead numbering but supplies no code-to-job table.
The labels therefore preserve that classification without inventing job titles
or treating it as Fair's six-level classification. Both occupation systems are
categorical in the feature files.

## Features for future K-Prototypes use

| Dataset | Numeric features, in order | Categorical features, in order |
| --- | --- | --- |
| Fair | `age`, `years_married`, `children_count_code` | `marriage_quality`, `religiousness`, `education_level`, `occupation_fair`, `husband_occupation_fair` |
| AER | `age`, `years_married` | `gender`, `has_children`, `marriage_happiness`, `religiousness`, `education_level`, `occupation_hollingshead` |

The numeric features are the stored interval/count approximations, including
Fair's 5.5 child-count endpoint. They are unscaled. Future clustering must decide
how to scale them and weight numeric versus categorical distances. The cleaned
files also retain education and ordinal rating codes for alternative encodings;
the default feature projection uses their labels and avoids including duplicate
numeric/category encodings of the same measurement.

Load the feature CSV with `index_col="source_row"`, keep categorical columns as
strings, and use the JSON feature lists to identify numeric and categorical
positions. The alignment key is excluded from both lists. Fit each survey
separately. Use the outcomes file only for post-clustering evaluation: neither
the binary target nor its source measure belongs in the clustering matrix.
No clustering, model fitting, charts, or mining are performed by this script.
