# Multivariable models (final summary)

Currently married GSS respondents (`marital_now=已婚`) who answered every background condition and divorce history: 14,109 respondents, affair rate 13.0% (9,890 discovery, 4,219 holdout). Unweighted. Method: `scripts/model_comparison.py`.

## 1. Adjusted odds ratios

Logistic regression of `had_affair` on all background conditions at once, on every respondent above (McFadden pseudo R² 0.054). Crude = that condition alone on the same respondents. Divorce history and attitude are left out because they may follow an affair. 95% Wald intervals.

| Condition | Level (reference) | n | Affair rate | Crude OR (95% CI) | Adjusted OR (95% CI) | p |
| --- | --- | --- | --- | --- | --- | --- |
| `sex` | 男 (女) | 6,818 | 16.6% | 1.87 (1.69-2.07) | 1.73 (1.54-1.94) | 5.9e-21 |
| `age_group` | 30-39歲 (29歲以下) | 3,399 | 10.1% | 1.27 (1.01-1.59) | 1.17 (0.92-1.47) | 0.2 |
| `age_group` | 40-49歲 (29歲以下) | 3,230 | 13.7% | 1.79 (1.44-2.23) | 1.54 (1.22-1.94) | 0.00027 |
| `age_group` | 50-59歲 (29歲以下) | 2,633 | 15.2% | 2.02 (1.62-2.53) | 1.81 (1.43-2.30) | 1e-06 |
| `age_group` | 60歲以上 (29歲以下) | 3,506 | 15.3% | 2.04 (1.64-2.53) | 2.05 (1.59-2.64) | 2.6e-08 |
| `marriage_happiness` | 還算快樂 (很快樂) | 4,864 | 16.7% | 1.79 (1.61-1.98) | 1.60 (1.42-1.80) | 3.8e-15 |
| `marriage_happiness` | 不太快樂 (很快樂) | 424 | 30.4% | 3.90 (3.14-4.85) | 3.35 (2.62-4.26) | 1.8e-22 |
| `life_happiness` | 還算快樂 (很快樂) | 7,510 | 14.4% | 1.57 (1.41-1.75) | 1.20 (1.06-1.36) | 0.0036 |
| `life_happiness` | 不太快樂 (很快樂) | 1,019 | 20.3% | 2.37 (1.99-2.83) | 1.45 (1.19-1.78) | 0.00029 |
| `religiosity_3` | 中(偶爾去) (高(幾乎每週去)) | 3,695 | 12.9% | 1.29 (1.13-1.47) | 1.27 (1.11-1.46) | 0.00068 |
| `religiosity_3` | 低(幾乎不去教堂) (高(幾乎每週去)) | 5,422 | 15.5% | 1.60 (1.43-1.80) | 1.50 (1.32-1.72) | 1.4e-09 |
| `religion` | 天主教 (基督新教) | 3,395 | 11.3% | 0.86 (0.76-0.97) | 0.88 (0.77-1.00) | 0.046 |
| `religion` | 其他宗教 (基督新教) | 1,089 | 13.7% | 1.06 (0.88-1.28) | 1.05 (0.86-1.27) | 0.66 |
| `religion` | 無宗教 (基督新教) | 1,878 | 15.4% | 1.22 (1.06-1.40) | 1.05 (0.89-1.23) | 0.59 |
| `children_3` | 1到2個 (沒有) | 7,285 | 12.9% | 1.43 (1.21-1.68) | 1.33 (1.13-1.58) | 0.00085 |
| `children_3` | 3個以上 (沒有) | 4,751 | 14.7% | 1.67 (1.41-1.98) | 1.48 (1.23-1.77) | 2.3e-05 |
| `education_3` | 大學 (高中以下) | 4,105 | 11.6% | 0.84 (0.75-0.94) | 0.94 (0.83-1.07) | 0.37 |
| `education_3` | 研究所 (高中以下) | 1,846 | 13.4% | 0.99 (0.86-1.15) | 1.00 (0.84-1.20) | 0.96 |
| `income_3` | 中 (低) | 3,128 | 12.7% | 0.94 (0.81-1.10) | 0.83 (0.71-0.98) | 0.029 |
| `income_3` | 高 (低) | 3,443 | 15.0% | 1.15 (1.00-1.32) | 0.91 (0.77-1.08) | 0.28 |
| `income_3` | 無收入或未回答 (低) | 4,539 | 11.3% | 0.83 (0.72-0.95) | 0.68 (0.57-0.81) | 1.2e-05 |
| `prestige_3` | 中 (低) | 4,295 | 12.9% | 0.98 (0.87-1.11) | 1.01 (0.89-1.15) | 0.86 |
| `prestige_3` | 高 (低) | 4,992 | 12.8% | 0.97 (0.87-1.10) | 1.05 (0.91-1.22) | 0.47 |
| `work_status` | 兼職 (全職) | 1,515 | 11.7% | 0.85 (0.71-1.00) | 0.91 (0.76-1.10) | 0.35 |
| `work_status` | 持家 (全職) | 1,667 | 8.0% | 0.56 (0.46-0.67) | 0.86 (0.69-1.09) | 0.21 |
| `work_status` | 退休 (全職) | 2,135 | 14.8% | 1.11 (0.97-1.27) | 1.01 (0.82-1.26) | 0.91 |
| `work_status` | 失業 (全職) | 312 | 17.3% | 1.33 (0.99-1.80) | 1.14 (0.83-1.57) | 0.41 |
| `work_status` | 其他 (全職) | 375 | 12.0% | 0.87 (0.63-1.19) | 0.99 (0.70-1.39) | 0.95 |
| `race` | 黑人 (白人) | 1,083 | 17.0% | 1.40 (1.19-1.66) | 1.31 (1.10-1.57) | 0.003 |
| `race` | 其他 (白人) | 955 | 11.4% | 0.88 (0.72-1.09) | 0.91 (0.73-1.13) | 0.39 |
| `era` | 2000年代 (1990年代) | 3,803 | 13.5% | 1.02 (0.90-1.16) | 0.98 (0.86-1.12) | 0.78 |
| `era` | 2010年後 (1990年代) | 5,381 | 12.3% | 0.92 (0.82-1.03) | 0.80 (0.71-0.91) | 0.00051 |

## 2. Prediction on the holdout

Fitted on the discovery split, scored on the holdout split. ROC AUC 0.5 is guessing, 1 is perfect; intervals are 2.5th-97.5th percentiles of 1000 paired bootstrap resamples of the holdout. Settings: logistic regression (L2, C = 1), decision tree (depth 4, at least 200 per leaf, as in the validation), random forest (300 trees, at least 20 per leaf), histogram gradient boosting (scikit-learn defaults).

| Conditions | Model | Holdout AUC (95% CI) |
| --- | --- | --- |
| background | logistic | 0.657 (0.633-0.682) |
| background | tree | 0.636 (0.610-0.661) |
| background | forest | 0.660 (0.636-0.685) |
| background | boosting | 0.635 (0.610-0.659) |
| with_divorce_attitude | logistic | 0.721 (0.699-0.744) |
| with_divorce_attitude | tree | 0.687 (0.662-0.711) |
| with_divorce_attitude | forest | 0.723 (0.701-0.745) |
| with_divorce_attitude | boosting | 0.702 (0.679-0.726) |
| marriage_only | logistic | 0.576 (0.553-0.599) |

Permutation importance: drop in holdout AUC when one condition is shuffled (20 shuffles), largest first.

| Conditions | Model | Condition | AUC drop (SD) |
| --- | --- | --- | --- |
| background | boosting | `sex` | 0.0353 (0.0052) |
| background | boosting | `marriage_happiness` | 0.0307 (0.0078) |
| background | boosting | `age_group` | 0.0259 (0.0057) |
| background | boosting | `religiosity_3` | 0.0118 (0.0042) |
| background | boosting | `life_happiness` | 0.0055 (0.0043) |
| background | boosting | `work_status` | 0.0052 (0.0034) |
| background | boosting | `income_3` | 0.0040 (0.0041) |
| background | boosting | `children_3` | 0.0033 (0.0038) |
| background | boosting | `era` | 0.0027 (0.0045) |
| background | boosting | `race` | 0.0014 (0.0018) |
| background | boosting | `education_3` | 0.0013 (0.0026) |
| background | boosting | `prestige_3` | -0.0032 (0.0030) |
| background | boosting | `religion` | -0.0063 (0.0044) |
| background | logistic | `sex` | 0.0322 (0.0058) |
| background | logistic | `marriage_happiness` | 0.0307 (0.0060) |
| background | logistic | `age_group` | 0.0190 (0.0056) |
| background | logistic | `religiosity_3` | 0.0143 (0.0036) |
| background | logistic | `income_3` | 0.0109 (0.0025) |
| background | logistic | `children_3` | 0.0061 (0.0030) |
| background | logistic | `era` | 0.0051 (0.0022) |
| background | logistic | `life_happiness` | 0.0039 (0.0036) |
| background | logistic | `race` | 0.0031 (0.0013) |
| background | logistic | `religion` | 0.0016 (0.0008) |
| background | logistic | `work_status` | 0.0005 (0.0008) |
| background | logistic | `education_3` | 0.0002 (0.0004) |
| background | logistic | `prestige_3` | -0.0004 (0.0004) |
| with_divorce_attitude | boosting | `ever_divorced` | 0.0467 (0.0059) |
| with_divorce_attitude | boosting | `attitude` | 0.0356 (0.0066) |
| with_divorce_attitude | boosting | `sex` | 0.0287 (0.0044) |
| with_divorce_attitude | boosting | `marriage_happiness` | 0.0245 (0.0056) |
| with_divorce_attitude | boosting | `age_group` | 0.0143 (0.0040) |
| with_divorce_attitude | boosting | `work_status` | 0.0094 (0.0030) |
| with_divorce_attitude | boosting | `children_3` | 0.0048 (0.0038) |
| with_divorce_attitude | boosting | `race` | 0.0045 (0.0021) |
| with_divorce_attitude | boosting | `religiosity_3` | 0.0034 (0.0035) |
| with_divorce_attitude | boosting | `life_happiness` | 0.0016 (0.0022) |
| with_divorce_attitude | boosting | `prestige_3` | 0.0015 (0.0021) |
| with_divorce_attitude | boosting | `income_3` | 0.0012 (0.0035) |
| with_divorce_attitude | boosting | `education_3` | 0.0009 (0.0020) |
| with_divorce_attitude | boosting | `religion` | -0.0003 (0.0030) |
| with_divorce_attitude | boosting | `era` | -0.0019 (0.0038) |
| with_divorce_attitude | logistic | `ever_divorced` | 0.0541 (0.0048) |
| with_divorce_attitude | logistic | `attitude` | 0.0475 (0.0062) |
| with_divorce_attitude | logistic | `sex` | 0.0249 (0.0046) |
| with_divorce_attitude | logistic | `marriage_happiness` | 0.0221 (0.0042) |
| with_divorce_attitude | logistic | `income_3` | 0.0056 (0.0016) |
| with_divorce_attitude | logistic | `children_3` | 0.0056 (0.0022) |
| with_divorce_attitude | logistic | `age_group` | 0.0049 (0.0028) |
| with_divorce_attitude | logistic | `era` | 0.0040 (0.0017) |
| with_divorce_attitude | logistic | `life_happiness` | 0.0032 (0.0020) |
| with_divorce_attitude | logistic | `race` | 0.0025 (0.0011) |
| with_divorce_attitude | logistic | `religiosity_3` | 0.0023 (0.0012) |
| with_divorce_attitude | logistic | `work_status` | 0.0017 (0.0007) |
| with_divorce_attitude | logistic | `education_3` | 0.0002 (0.0002) |
| with_divorce_attitude | logistic | `religion` | -0.0000 (0.0002) |
| with_divorce_attitude | logistic | `prestige_3` | -0.0001 (0.0002) |

## Reading the results

- Odds ratios are not risk ratios: with an affair rate near 13% they overstate the ratio of rates somewhat.
- `had_affair` is lifetime while the conditions describe the present, so adjusted odds ratios are still associations, not effects.
- An AUC around 0.7 means the conditions rank a random respondent with an affair above one without about 70% of the time; they cannot identify individuals.
