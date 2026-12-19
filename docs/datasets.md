# Datasets

The repository contains three survey sources and a GSS subset. Dimensions refer to the committed CSVs; reproduce counts with `python scripts/validate_datasets.py`.

| File | Source and population | Survey years | Rows x columns |
| --- | --- | --- | --- |
| `data/raw/affairs_women_1974.csv` | Redbook; employed women in first marriages | 1974 | 6,366 x 9 |
| `data/raw/affairs_both_1969.csv` | Psychology Today; employed men and women in first marriages | 1969 | 601 x 9 |
| `data/raw/gss_clean_full.csv` | Cleaned project extract of the US General Social Survey | 1991-2022, selected years | 25,225 x 25 |
| `data/processed/gss_clean_balanced.csv` | Subset of the full project extract | Same 17 years | 21,337 x 25 |

The magazine survey populations and restrictions are described in [Fair (1978), Section III](https://fairmodel.econ.yale.edu/rayfair/pdf/1978a200.pdf). These voluntary-response samples are not representative of the US population. The [official GSS](https://gss.norc.org/about-the-gss.html) surveys US adults; the project files contain translated labels and derived variables, rather than untouched official releases.

## Fair / Redbook

Acquired with `statsmodels.datasets.fair.load_pandas()`. Definitions follow the [statsmodels dictionary](https://www.statsmodels.org/stable/datasets/generated/fair.html); listed numeric codes are observed in this CSV.

| Column | Definition and codes |
| --- | --- |
| `rate_marriage` | Marriage quality: 1 very poor, 2 poor, 3 fair, 4 good, 5 very good. |
| `age` | Grouped age in years: 17.5, 22, 27, 32, 37, 42. |
| `yrs_married` | Approximate years married: 0.5, 2.5, 6, 9, 13, 16.5, 23. |
| `children` | Coded child count: 0, 1, 2, 3, 4, 5.5; fractional endpoint represents a group. |
| `religious` | Self-rated religiousness: 1 not, 2 mildly, 3 fairly, 4 strongly. |
| `educ` | 9 grade school; 12 high school; 14 some college; 16 college graduate; 17 some graduate school; 20 advanced degree. |
| `occupation` | 1 student; 2 agriculture or semi/unskilled work; 3 white-collar; 4 teaching/care/arts/technical/skilled work; 5 management/business; 6 advanced-degree profession. |
| `occupation_husb` | Husband's occupation, using the same six codes. |
| `affairs` | Nonnegative time-in-affairs measure; physical units are not specified in the package dictionary. |

The binary outcome used in validation is `affairs > 0`. It is calculated in memory, not added to the CSV. There is no gender column, respondent ID, survey-year column, or weight.

## AER Affairs / Psychology Today

Acquired with `statsmodels.datasets.get_rdataset("Affairs", "AER")` via Rdatasets. Definitions follow the [AER dictionary](https://search.r-project.org/CRAN/refmans/AER/html/Affairs.html).

| Column | Definition and codes |
| --- | --- |
| `affairs` | Past-year extramarital intercourse frequency: 0 none; 1 once; 2 twice; 3 three times; 7 represents 4-10; 12 combines monthly, weekly, and daily. |
| `gender` | `male`, `female`. |
| `age` | Grouped years: 17.5 under 20; 22=20-24; 27=25-29; 32=30-34; 37=35-39; 42=40-44; 47=45-49; 52=50-54; 57=55+. |
| `yearsmarried` | Grouped years: .125 up to 3 months; .417=4-6 months; .75=6-12 months; 1.5=1-2 years; 4=3-5; 7=6-8; 10=9-11; 15=12+. |
| `children` | Children in the marriage: `yes`, `no`. |
| `religiousness` | 1 anti-religious, 2 not religious, 3 slightly, 4 somewhat, 5 very. |
| `education` | 9 grade school; 12 high school; 14 some college; 16 college graduate; 17 graduate work; 18 master's; 20 advanced degree. |
| `occupation` | Reverse Hollingshead classification, codes 1-7; detailed labels are not supplied here. |
| `rating` | Marriage happiness: 1 very unhappy, 2 somewhat unhappy, 3 average, 4 above average, 5 very happy. |

Validation uses `affairs > 0`. Code 12 is a collapsed category, not an exact event count. The CSV has no respondent IDs, survey-year column, or weights.

## GSS project extracts

Official references: [NORC documentation and codebooks](https://gss.norc.org/get-documentation.html). Both files cover **1991, 1993, 1994, 1996, 1998, 2000, 2002, 2004, 2006, 2008, 2010, 2012, 2014, 2016, 2018, 2021, and 2022**.

The table gives English glosses of the stored Traditional Chinese labels. The source release (GSS 1972-2024 cumulative file, R3a), inclusion rules, variable mappings, grouping thresholds, missing-code handling and balancing are documented in [GSS extraction](gss_extraction.md); `scripts/gss_prepare.py` and `scripts/build_clean_gss.py` rebuild both files from the official download.

| Column(s) | Stored meaning or categories |
| --- | --- |
| `id`, `year` | Respondent identifier and survey year; use the pair as the unique key. |
| `weight` | GSS `WTSSPS` person post-stratification weight, unchanged. |
| `had_affair` | GSS `EVSTRAY`: 1 = yes, 0 = no; "never married" answers excluded. |
| `era` | 1990s, 2000s, 2010 onward; includes 2021 and 2022 in the last group. |
| `sex` | Male (`男`), female (`女`). |
| `age`, `age_group` | Age in years; groups: 29 or younger, 30-39, 40-49, 50-59, 60 or older. |
| `cohort_group` | Before 1930; decades 1930s through 1970s; 1980 onward. |
| `race` | White, black, other. |
| `education_3` | High school or below, college, graduate school. |
| `religion` | Protestant, Catholic, other religion, none. |
| `ever_divorced` | Yes/no divorce-history label. |
| `marital_now` | Married, divorced, separated, widowed. |
| `marriage_happiness`, `life_happiness` | Separate happiness measures: very happy, pretty happy, not too happy. |
| `has_children`, `children_3` | Presence: yes/no; count groups: none, 1-2, 3 or more. |
| `religiosity_3` | Attendance groups: low/almost never, medium/occasionally, high/almost weekly. |
| `work_status` | Full time, part time, unemployed, retired, keeping house, other. |
| `income_3` | Low, medium, high, no income or unanswered. |
| `prestige_3` | Low, medium, high occupational-prestige groups. |
| `attitude` | Always wrong, almost always wrong, sometimes wrong, not wrong at all. |
| `same_religion` | Same/different religion comparison. |
| `spouse_edu_gap` | Same education, spouse higher, spouse lower. |

Official EVSTRAY asks about ever having sex outside marriage while married ([2022 codebook, p. 685](https://gss.norc.org/content/dam/gss/get-documentation/pdf/codebook/GSS%202022%20Codebook.pdf#page=748)). `had_affair` is recoded from it; the mapping and the numeric-code extracts (`data/processed/gss_extract_*.csv`) are in [GSS extraction](gss_extraction.md). Stored weights are unchanged in the subset; equal sex counts alone do not establish population representativeness.

## Comparing the sources

Fair records a fractional time measure; AER records grouped past-year frequency; GSS stores a binary outcome recoded from `EVSTRAY` (ever, while married). Marriage ratings and religiousness use different scales. Fair has coded child counts and two occupation fields; AER has child presence and one occupation field; GSS has grouped child counts, work status, and prestige. These measures should not be pooled as interchangeable variables. All validation prevalence figures are unweighted sample proportions; see [data quality](data_quality.md) for counts and balancing results.
