# Multivariable models

The rules and the decision tree look at one condition or one combination at a time. `scripts/model_comparison.py` asks two further questions of the GSS extract:

1. Does a condition still go with affairs once the other conditions are held fixed?
2. How well do the conditions predict an individual respondent's answer?

Results: [results/models/report.md](../results/models/report.md). Figures: `reports/figures/final/07_adjusted_odds_ratios.png` and `08_model_comparison.png` (drawn by `scripts/final_report.py`).

## Sample

Currently married respondents (`marital_now=已婚`) who answered every background condition and divorce history:
- 14,109 respondents, affair rate 13.0%.
- Split: 9,890 discovery and 4,219 holdout respondents (the project's split).
- `attitude` was asked of only part of the sample. Its blanks are a level of their own and are used only in the prediction models.

Unweighted, like the rule mining.

## Methods

**Adjusted odds ratios.** A logistic regression of `had_affair` (statsmodels `Logit`) uses all respondents above and 13 background conditions at once: `sex`, `age_group`, `marriage_happiness`, `life_happiness`, `religiosity_3`, `religion`, `children_3`, `education_3`, `income_3`, `prestige_3`, `work_status`, `race` and `era`.
- Each condition's first label in `final_report.FACTORS` is its reference level (women for `sex`).
- The crude odds ratio fits one condition alone on the same respondents.
- Intervals are 95% Wald intervals.
- Divorce history and attitude are left out because they may follow an affair ([rule_validation.md](rule_validation.md)).

**Prediction.** Four classifiers with settings fixed in advance:
- Logistic regression (L2, C = 1).
- A decision tree with the validation tree's settings (depth 4, at least 200 per leaf).
- A random forest (300 trees, at least 20 per leaf).
- Histogram gradient boosting (scikit-learn defaults).

They are fitted on the discovery split and scored on the holdout split by ROC AUC. The 95% intervals come from 1,000 paired bootstrap resamples of the holdout. Each model is fitted twice: on the background conditions only, and with `ever_divorced` and `attitude` added. Logistic regression on `marriage_happiness` alone is the reference point.

**Permutation importance.** For logistic regression and gradient boosting, the drop in holdout AUC when one condition is shuffled (20 shuffles).

## Findings

| Condition (reference) | Crude OR | Adjusted OR (95% CI) |
| --- | --- | --- |
| Marriage not too happy (very happy) | 3.90 | 3.35 (2.63-4.26) |
| 60 or older (29 or younger) | 2.04 | 2.05 (1.59-2.64) |
| Men (women) | 1.87 | 1.73 (1.54-1.94) |
| Rarely attends (weekly) | 1.60 | 1.50 (1.32-1.72) |
| 3 or more children (none) | 1.67 | 1.48 (1.23-1.77) |
| Black (white) | 1.40 | 1.31 (1.10-1.57) |
| No religion (Protestant) | 1.22 | 1.05 (0.89-1.23) |
| Keeping house (full time) | 0.56 | 0.86 (0.69-1.09) |

- **Most associations survive adjustment.** Marital unhappiness, sex, low attendance and age remain clearly associated.
- **Two differences disappear.** Having no religion adds nothing once attendance is held fixed. Homemakers (mostly women) no longer differ once sex and the other conditions are held fixed.
- **Children do not protect.** Respondents with children have higher odds even with age held fixed, possibly because they have been married longer (the extract has no marriage duration).

**Prediction:**
- The four models reach a holdout AUC of 0.63-0.66 on background conditions and 0.69-0.72 with divorce history and attitude. Marital happiness alone gives 0.58.
- Logistic regression and the random forest do best. More flexible models do not help.
- Divorce history and attitude carry most of the prediction (AUC drops 0.054 and 0.048), followed by sex and marital happiness (0.025 and 0.022).

## Run it

```text
python scripts/model_comparison.py
python scripts/final_report.py
python -m pytest tests/test_models.py
```

The test reruns the models and compares them with the committed tables (tolerance 0.002, because forests and boosting can differ in the last digits across platforms).

## Limits

- **Effects are associations.** `had_affair` is lifetime while the conditions describe the present.
- **The model is simple.** It is additive on the log-odds scale, with no interactions and no weights.
- **Odds ratios overstate rate ratios.** At a 13% affair rate they are somewhat larger than the corresponding ratio of rates.
