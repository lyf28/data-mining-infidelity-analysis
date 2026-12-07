# Fair and AER exploratory analysis

Run from the repository root after installing `requirements.txt`:

```text
python scripts/eda_affairs.py
python -m pytest
```

Use `--results-dir PATH` and `--figures-dir PATH` to write elsewhere. Inputs
resolve from the repository root even when the command runs outside it.

## Inputs and methodology

The script reads `data/processed/affairs_feature_schema.json` and each survey's
`*_clustering_features.csv` and `*_outcomes.csv`, joining one-to-one on
`source_row`. It checks complete alignment, expected row counts, valid category
labels, and the stored target against `affairs > 0` before writing outputs.
See [preprocessing](preprocessing.md) for schemas and [datasets](datasets.md)
for survey definitions. Existing hypothesis-validation analyses remain separate.

| Survey | Observations | Positive outcomes | Unweighted positive proportion |
| --- | --- | --- | --- |
| Fair 1974, Redbook women | 6,366 | 2,053 | 2,053/6,366 = 32.25% |
| AER 1969, Psychology Today men and women | 601 | 150 | 150/601 = 24.96% |

Overall proportions use all records in that survey. Category proportions use
the number of positive outcomes in a category divided by its own `n`.
`sample_proportion` is category `n` divided by the survey's total observations.
Each feature's category counts sum to its survey total; positive counts sum to
its survey positive total. Repeated profiles are retained. No weights,
balancing, synthetic records, imputation, or fitted transformations are used.

All features are categorical. Age and marriage-duration codes are not averaged
or plotted as precise continuous measurements. Fair's duration labels retain
the oldest-child distinctions, and its children measure remains a count group;
AER records child presence only. Rating, religiousness, education, and occupation
labels retain their dataset-specific definitions. Category order follows numeric
source-code order; gender and child-presence order is fixed. No scales are pooled.

`small_group = n < 30` is a descriptive caution flag, not a significance test.
These rows remain in tables and receive an asterisk in figures. Documented
categories with zero records also remain, with a blank/undefined proportion.
The script rejects missing or unknown input labels rather than dropping records.

## Outputs

Tables are saved under `results/eda/`, separately for prefixes `fair_1974` and
`aer_1969`. Proportions are stored on a 0-1 scale with ten decimal places.

| File | Contents |
| --- | --- |
| `{prefix}_overview.csv` | Total observations, positive count, overall positive proportion. |
| `{prefix}_categories.csv` | Feature and original category label; `n`, positive count, positive proportion, sample proportion, and small-group flag. Includes age, occupation, and AER gender alongside the five plotted features. |
| `{prefix}_descriptive.csv` | Per feature: total/nonmissing/missing counts, observed category count, most common category, its count and sample proportion. Mode ties use source-code order. No numerical-code means or quartiles are calculated. |

Five 3200 x 1800 PNGs are saved under `reports/figures/eda/`. Each has separate
survey panels, a common 0-100% axis, positive/category counts, and a dotted
reference for that survey's overall proportion. Labels retain long-marriage
child-age information. English display labels format underscores, ranges, and
line breaks; CSV labels remain unchanged.

| Figure | Description |
| --- | --- |
| `marriage_satisfaction.png` | Fair marriage quality and AER marriage happiness, preserving their five levels. |
| `marriage_duration.png` | Original duration categories without treating code differences as distances. |
| `children.png` | Fair's six child-count groups and AER's child-presence categories. |
| `religiousness.png` | The distinct four-level Fair and five-level AER self-rating scales. |
| `education.png` | Education levels, including AER's separate master's category. |

CSV and PNG generation is deterministic within a fixed Python/library/font
environment. PNG rendering can vary across library versions; summary CSVs are
checked against the committed results, and repeated runs check all output bytes.

## Descriptive findings

Values below come from the separate category tables; each is positives/category
`n`. Percentages are rounded to one decimal place.

| Feature | Fair 1974 | AER 1969 |
| --- | --- | --- |
| Marriage satisfaction | Very poor: 74/99 (74.7%); very good: 487/2,684 (18.1%). | Very unhappy: 8/16 (50.0%, small group); very happy: 34/232 (14.7%). |
| Marriage duration | Under one year: 16/370 (4.3%); 8-10 years: 254/602 (42.2%). | 1-2 years: 12/88 (13.6%); 12+ years: 62/204 (30.4%). The first two month groups have only 11 and 10 records. |
| Children | None: 502/2,414 (20.8%); two: 608/1,481 (41.1%). | No: 27/171 (15.8%); yes: 123/430 (28.6%). |
| Religiousness | Not religious: 408/1,021 (40.0%); strongly religious: 119/656 (18.1%). | Anti-religious: 20/48 (41.7%); very religious: 13/70 (18.6%). The five-level pattern is not monotonic. |
| Education | High school: 723/2,084 (34.7%); college graduate: 273/1,117 (24.4%). | High school: 13/44 (29.5%); college graduate: 20/115 (17.4%). Grade school has only seven records. |

These are unadjusted sample associations, not causal effects or population
estimates. Magazine respondents were self-selected, and the outcome measures
and reference periods differ: Fair records a time-in-affairs measure, while AER
records grouped past-year intercourse frequency. Comparing survey proportions
does not estimate a historical trend or adjust for differences in composition.
