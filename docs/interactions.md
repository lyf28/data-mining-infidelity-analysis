# Interaction hypotheses (task E, for task D to check)

Does the effect of one condition depend on another? While comparing men and women (see [rules by sex](rules_by_sex.md)), task E saw on the **discovery split** that the gap between "very happy" and "pretty happy" marriages looks much larger for younger respondents. These are stated as hypotheses in [hypotheses/E_interactions.csv](../hypotheses/E_interactions.csv) for task D to test on the holdout, the same division of work as for rules.

## Hypotheses

| ID | Population | Comparison | Groups | Claim |
| --- | --- | --- | --- | --- |
| E-I01 | married men | `marriage_happiness=還算快樂` vs `=很快樂` | under 40 (`29歲以下`, `30-39歲`) vs 50+ (`50-59歲`, `60歲以上`) | the rate ratio is larger under 40 |
| E-I02 | married women | same | same | same |

Discovery results ([results/interactions/discovery/report.md](../results/interactions/discovery/report.md)):

| ID | Under 40: rate ratio | 50+: rate ratio | Ratio of ratios | p |
| --- | --- | --- | --- | --- |
| E-I01 men | 3.17 (6.0% → 19.1%) | 1.22 (18.3% → 22.3%) | 2.60 | 1.2e-07 |
| E-I02 women | 2.22 (5.4% → 11.9%) | 1.47 (7.9% → 11.6%) | 1.51 | 0.047 |

The 40-49 group is left out so the two groups are clearly apart.

## Method

Within each group, the rate ratio is the affair rate of `exposure` respondents divided by that of `reference` respondents. Its log has standard error sqrt(1/a1 - 1/n1 + 1/a0 - 1/n0). The two groups are compared with a z-test on the difference of log ratios (two-sided). Verdicts: `supported` (claimed direction, p < 0.05), `same direction, not significant`, `not supported` (other direction). Unweighted, like the rule mining.

## Run it

```text
python scripts/interaction_by_sex.py                  # task E: discovery split (default)
python scripts/interaction_by_sex.py --split holdout  # task D: holdout split
python -m pytest tests/test_task_e.py
```

Outputs: `results/interactions/<split>/report.md`, `interactions.csv`, `interaction.png`. Task E commits only `discovery/`.

## How to read the result

- Two hypotheses tested on the holdout: a single p < 0.05 is enough, no further adjustment needed.
- The hypotheses were chosen after looking at many cuts of the discovery data, so the discovery p-values are optimistic; the holdout result is the one that counts.
- `had_affair` is lifetime while happiness is current. For older respondents an affair may lie decades back, which alone could shrink the gap at 50+. A replicated interaction therefore says the current-happiness gap is larger for younger people, not that happiness matters more for them.
