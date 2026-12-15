# Data quality

Reproduce these counts with `python scripts/validate_datasets.py`. Use `--details` for per-column types, missing counts, and category frequencies. Validation reads the four survey CSVs without changing them.

| Dataset | Rows x columns | Missing cells | Repeated rows | Target 0 | Target 1 | Positive % |
| --- | --- | --- | --- | --- | --- | --- |
| Fair 1974 | 6,366 x 9 | 0 | 1,039 | 4,313 | 2,053 | 32.249 |
| AER 1969 | 601 x 9 | 0 | 24 | 451 | 150 | 24.958 |
| GSS full | 25,225 x 25 | 48,801 | 0 | 20,795 | 4,430 | 17.562 |
| GSS balanced | 21,337 x 25 | 40,867 | 0 | 17,423 | 3,914 | 18.344 |

Target 1 means `affairs > 0` for Fair/AER and stored `had_affair = 1` for GSS. Positive percentages are unweighted proportions among valid targets; none are invalid or missing in these files. Repeated rows count occurrences after the first. Fair/AER lack IDs, so identical coded profiles cannot establish duplicated respondents.

## GSS missingness

Keys, sex, target, and weights have no missing cells. Missingness is concentrated in these columns; detailed counts for every column are available from the script.

| Column | Full missing (%) | Balanced missing (%) |
| --- | --- | --- |
| `same_religion` | 15,033 (59.596%) | 12,600 (59.052%) |
| `attitude` | 10,458 (41.459%) | 8,881 (41.623%) |
| `marriage_happiness` | 10,350 (41.031%) | 8,649 (40.535%) |
| `spouse_edu_gap` | 9,255 (36.690%) | 7,690 (36.041%) |

`income_3` has no blank cells but combines "no income or unanswered" in one category: 9,653 full rows and 7,907 balanced rows. Blanks do not distinguish questionnaire routing, nonresponse, or other source missing codes.

## GSS subset and balance

| File | Male | Female | Other/missing sex |
| --- | --- | --- | --- |
| Full | 10,668 | 14,557 | 0 |
| Balanced | 10,668 | 10,669 | 0 |

- All 21,337 subset rows match the full file on `(year, id)` and every other field, including paired blanks and weights.
- `(year, id)` is unique in both files. The single `id` repeats across years; this does not establish repeated people.
- Male/female counts are equal in 16 of 17 survey years. In **1991**, the subset contains **382 men and 383 women**, explaining its odd total: one man, `(1991, 87)`, recorded as never married was dropped after balancing ([GSS extraction](gss_extraction.md#records-flagged-in-data-quality)). The script prints counts for every year.
- All male rows remain; 3,888 female rows were removed. Target prevalence changes by **+0.782 percentage points**. This is a sample-composition change, not an estimated time trend.
- Both files contain the same record with a cohort label but no age: `(2016, 379)`. The official file has `AGE` missing and `COHORT = 1997` for this respondent; values are kept as recorded.

Expected dimensions, schemas, outcome codes, and basic numeric/category checks pass: **0 errors, 7 warnings**. Warnings cover repeated profiles, GSS missingness, the cohort record, and imperfect balance. Invalid files, schemas, required values, outcomes, keys, weights, or subset matches return a nonzero exit status. Source-definition uncertainties are summarized once in [datasets](datasets.md).
