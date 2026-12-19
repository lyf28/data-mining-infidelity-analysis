# GSS extraction (task A)

This page documents how `data/raw/gss_clean_full.csv` and `data/processed/gss_clean_balanced.csv` were built from the official General Social Survey file. Two scripts rebuild both files byte for byte:

```text
python scripts/gss_prepare.py      # official .dta -> numeric-code extracts
python scripts/build_clean_gss.py  # extracts -> project files with Chinese labels
```

## Source

| Item | Value |
| --- | --- |
| Release | GSS 1972-2024 Cross-Sectional Cumulative Data, release R3a, Stata format |
| File | `gss7224_r3a.dta` (598 MB, 75,699 rows) |
| Download | [gss.norc.org/get-the-data/stata](https://gss.norc.org/get-the-data/stata); unzip into `data/external/gss/` (not committed, too large for GitHub) |
| Outcome question | `EVSTRAY`: "Have you ever had sex with someone other than your husband or wife while you were married?" Codes 1 yes, 2 no, 3 never married |

`EVSTRAY` was asked from 1991 to 2022. No 2024 respondent has a yes/no answer, so the project files cover 17 survey years: 1991, 1993, 1994, 1996, 1998, 2000, 2002, 2004, 2006, 2008, 2010, 2012, 2014, 2016, 2018, 2021 and 2022.

## Row filters

| Step | Rule | Rows left |
| --- | --- | --- |
| Official file | all respondents, 1972-2024 | 75,699 |
| `gss_prepare.py` | `year >= 1991` | 49,434 |
| `gss_prepare.py` | `EVSTRAY` is 1 or 2 (3 = never married and missing codes dropped); `SEX` present | 25,226 |
| `build_clean_gss.py` | drop `MARITAL = 5` (never married), one inconsistent record | 25,225 |

Balanced file: 21,338 rows after `gss_prepare.py`, 21,337 after the same never-married drop.

## Variable mapping

`pd.read_stata(..., convert_categoricals=False)` reads numeric codes; Stata extended missing values (`.d`, `.i`, `.n` and similar: don't know, inapplicable, no answer) become blank cells. Blanks therefore mix "not asked" with nonresponse. Official code labels for every variable are in [gss_codebook.txt](gss_codebook.txt).

| Project column | GSS variable | Rule |
| --- | --- | --- |
| `id`, `year` | `ID`, `YEAR` | unchanged |
| `weight` | `WTSSPS` | unchanged; person post-stratification weight, the one NORC recommends for 1972-2024 |
| `had_affair` | `EVSTRAY` | 1 yes -> 1; 2 no -> 0 |
| `era` | `YEAR` | 1991-1999 `1990年代`; 2000-2009 `2000年代`; 2010-2022 `2010年後` |
| `sex` | `SEX` | 1 `男`, 2 `女` |
| `age`, `age_group` | `AGE` | age kept; groups <=29, 30-39, 40-49, 50-59, >=60 |
| `cohort_group` | `COHORT` | birth year <=1929, each decade 1930s-1970s, >=1980 |
| `race` | `RACE` | 1 `白人`, 2 `黑人`, 3 `其他` |
| `education_3` | `DEGREE` | 0-1 `高中以下`; 2-3 `大學` (junior college, bachelor's); 4 `研究所` |
| `religion` | `RELIG` | 1 `基督新教`, 2 `天主教`, 4 `無宗教`, every other code `其他宗教` |
| `ever_divorced` | `DIVORCE`, `MARITAL` | `DIVORCE` 1 `是`, 2 `否`; `DIVORCE` is not asked of the currently divorced or separated, so `MARITAL` 3 or 4 -> `是` |
| `marital_now` | `MARITAL` | 1 `已婚`, 2 `喪偶`, 3 `離婚`, 4 `分居` |
| `marriage_happiness` | `HAPMAR` | 1 `很快樂`, 2 `還算快樂`, 3 `不太快樂`; asked only of the currently married |
| `life_happiness` | `HAPPY` | same three labels |
| `has_children`, `children_3` | `CHILDS` | 0 `沒有`, >0 `有`; groups 0, 1-2, 3+ (code 8 = eight or more) |
| `religiosity_3` | `ATTEND` | 0-2 low, 3-5 medium, 6-8 high (never ... several times a week) |
| `work_status` | `WRKSTAT` | 1 and 3 `全職` (3 = has a job, temporarily not at work); 2 `兼職`; 4 `失業`; 5 `退休`; 7 `持家`; 6 and 8 `其他` |
| `income_3` | `REALRINC` | terciles of the full file, cut at 12,870 and 26,950 constant dollars; blank -> `無收入或未回答` |
| `prestige_3` | `PRESTG10` | terciles of the full file, cut at 38 and 49 |
| `attitude` | `XMARSEX` | 1 `總是錯`, 2 `幾乎總是錯`, 3 `有時錯`, 4 `完全沒錯` |
| `same_religion` | `RELIG`, `SPREL` | both present: equal codes `相同`, else `不同` |
| `spouse_edu_gap` | `DEGREE`, `SPDEG` | both present: spouse higher, same or lower `DEGREE` code |

Tercile cut points come from the full file (`quantile(1/3)` and `quantile(2/3)`) and are reused unchanged for the balanced file. `EDUC` and `AGEWED` are extracted but not used: `AGEWED` (age at first marriage) exists only for 1991-1994, so years married cannot be derived.

## Balancing

For every survey year, `gss_prepare.py` keeps all men and samples women without replacement down to the number of men (`DataFrame.sample(n, random_state=42)`). Balancing happens before the never-married drop, which explains the one unequal year below.

## Records flagged in data quality

| Record | Explanation |
| --- | --- |
| 1991: 382 men, 383 women in the balanced file | Respondent `(1991, 87)`, a man, has `MARITAL = 5` (never married) but answered `EVSTRAY = 2`. He was in the balanced sample and was removed afterwards by `build_clean_gss.py`. |
| `(2016, 379)`: cohort label but no age | The official file has `AGE` missing and `COHORT = 1997` for this respondent. Values are kept as recorded. |

Reading the file prints a pandas `UnicodeWarning` about latin-1 fallback for some label strings. Numeric codes are unaffected; the code-label pairs in the codebook were checked by hand.

## Weighting

| Group | Unweighted affair rate | Weighted (`WTSSPS`) |
| --- | --- | --- |
| Men (10,668) | 22.5% | 20.6% |
| Women (14,557) | 13.9% | 12.6% |
| All (25,225) | 17.6% | 16.2% |

Weights lower every rate by about 1.4 percentage points but leave the sex gap in place. The balanced file over-represents men, so its overall rate (18.3%) is not a population estimate; quote the full-file figures above.

## Verification

Re-running `scripts/build_clean_gss.py` on the committed extracts (`data/processed/gss_extract_full.csv`, `data/processed/gss_extract_balanced.csv`) reproduces the committed project files exactly (MD5 `76b4c6308479067f1ca4386bc9b0dd3d` for the full file, `e1780830c39207c657686dfdc9d97054` for the balanced file). The extracts and `results/gss_extraction/report.md` come from running `scripts/gss_prepare.py` on `gss7224_r3a.dta`.
