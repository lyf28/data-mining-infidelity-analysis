# Dataset documentation

The four CSVs represent three survey sources. Counts below are observed in the committed files and reproduced by `python scripts/validate_datasets.py`. [Data quality](data_quality.md) contains full missingness, types, frequencies, hashes, and year-level comparisons.

**Evidence convention:** source definitions are linked; observed values describe these CSVs; undocumented transformations require confirmation. A `raw` directory does not establish an untouched official release. Validation does not change any CSV.

## Fair / Redbook, 1974

File: `data/raw/affairs_women_1974.csv`; **6,366 records, 9 variables**. The acquisition script exports `statsmodels.datasets.fair.load_pandas().data` without an index. The authoritative dictionary is the [statsmodels Fair documentation](https://www.statsmodels.org/stable/datasets/generated/fair.html). Fair's paper identifies the women-only 1974 Redbook survey; its estimation sample was employed, first-married respondents with relevant questions answered ([Section III](https://fairmodel.econ.yale.edu/rayfair/pdf/1978a200.pdf)).

Package definitions and observed codes follow. Numeric storage does not make ordinal codes continuous measurements.

| Column | Meaning and values |
| --- | --- |
| `rate_marriage` | Marriage assessment: 1 very poor, 2 poor, 3 fair, 4 good, 5 very good. |
| `age` | Coded age in years; observed 17.5, 22, 27, 32, 37, 42. Grouped approximations. |
| `yrs_married` | Approximate marriage duration in years: 0.5, 2.5, 6, 9, 13, 16.5, 23. |
| `children` | Coded child count: 0, 1, 2, 3, 4, 5.5. The fractional endpoint represents a category. |
| `religious` | 1 not religious, 2 mildly, 3 fairly, 4 strongly. |
| `educ` | 9 grade school; 12 high school; 14 some college; 16 college graduate; 17 some graduate school; 20 advanced degree. |
| `occupation` | 1 student; 2 agriculture or semi/unskilled work; 3 white-collar; 4 teaching/care/arts/technical/skilled work; 5 management/business; 6 advanced-degree profession. |
| `occupation_husb` | Husband's occupation, same six codes. |
| `affairs` | Nonnegative fractional time-in-affairs measure, not a literal count of partners. |

The package does not specify physical units or the reconstruction formula for `affairs`. Those details and complete grouped-variable endpoint mappings remain to be verified against the original source table before interpreting magnitudes. Do not label this column an annual event count or a percentage.

The validation-only target is `1` when `affairs > 0`, otherwise `0` for valid nonnegative values. Missing, negative, nonnumeric, or infinite outcomes fail validation rather than becoming zero. The CSV has no binary label, respondent identifier, survey-year field, gender field, or survey weight. Women-only coverage comes from provenance, not a stored gender column. All nine columns load as `float64`; no missing cells are observed.

## AER Affairs / Psychology Today, 1969

File: `data/raw/affairs_both_1969.csv`; **601 records, 9 variables**. The acquisition script uses `statsmodels.datasets.get_rdataset("Affairs", "AER").data`, an Rdatasets distribution of AER. The [AER dictionary](https://search.r-project.org/CRAN/refmans/AER/html/Affairs.html) identifies Psychology Today's 1969 cross-section and Greene's textbook supplement in its source chain.

Definitions follow AER; codes also occur locally.

| Column | Meaning and codes |
| --- | --- |
| `affairs` | Past-year extramarital intercourse frequency: 0 none; 1 once; 2 twice; 3 three times; 7 represents 4-10; 12 combines monthly, weekly, daily. |
| `gender` | `female`, `male`. |
| `age` | Grouped years: 17.5 under 20; 22=20-24; 27=25-29; 32=30-34; 37=35-39; 42=40-44; 47=45-49; 52=50-54; 57=55+. |
| `yearsmarried` | Grouped years: .125 up to 3 months; .417=4-6 months; .75=6-12 months; 1.5=1-2 years; 4=3-5; 7=6-8; 10=9-11; 15=12+. |
| `children` | Presence in marriage: `yes`, `no`. |
| `religiousness` | 1 anti-religious; 2 not religious; 3 slightly; 4 somewhat; 5 very. |
| `education` | 9 grade school; 12 high school; 14 some college; 16 graduate; 17 graduate work; 18 master's; 20 advanced degree. |
| `occupation` | Reverse Hollingshead classification, integers 1-7. Detailed labels remain unverified. |
| `rating` | Marriage happiness: 1 very unhappy; 2 somewhat unhappy; 3 average; 4 above average; 5 very happy. |

The binary target uses the same in-memory `affairs > 0` rule. Code 12 combines frequencies, so it is not an exact event count. There are 315 women and 286 men. No year, respondent ID, or weight column is stored. `age` and `yearsmarried` load as `float64`, `gender` and `children` as `object`, and the others as `int64`. No missing cells are observed.

The [author's later teaching-data page](https://fairmodel.econ.yale.edu/rayfair/pdf/2011b.htm) describes 602 Psychology Today observations, whereas this extract and the 1978 paper use 601. The additional teaching-file observation and selection history have not been reconciled here. Validation uses the committed AER extract's 601-row reference.

## GSS full project extract

File: `data/raw/gss_clean_full.csv`; **25,225 records, 25 variables**. Official documentation is available from [NORC's GSS portal](https://gss.norc.org/get-documentation.html). Commit `b8a0bdc` introduced the CSV without an upstream release identifier, download procedure, cleaning script, or variable mapping. Translated labels and derived groups identify it as a **cleaned/transformed project extract**.

The official GSS has surveyed adults in the United States since 1972 to track social attitudes and behavior ([NORC background](https://gss.norc.org/about-the-gss.html)). Its official sampling properties cannot be transferred to this selected project extract without the missing provenance.

Observed survey years: **1991, 1993, 1994, 1996, 1998, 2000, 2002, 2004, 2006, 2008, 2010, 2012, 2014, 2016, 2018, 2021, 2022**. These are years present here, not a complete official wave or questionnaire inventory.

Descriptions below are English glosses of stored labels and column names. Original GSS variables, filters, and recoding rules are **unverified**, except where an official comparison is explicitly identified. Exact source labels are preserved as Unicode escapes in the validator's `GSS_CATEGORIES`; CSVs retain their Traditional Chinese labels. Unknown labels are escaped in reports rather than silently translated.

| Column | Observed values or provisional meaning; confirmation needed |
| --- | --- |
| `id` | Integer identifier; unique with `year`. Original mapping and person linkage unknown. |
| `year` | Integer survey year, listed above. |
| `weight` | Positive numeric values, approximately 0.105-10.446; original weight identity undocumented. |
| `had_affair` | Integer 0/1. Intended no/yes meaning inferred from name; recode unverified. |
| `era` | 1990s, 2000s, 2010 onward; last group includes 2021 and 2022. |
| `sex` | Female (`\u5973`), male (`\u7537`); no missing/additional values. Not a verified gender-identity measure. |
| `age` | Numeric, observed 18-89 years; treatment of upper endpoint unknown. |
| `age_group` | 29 or younger; 30-39; 40-49; 50-59; 60 or older. |
| `cohort_group` | Before 1930; decades 1930s through 1970s; 1980 onward. Birth-year source unknown. |
| `race` | White, black, other. Original response collapsing unknown. |
| `education_3` | High school or below, college, graduate school. Exact cutoffs unknown. |
| `religion` | Protestant, Catholic, other religion, none. Denomination mapping unknown. |
| `ever_divorced` | Yes/no history label; original question and remarriage handling unknown. |
| `marital_now` | Married, divorced, separated, widowed; no never-married category observed. Inclusion rule unknown. |
| `marriage_happiness` | Very happy, pretty happy, not too happy. Eligibility and blank reasons unknown. |
| `life_happiness` | Same three happiness labels; separate construct from marital happiness. |
| `has_children` | Yes/no; original child definition unknown. |
| `children_3` | None, 1-2, 3 or more. |
| `religiosity_3` | Attendance: low/almost never, medium/occasionally, high/almost weekly. Not a verified belief scale. |
| `work_status` | Full time, part time, unemployed, retired, keeping house, other. |
| `income_3` | Low, medium, high, no income or unanswered. Currency, period, income unit, boundaries unknown. |
| `prestige_3` | Low, medium, high. Original occupational scale and cutoffs unknown. |
| `attitude` | Always wrong, almost always wrong, sometimes wrong, not wrong at all. Question mapping unverified. |
| `same_religion` | Same/different; comparison partner and source variable unverified. |
| `spouse_edu_gap` | Same, spouse higher, spouse lower; magnitude and underlying coding unknown. |

`id`, `year`, and `had_affair` load as `int64`; `weight` and `age` as `float64`; others as `object`. The target, keys, sex, and weights have no missing cells. Covariate missingness is substantial and uneven. No blank does not imply no nonresponse, especially for `income_3`. Routing, not asked, refusal, and original missing codes cannot be distinguished here.

### Outcome provenance

The official [2022 GSS codebook, EVSTRAY](https://gss.norc.org/content/dam/gss/get-documentation/pdf/codebook/GSS%202022%20Codebook.pdf#page=748) describes ever having sex outside marriage while married: 1 yes, 2 no, 3 never married, plus reserved missing codes. This is a **candidate source**, not verified provenance for `had_affair`. EVSTRAY is absent, so its mapping, never-married exclusions, reserved-code handling, and year-to-year comparability cannot be checked directly. Validation confirms only a nonmissing binary target; positive/negative counts refer to stored 1/0.

### Weight interpretation

Official releases have named survey weights and release-specific recommendations; see [NORC Methodological Report 137](https://gss.norc.org/content/dam/gss/get-documentation/pdf/reports/methodological-reports/GSS%20MR137%20Poststratification%20Weights.pdf). The name `weight` cannot establish WTSSALL, WTSSPS, WTSSNRPS, or any other mapping. No strata/PSU fields are present. Validation checks finite, positive, nonmissing weights and reports ranges; it does not estimate population prevalence or design-based uncertainty.

## GSS balanced project subset

File: `data/processed/gss_clean_balanced.csv`; **21,337 records, 25 variables**, with the same schema, labels, years, target caveats, and provenance uncertainties. See the [quality report](data_quality.md) for the calculations.

All rows match full-data `(year, id)` keys and all fields, including weights and missing cells. All 10,668 men are retained; 10,669 of 14,557 women are retained, removing 3,888 female rows. Sixteen years have equal male/female counts; **1991 has 382 men and 383 women**. This one-row excess explains the odd total without missing or extra sex values. Balance is approximate overall and not exact in every year. The algorithm, seed, and reason for the extra row are undocumented; membership cannot identify the procedure.

Sex selection changes target prevalence, covariate composition, and the relative contributions of years. Original weights remain unchanged, without a documented adjustment for subset selection. Equal sex counts do not establish population representativeness or repair unknown selection/measurement bias. This phase does not regenerate the subset or change balancing.

## Differences and interpretation limits

| Feature | Fair 1974 | AER 1969 | GSS project files |
| --- | --- | --- | --- |
| Outcome | Fractional time measure | Collapsed past-year frequency | Binary, recode undocumented |
| Marriage assessment | Five quality levels | Five happiness levels | Three happiness groups, many blanks |
| Religiousness | Four self-rating levels | Five levels including anti-religious | Grouped attendance |
| Children | Coded number | Presence/absence | Presence and count groups |
| Occupation | Six codes, respondent and husband | Seven reverse Hollingshead codes | Work status, prestige groups |
| Sex coverage | Women by provenance | Women and men | Female/male labels |
| Time | Single survey, no year field | Single survey, no year field | Seventeen observed years |
| Weights | Absent | Absent | Present, identity unverified |

Names alone do not establish equivalent constructs, reference periods, codes, or populations. Magazine-response selection, sensitive self-report, grouped measurements, historical context, and undocumented transformations limit interpretation. Fair/AER repeated profiles do not prove repeated respondents because IDs are absent. Examine associations within each source before proposing harmonization. Causal claims and population comparisons are unsupported by these checks.

Before analysis, obtain GSS release/cleaning code, verify target and weight mappings, explain missingness and thresholds, review the cohort-without-age record, and document balancing. Preprocessing, EDA, and models remain future work.
