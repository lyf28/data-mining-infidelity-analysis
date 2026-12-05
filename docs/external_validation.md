# External validation on the 1969 and 1974 surveys (task D)

The checks in [rule_validation.md](rule_validation.md) retest each rule on other GSS respondents. This second check asks whether the proposal's claims also hold for completely different people: the two surveys the proposal was first written for. It also covers what the GSS extract cannot test, because only these two surveys record how long people have been married.

## Data

| Survey | Respondents | Who | Outcome (`affairs > 0`, as in task A's docs) | Affair rate |
| --- | --- | --- | --- | --- |
| 1969 Psychology Today (AER `Affairs`) | 601 | married men (286) and women (315) | any extramarital intercourse in the past year | 25.0% |
| 1974 Redbook (statsmodels `fair`) | 6,366 | married women | any time spent in affairs; reference period not documented | 32.2% |
| GSS 1991-2022, for comparison | 16,087 | currently married (`marital_now=已婚`) | `had_affair = 1` | 13.0% |

Variable definitions come from [task A's dataset documentation](datasets.md) (on the `docs/dataset-validation` branch until it is merged).

## Recoding

Each survey is recoded onto GSS-style labels so that a claim uses the same rule text in every survey. Every comparison still stays inside one survey.

| Column | 1969 | 1974 |
| --- | --- | --- |
| `marriage_happiness`: 很快樂 / 還算快樂 / 不太快樂 | `rating` 5 / 3-4 / 1-2 (very happy / average or above average / somewhat or very unhappy) | `rate_marriage` 5 / 3-4 / 1-2 (very good / fair or good / poor or very poor) |
| `religiousness_3`: 虔誠 / 有一點 / 不虔誠 | `religiousness` 4-5 / 3 / 1-2 (somewhat or very / slightly / anti or not at all) | `religious` 3-4 / 2 / 1 (fairly or strongly / mildly / not) |
| `has_children`: 有 / 沒有 | `children` yes / no | `children` above 0 / 0 |
| `sex`: 男 / 女 | `gender` | always 女 (a survey of women) |
| `years_married_3`: 未滿3年 / 3到10年 / 10年以上 | `yearsmarried` codes 0.125-1.5 / 4-7 / 10-15 | `yrs_married` codes 0.5-2.5 / 6-9 / 13-23 |

The GSS extract measures religion differently: attendance (`religiosity_3`) and affiliation (`religion`). The old surveys only record self-rated religiousness, so P5-P7 compare related but different measures. Years married is stored as one code per interval (for example 1969's 10 stands for 9-11 years), so the band edges are approximate.

## Method

- **Claims.** P1-P7 are the proposal's claims from `rules/proposal_hypotheses.csv`. The GSS side uses that file's rule unchanged. Y1 ("married 10 years or more") is new and has no GSS counterpart.
- **Lift and statuses.** As in the main report, lift is the affair rate of the people a claim covers divided by the affair rate of everyone in the same survey. Each lift has a Wilson 95% interval and gets a status: pass, weak, fail, few (under 30 people) or not applicable.
- **Verdict.** The verdict uses only the two old surveys:
  - robust: significant in every survey that can check the claim
  - supported: right direction everywhere, but not significant in one survey
  - mixed: right direction in one survey, wrong in the other
  - not replicated: wrong direction in every survey
  - insufficient: no survey has 30 covered people
- **GSS comparison.** The old surveys only include married people, so the GSS column uses currently married respondents. Its lifts therefore differ from the main report, which compares with all respondents.
- **Adjusted comparisons.** These compare two groups and report a risk ratio: the affair rate of the first group divided by that of the second. The adjusted ratio is the Mantel-Haenszel estimate, with a Greenland-Robins 95% interval: people are compared only with others who share the same stored code (years married, age, or the original 1-5 marriage rating). A code group that has only one of the two groups is left out, so it does not count.

## Run it

```text
python scripts/external_validation.py
```

The script writes `results/validation/external/`:

| File | Content |
| --- | --- |
| `report.md` | Every table below, with the figures. |
| `claim_checks.csv` | Lifts, intervals and statuses for each claim in each survey. |
| `adjusted_ratios.csv` | Crude and adjusted risk ratios. |
| `group_rates.csv` | Affair rates behind the figures. |
| `survey_lifts.png`, `years_married.png`, `years_married_by_happiness.png`, `children_by_years.png` | Slide-ready figures with Traditional Chinese labels. |

The tests in `tests/test_external_validation.py` rerun the script and compare its output with the committed files.

## Findings

| ID | Claim | GSS (currently married) | 1969 | 1974 | Verdict |
| --- | --- | --- | --- | --- | --- |
| P1 | Men (risk) | 1.29 | 1.09 (0.90-1.31) | women only | supported |
| P2 | Not too happy marriage (risk) | 2.30 | 2.00 | 2.05 | robust |
| P3 | Very happy marriage (protective) | 0.77 | 0.59 | 0.56 | robust |
| P4 | Has children (protective) | 1.05 | 1.15 | 1.22 | not replicated |
| P5 | Religious (protective) | 0.78 | 0.71 | 0.83 | robust |
| P6 | Not religious (risk) | 1.22 | 1.15 (0.93-1.41) | 1.24 | supported |
| P7 | Not too happy + not religious (risk) | 2.69 | 1.82 | 2.18 | robust |
| Y1 | Married 10 years or more (risk) | not measured | 1.21 | 1.34 | robust |

The proposal made four guesses (section 5). Across three surveys spanning 1969 to 2022:

- **"Unhappy marriages lead to affairs; the strongest factor."** Supported in all three surveys, and the strongest of the four factors. An unhappy marriage roughly doubles the affair rate (lift 2.0-2.3). A very happy one cuts it to 0.56-0.77 of the average. Comparing only people married equally long changes little: the risk ratio goes from 2.38 to 2.18 in 1969 and from 2.22 to 1.98 in 1974.
- **"The longer the marriage, the more affairs; it may depend on satisfaction."** Longer marriages do report more affairs, but mostly in the first years:
  - 1974: from 4% in the first year to 42% at about 9 years, then flat.
  - 1969, which asked only about the past year: from about 10% in the first year to 30% after about 10 years.

  The rise appears at every level of marital happiness:
  - 1974: 14% to 26% for very happy marriages; 60% to 72% for not too happy ones.
  - Comparing people with the same marriage rating, the ratio for 10+ years is 1.48 (1.39-1.58) in 1974 and 1.28 (0.97-1.68, not significant) in 1969.

  So satisfaction does not explain it away. But years married moves closely with age (correlation 0.78 in 1969, 0.89 in 1974), so these data cannot say whether it is the marriage or the age.
- **"Having children prevents affairs; it may only reflect years married."** The popular claim fails in every survey. In the GSS, parents and non-parents differ little (1.05). In both old surveys, parents report more affairs (crude ratio 1.81 in 1969, 1.89 in 1974). Comparing people married about as long shrinks the gap to 1.18 (0.81-1.73) and 1.16 (1.05-1.30). Comparing people of the same age instead leaves 1.46 and 1.61. So the proposal's guess is right: the gap mostly reflects how long people have been married. Parents simply tend to have been married longer.
- **"Religious people are more faithful."** Supported. Religious respondents report fewer affairs in all three surveys (0.71-0.83). Non-religious respondents report more (1.15-1.24); the 1969 result is not significant.

Men report more affairs in the GSS (1.29), but in 1969 the gap is small and not significant (1.09). The 1974 survey has no men.

## Interpreting the results

- Both old surveys are US magazine readers who chose to answer, in 1969 and 1974; they represent neither the US then nor Taiwan now. There are no survey weights. Task A's notes say the 1974 file is Fair's (1978) estimation sample: employed women in their first marriage.
- The three outcomes differ:
  - 1969: the past year.
  - 1974: a time-in-affairs measure whose reference period is undocumented.
  - GSS: recode unverified, see task A's docs.

  Compare directions and lifts, not affair rates.
- In the 1974 file, `affairs` × `yrs_married` takes only 14 distinct values among respondents with an affair. The stored value is therefore scaled by marriage length. If the underlying question covers the whole marriage, longer marriages have simply had more time to include an affair. The 1969 question covers only the past year and still shows the rise, so that cannot be the whole explanation.
- The recoding is a judgment call: the old rating scales have five levels with different wording, and religiousness is self-rated rather than attendance.
- Years married, age and having children are closely linked. Mantel-Haenszel adjustment removes one of them at a time, and only within the coarse stored codes.
- Eight claims in two surveys give 15 checks (P1 cannot be checked in 1974), so an occasional pass could be chance. The marital happiness results are far beyond that.
- All results are associations, not causes.
