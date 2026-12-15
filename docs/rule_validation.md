# Rule validation (task D)

Task D takes the risk and protective rules found by task C (whole sample) and task E (men and women separately) and asks whether each one still holds when we look at the data differently. A rule that only holds in the rows it was found in is a pattern of that sample, not a finding. This page explains the checks, how to run them, and what they show so far.

All analysis uses the GSS project extract `data/raw/gss_clean_full.csv` (25,225 respondents, `had_affair` = 1 for 17.6%). Results: [results/validation/full/report.md](../results/validation/full/report.md). A second check repeats the proposal's claims in the 1969 and 1974 surveys: [external_validation.md](external_validation.md).

## The four checks

| Check | Question | How |
| --- | --- | --- |
| 1. Other people (換一批人檢查) | Does the rule hold for respondents it was not found on? | Rates in the 30% **holdout split**, and separately in each survey era (1990s, 2000s, 2010 onward). |
| 2. Never divorced (只看沒離過婚的人) | Does it hold among people with no divorce history? | Rates among `ever_divorced = 否` only (14,174 respondents, 10.0% affair rate). |
| 3. Weighted rate (加權外遇率) | Does it survive the survey weights? | Rates weighted by the stored `weight` column. |
| 4. Decision tree (決策樹) | Does an independent method pick the same conditions? | A tree grown on the discovery split; its splits and leaves are compared with the rules. |

**Lift** is the affair rate of the respondents a rule covers divided by the affair rate of everyone in the same group (the holdout, one era, the never-divorced respondents, or a rule's own population such as men only). A risk rule claims lift > 1, a protective rule lift < 1.

### Why these checks

- **Holdout.** Searching many combinations always finds some that look strong by chance. `data/splits/gss_holdout_split.csv` assigns every respondent to `discovery` (70%) or `holdout` (30%), stratified by year x sex x outcome so both parts have the same affair rate. It is built from a SHA-256 hash of `year` and `id`, so `python scripts/make_holdout_split.py` reproduces it exactly on any machine. Rules should be mined on the discovery rows only (see [rules/README.md](../rules/README.md)).
- **Eras.** Each survey wave interviews different people, so the three eras are three further samples. They also show whether an association is fading or growing over time.
- **Never divorced.** `had_affair` counts an affair in any marriage. Divorced respondents had more years and more marriages in which one could happen, and an affair can itself end a marriage. Divorce history is the strongest single split in the tree, so a rule can look important only because it picks out divorced people. Restricting to respondents who never divorced removes that route. Rules that require divorce (for example `ever_divorced=是`) are marked *not applicable*.
- **Weights.** Survey respondents are not selected with equal chances; raw rates can be off. The weighted rate is the sum of `weight x had_affair` over the sum of `weight`. Its 95% interval uses Kish's effective sample size, (sum w)^2 / sum w^2.
- **Decision tree.** Association rules and trees search in different ways. If the tree also splits on a rule's columns, the rule is not an artefact of one search method. The tree's leaves are themselves rules and go through checks 1-3.

### Statuses and verdicts

Each check gets a status:

| Status | Meaning |
| --- | --- |
| pass | The 95% Wilson interval of the covered respondents' rate lies entirely on the claimed side of the group's rate. Eras: right side in every era. |
| weak | Right side, but the interval overlaps the group's rate. Eras: right side in all but one era. |
| fail | Wrong side or no difference. |
| few | Fewer than 30 covered respondents (eras: fewer than two eras with 30). |
| not applicable | Nobody in that subset can meet the rule. |

The verdict combines checks 1-3. The tree comparison is informational.

| Verdict | Rule |
| --- | --- |
| robust | Every applicable check passes. |
| supported | Nothing fails, but at least one check is only weak. |
| mixed | The holdout agrees, but another check fails (the reason column says which). |
| not replicated | The holdout rate is on the wrong side or equal. |
| insufficient | Fewer than 30 covered respondents in the holdout. |

The verdict does not account for the number of rules checked. As a separate guard, `rule_checks.csv` reports `holdout_p`, a one-sided exact binomial test of the covered respondents' holdout rate against the group's holdout rate in the claimed direction, and `holdout_q`, its Benjamini-Hochberg adjustment over all rules in the run (false discovery rate 0.05, `FDR_Q`). Tree leaves get `holdout_p` only, because they are not claims handed over for testing. Like the Wilson intervals, the test treats the group's rate as known.

## Run it

Python 3.10 or newer, from the repository root:

```text
python -m venv .venv
python -m pip install -r requirements.txt
python scripts/validate_rules.py
python -m pytest
```

Activate the environment first (`.venv\Scripts\Activate.ps1` on Windows PowerShell, `source .venv/bin/activate` on macOS/Linux).

`validate_rules.py` reads every `rules/*.csv`, runs the checks, grows the tree, and writes `results/validation/full/`:

| File | Content |
| --- | --- |
| `report.md` | Base rates, one row per rule with every check, the tree and its leaves. |
| `rule_checks.csv` | All numbers per rule (rates, intervals, lifts, statuses, holdout p and q, verdict). |
| `tree_leaf_checks.csv` | The same for each tree leaf. |
| `tree.txt` | The fitted tree as text. |
| `decision_tree.png`, `rule_lifts_<source>.png` | Slide-ready figures with Traditional Chinese labels; one lift figure per rule source (`rule_lifts_C.png`, `rule_lifts_E.png`, `rule_lifts_proposal.png`). |

Options: `--data balanced` uses `data/processed/gss_clean_balanced.csv` (output in `results/validation/balanced/`); `--rules FILE ...` checks only some files; `--no-figures` skips the PNGs; `--check-only` only checks the rule files' format and labels, computing and writing nothing (for tasks C and E before handover, so they do not see holdout results). The tests compare a fresh run with the committed results, so rerun the script and commit its output whenever rules or code change.

Task E's interaction hypotheses are checked with `python scripts/interaction_by_sex.py --split holdout`, which writes `results/interactions/holdout/` (method in [interactions.md](interactions.md)).

Scripts: `rule_tools.py` (data, split, rule parsing, rates), `decision_tree.py`, `validate_rules.py` (checks and report), `validation_figures.py`, `make_holdout_split.py`. The 1969/1974 check uses `external_validation.py` and `external_figures.py`.

## Findings so far

Task C has handed over 47 rules (`rules/C_overall.csv`), and task E 19 rules (`rules/E_by_sex.csv`) plus two interaction hypotheses (`hypotheses/E_interactions.csv`). The current run checks the project proposal's claims (`rules/proposal_hypotheses.csv`), both tasks' rules and the decision tree's leaves.

**Proposal claims**

| ID | Claim | Affair rate (lift) | Holdout lift (95% CI) | Never divorced | Weighted | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| P1 | Men (`sex=男`) | 22.5% (1.28) | 1.28 (1.20-1.37) | 1.40 | 1.27 | robust |
| P2 | Not too happy marriage | 29.9% (1.70) | 1.54 (1.14-2.02) | 2.63 | 1.82 | robust |
| P3 | Very happy marriage (protective) | 10.0% (0.57) | 0.57 (0.51-0.64) | 0.72 | 0.60 | robust |
| P4 | Has children (protective) | 17.9% (1.02) | 1.02 (0.97-1.07) | 1.04 | 1.02 | not replicated |
| P5 | Weekly religious attendance (protective) | 12.9% (0.74) | 0.72 (0.65-0.80) | 0.80 | 0.74 | robust |
| P6 | No religion | 23.5% (1.34) | 1.38 (1.24-1.54) | 1.29 | 1.33 | robust |
| P7 | Not too happy marriage + rarely attends | 35.0% (1.99) | 1.97 (1.30-2.77) | 2.91 | 2.11 | robust |

- **Men report affairs more often**: 22.5% versus 13.9% for women (weighted 20.6% versus 12.6%). The gap holds in every check but narrows over time (lift 1.34, 1.29, 1.22 across the three eras).
- **Marital happiness is the strongest of the proposal's factors.** "Not too happy" respondents report affairs at 1.5-1.8 times the overall rate, and the gap widens among the never divorced (2.6 times), so it is not a divorce artefact. Only 461 respondents (1.8%) give this answer.
- **"Having children prevents affairs" is not supported**: parents' rate equals everyone else's in every check (lift 1.02).
- **Religion goes with fewer affairs**: weekly attendance is protective and having no religion is a risk in every check, though the attendance gap shrinks over time (lift 0.67, 0.72, 0.81).
- The proposal's combination (unhappy marriage + rarely attends) roughly doubles the rate (35%) and replicates, but rests on 203 respondents (49 in the holdout); its interval is wide.
- "The longer the marriage, the more affairs" cannot be checked here: this GSS extract has no marriage-duration column. The 1969 and 1974 surveys record it; see [external_validation.md](external_validation.md).

**Task C: rules for the whole sample**

Task C mined these on the discovery split only, so the holdout is an independent test. 33 rules are measured against all respondents (17.6%) and 14 against currently married respondents (`population` `marital_now=已婚`). Method and ranking: [results/overall_patterns/report.md](../results/overall_patterns/report.md).

| Direction | Rules | Robust | Supported | Not replicated |
| --- | --- | --- | --- | --- |
| Risk | 27 | 23 | 3 | 1 |
| Protective | 20 | 13 | 7 | 0 |
| All | 47 | 36 | 10 | 1 |

- **Robust (36):** C01-C10, C12, C13, C15, C16, C18-C23, C25-C27, C29, C30, C33-C35, C38, C41-C47. Recurring conditions:
  - Unhappiness: all 8 rules with a "not too happy" marriage or life are robust, led by unhappily married men (`C01`, holdout lift 3.35) and unhappy Black men (`C02`, 2.47).
  - Low religious attendance or no religion, often together with older age.
  - Protective: very happy marriage or life, weekly attendance, and being under 30, for example very happy Catholic homemakers (`C29`, 0.09).
- **Supported (10):** C11, C14, C17, C28, C31, C32, C36, C37, C39, C40. All but `C17` are weak in the holdout, which has only 51-110 of their respondents each (`C39` is also weak among the never divorced). `C17` (60 or older, graduate degree, rarely attends) passes the holdout but goes the other way in the 1990s (lift 0.95).
- `C36` (aged 30-39, weekly attendance, spouse less educated; married) nearly vanishes in the holdout (lift 0.28 in discovery, 0.92 in the holdout), although it still counts as supported.
- **Not replicated (1):** `C24` (60 or older, college education, low income; risk), lift 1.62 in discovery and 0.88 in the holdout.
- 34 of the 47 holdout lifts are closer to 1 than the discovery lifts in task C's notes. The most extreme protective rules shrink most (`C28` 0.06 to 0.37, `C30` 0.09 to 0.34) but stay protective, so quote the holdout figures.
- 19 of the 27 risk rules require `sex=男`, and 5 of the 20 protective rules require `sex=女`. They are measured against both sexes together, so part of their lift is the sex gap itself (being a man alone has lift 1.28, P1). Measured against men only, the 19 holdout lifts fall from 1.40-3.35 to 1.09-2.63, and 17 stay at 1.2 or above (`C18` 1.09, `C26` 1.17). The 5 protective rules stay at 0.52-0.79 against women only ([results/final/c_rules_within_sex.csv](../results/final/c_rules_within_sex.csv)). Task E's rules, mined within each sex, do not have this overlap.

**Task E: rules for married men and women**

Task E mined these on the discovery split only, separately for currently married men (affair rate 16.8%) and women (9.6%), so the holdout is an independent test. Each lift is relative to the rule's own population. [rules_by_sex.md](rules_by_sex.md) explains the three kinds.

| Kind | Rules | Robust | Supported | Not replicated |
| --- | --- | --- | --- | --- |
| Strongest (`E-MS`, `E-FS`) | 8 | 4 | 3 | 1 |
| Synergy, "1+1>2" (`E-MX`, `E-FX`) | 8 | 3 | 4 | 1 |
| Sex-specific (`E-MG`, `E-FG`) | 3 | 2 | 1 | 0 |
| All | 19 | 9 | 8 | 2 |

- **Robust (9)**, holdout lift in brackets:
  - Men: not too happy marriage (`E-MS01`, 2.63); under 30 with a very happy marriage (`E-MS03`, 0.51); no religion and retired (`E-MX01`, 1.73); under 30 with no children (`E-MX03`, 0.21).
  - Women: very happy with life and keeping house (`E-FS03`, 0.19); Catholic and very happy with life (`E-FS04`, 0.32); under 30 with a college education (`E-FX04`, 0.12); rarely attends church with a low income (`E-FG01`, 1.57); 60 or older with low occupational prestige (`E-FG02`, 0.53).
- **Supported (8):** nothing fails, but the holdout interval overlaps the population's rate. These rules cover only 47-135 holdout respondents, so the holdout has little power. They include the women's unhappy-marriage rule (`E-FS01`, 1.70, interval 1.00-2.74).
- Two rules that task E highlights nearly vanish in the holdout, although they still count as supported: women working full time at 60 or older (`E-FX01`, lift 1.64 in discovery, 1.09 in the holdout) and men with a middle income and a better-educated spouse (`E-MG01`, 0.61 then 0.96; also weak in the never-divorced and weighted checks).
- **Not replicated (2):** two risk rules for women, low income with a spouse of a different religion (`E-FS02`, 1.84 in discovery, 0.83 in the holdout) and Black respondents with low occupational prestige (`E-FX02`, 1.85 then 0.87).
- 12 of the 19 holdout lifts are closer to 1 than task E's discovery lifts. That is expected after picking 19 rules from 9,716 candidates, so quote the holdout figures.
- The checks test each rule within its own sex. They do not retest the difference between men and women that defines the sex-specific kind.

**Task E: interaction hypotheses**

Rate ratio of "pretty happy" (`還算快樂`) to "very happy" (`很快樂`) marriages, under 40 versus 50 or older, in the holdout ([results/interactions/holdout/report.md](../results/interactions/holdout/report.md); method in [interactions.md](interactions.md)):

| ID | Population | Under 40 (95% CI) | 50 or older (95% CI) | Ratio of ratios (p) | Discovery | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| E-I01 | married men | 1.89 (1.21-2.94) | 1.68 (1.30-2.18) | 1.12 (0.66) | 2.60 (1.2e-07) | same direction, not significant |
| E-I02 | married women | 2.75 (1.72-4.38) | 1.19 (0.79-1.79) | 2.30 (0.008) | 1.51 (0.047) | supported |

- For married women, the gap between "pretty happy" and "very happy" marriages is larger under 40 in both splits. For married men it is about the same at both ages in the holdout, so the strong discovery pattern does not replicate.
- Task E looked at these holdout results once before the handover and did not change the hypotheses (PR #8). The test is therefore not fully blind, but the hypotheses were fixed on the discovery split.
- `had_affair` is lifetime while happiness is current, so the smaller gap at 50 or older may partly reflect affairs long ago (see [interactions.md](interactions.md)).

**Decision tree** (depth 4, at least 200 respondents per leaf; holdout ROC AUC 0.72)

- It splits first on divorce history, then on the attitude toward extramarital sex, sex, and marital happiness (importance 0.54, 0.23, 0.15, 0.06). Religion and children are not used.
- Highest-rate leaf: divorced men who do not call affairs "always wrong", 50% in discovery and 50% in holdout. Lowest: never-divorced women in very happy marriages who call affairs "always wrong", 3% in both.
- Leaf rates replicate closely in the holdout (largest gap 3.6 percentage points). Twelve of 16 leaves are robust. Three leaves (T09-T11) look protective against the overall 17.6% but are above the never-divorced average of 10%: they look safe only because they contain no divorced people.

**Multiple testing**

- After the Benjamini-Hochberg adjustment over all 73 rules, 52 have q < 0.05 in the holdout: 50 of the 51 robust rules, 2 of the 18 supported ones (`C17`, `C28`) and none of the 4 not replicated. The verdicts and the adjustment agree.
- The one robust rule above 0.05 is `E-MX01` (retired men with no religion, q = 0.057), which has only 39 holdout respondents.
- A summary of all results in Traditional Chinese, with the report figures, is in [README.md](../README.md).

## Interpreting the results

- The outcome is lifetime and self-reported. All results are associations within this survey, not causes, and not predictions about any individual.
- Divorce history and attitude toward affairs may be consequences of an affair rather than conditions before it. Report rules built on them as correlates, and prefer the never-divorced result when a rule involves them.
- `marriage_happiness` is recorded only for currently married respondents. Rules using it compare married respondents with everyone else, including divorced respondents; the never-divorced check is the fairer comparison.
- Checking many rules produces some passes by chance. The holdout protects against this only for rules mined on the discovery split. Rules mined on all rows get an optimistic holdout check. `holdout_q` adjusts the holdout tests for the number of rules checked. The much larger searches of tasks C and E used only the discovery split, so they need no further correction here.
- The 30-respondent minimum and the Wilson intervals ignore uncertainty in the comparison rate. The weighted intervals approximate the design effect with Kish's formula; strata and sampling units are not available.
- The tree is capped at depth 4 so it fits on a slide; cross-validation prefers depth 5, which gains about 0.007 AUC (see the report).
- The weight column is the GSS person post-stratification weight `WTSSPS`; recodes are documented in [GSS extraction](gss_extraction.md). The weighted results stay close to the unweighted ones.
- With `--data balanced`, the stored weights were not rescaled for the removed respondents, so the weighted check there is only indicative.
