# Rules by sex (task E)

Task E mines risk and protective rules for men and women separately, hands them to task D for validation, and asks whether the same condition goes with the same difference in affair rates for both sexes (contrast-set mining). Results: [results/rules_by_sex/report.md](../results/rules_by_sex/report.md). Hand-over file: [rules/E_by_sex.csv](../rules/E_by_sex.csv).

## Data and populations

- GSS project extract `data/raw/gss_clean_full.csv`, **discovery split only** (`data/splits/gss_holdout_split.csv`). The holdout is never read, so task D's holdout check stays an independent replication.
- Populations: currently married men (`sex=男 & marital_now=已婚`, 5,304 discovery respondents, affair rate 17.0%) and currently married women (`sex=女 & marital_now=已婚`, 5,990, 9.6%). Every rule's lift is relative to its own population.

**Why only the currently married.** `marriage_happiness`, `same_religion` and `spouse_edu_gap` exist only for respondents with a spouse. Mined on everyone, a condition on them also means "currently married", and the miner mostly rediscovers that married respondents report fewer affairs than divorced ones (a first run on all respondents chose `same_religion=相同` and `spouse_edu_gap=...` as protective for exactly this reason). `--all-marital` reproduces that version.

## Conditions

13 columns describe the respondent and the marriage: `age_group`, `race`, `education_3`, `religion`, `marriage_happiness`, `life_happiness`, `children_3`, `religiosity_3`, `work_status`, `income_3`, `prestige_3`, `same_religion`, `spouse_edu_gap`. Blank cells are not items.

Left out on purpose:

| Column | Reason |
| --- | --- |
| `sex`, `marital_now` | They define the population. |
| `ever_divorced`, `attitude` | May follow an affair rather than precede it ([rule_validation.md](rule_validation.md)). |
| `era`, `cohort_group` | Survey timing, and a second coding of `age_group`. |
| `has_children` | Determined by `children_3`. |
| `id`, `year`, `weight`, `had_affair`, `age` | Not allowed in rules (`rule_tools.NOT_CONDITIONS`). |

## Method

1. **Frequent itemsets (Apriori).** Level-wise search up to 3 conditions; an itemset must cover at least 100 discovery respondents of that population (about 43 expected in the holdout, above task D's minimum of 30). Two labels of the same column are never combined.
2. **Rule test.** Every itemset is a candidate rule `itemset -> had_affair = 1`. A one-sided Fisher exact test compares covered with uncovered respondents of the same population. P-values are adjusted with the Benjamini-Hochberg false discovery rate over all candidates of both sexes (9,716 tests).
3. **Filters.** q < 0.05; lift >= 1.2 (risk) or <= 0.83 (protective); and **productive** (Webb 2007): each added condition must move the rate at least 2 percentage points further from the base rate than every shorter rule it extends, and a one-sided Fisher test must show that the respondents the last condition removes differ in the claimed direction (p < 0.05). This drops combinations that only borrow the strength of one of their parts.
4. **Hand-over list.** Only rules with at most two conditions and no ambiguous label (`income_3=無收入或未回答`, `work_status=其他`, `race=其他`, `religion=其他宗教`), so every rule reads as one sentence. Three kinds, per sex:
   - **strongest** (`E-MS..`, `E-FS..`): per direction, the 2 rules with the best conservative lift (Wilson lower bound for risk, upper bound for protective, relative to the base rate), so a strong rule on few respondents does not outrank a slightly weaker one on many.
   - **synergy** (`E-MX..`, `E-FX..`, "1+1>2"): two-condition rules whose rate is at least 1.25 times beyond the stronger of their two single conditions (risk: higher; protective: lower). Per direction, the 2 with the largest such gap.
   - **sex-specific** (`E-MG..`, `E-FG..`): the rule's rate ratio differs between men and women in the contrast (p < 0.01, unadjusted; exploratory), and the other sex shows no such effect (lift below 1.1 for a risk rule, above 0.91 for a protective one). Up to 2 per sex.

   The same conditions are never handed over twice for one sex. Each rule's `note` records its kind and discovery statistics.
5. **Contrast.** For each itemset frequent in both sexes, the rate ratio (covered / uncovered, within one sex) of men and women is compared with a z-test on the log ratios. Primary family: the 44 single conditions, BH-adjusted among themselves. Exploratory family: all 4,098 shared itemsets, BH-adjusted separately.

`ratio of ratios` = men's rate ratio / women's. Above 1, the condition separates men more strongly; below 1, women.

## Run it

```text
python scripts/mine_rules_by_sex.py
python scripts/validate_rules.py --check-only --rules rules/E_by_sex.csv
python -m pytest tests/test_task_e.py
```

Options: `--min-count`, `--max-len`, `--alpha`, `--min-lift`, `--min-gain`, `--per-kind`, `--handover-max-len`, `--min-synergy`, `--contrast-p`, `--all-marital`, `--no-figures`. Outputs in `results/rules_by_sex/`:

| File | Content |
| --- | --- |
| `report.md` | Populations, hand-over rules, contrast tables. |
| `candidate_rules.csv` | Every frequent itemset with n, rate, interval, lift, p, q and the productive flag. |
| `selected_rules.csv` | The hand-over rules with their kind, discovery statistics, and the rate of their stronger single condition (`best_part_rate`, `synergy`). |
| `sex_contrast.csv` | Every shared itemset: both sexes' rates, rate ratios, z-test, q (all) and q_single (single conditions). |
| `selected_rules.png`, `sex_contrast.png` | Slide figures. |

## Findings (discovery split; replication is task D's)

- **Marital unhappiness is the strongest condition for both sexes.** "Not too happy" marriages: 44.2% of men (lift 2.60) and 22.9% of women (lift 2.39). It is the top risk rule in both lists.
- **Most conditions work the same way for men and women.** Of 44 single conditions, 42 show no difference in rate ratio between the sexes after FDR adjustment, and none of the 4,098 combinations does. Men report affairs more often (17.0% vs 9.6%), but what raises or lowers the rate is largely shared.
- **Two exceptions** (single conditions, q = 0.012):
  - *Full-time work* goes with a higher rate for women (rate ratio 1.19) but a lower one for men (0.84).
  - *No income or no answer* goes with a lower rate for women (0.74) but not for men (1.08). This label mixes "no income" with "did not answer", so it is hard to interpret.
- Low religious attendance raises the rate more for women (1.55) than men (1.19), and having three or more children only for men (1.32 vs 1.01); neither survives the adjustment (q = 0.095).
- **Hand-over highlights** (19 rules; full list in the report):
  - "Merely pretty happy" is not safe: men 21.0%, women 12.5%, against 13.4% and 6.8% for "very happy" (single conditions, not handed over separately).
  - Women with low income married across religions: 17.7% (lift 1.84), while each condition alone gives about 11% (`E-FS02`).
  - Women still working full time at 60 or older: 15.7% (lift 1.64), against at most 10.5% for either condition alone (`E-FX01`).
  - Retired men with no religion, or retired men whose wife has a different religion: about 28% (lift 1.6; `E-MX01`, `E-MX02`).
  - Rarely attending church with a low income goes with 16.1% for women (lift 1.68) but changes nothing for men (16.8%, lift 0.99) (`E-FG01`).
  - Middle income with a better-educated spouse: lower for men (10.4%, lift 0.61) but higher for women (14.2%, lift 1.48) (`E-MG01`; exploratory, contrast q = 0.075).
  - Childless women who attend church weekly: 3.1% (lift 0.33), against about 7% for either condition alone (`E-FX03`).
- All of these rest on 100-570 discovery respondents. Treat them as hypotheses until task D's holdout check; the sex-specific ones also rely on an unadjusted contrast p-value.

Two interaction patterns seen while comparing the sexes (the "very happy" vs "pretty happy" gap is larger under 40) are handed to task D as hypotheses: [interactions](interactions.md).

Robustness (bootstrap, settings, survey weights, era) of the 19 hand-over rules: [robustness](robustness.md) — 12 grade A, 7 grade B, none C.

## Limits

- Associations in self-reported survey data, not causes, and not predictions about any individual.
- `had_affair` is lifetime: the affair may have happened in an earlier marriage, while happiness, income and work describe the present.
- Restricting to the currently married leaves out divorced, separated and widowed respondents, who report affairs most often.
- Rules are unweighted; task D's weighted check covers the survey design.
- 9,716 rule tests: the FDR controls the share of false discoveries among the significant rules, not the chance of any single false one.
