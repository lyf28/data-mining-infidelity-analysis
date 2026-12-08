# Robustness of the task E rules

Would the 19 hand-over rules in [rules/E_by_sex.csv](../rules/E_by_sex.csv) survive a different sample, different settings, the survey weights, or a different decade? All checks use the GSS **discovery split** of currently married respondents only, so task D's holdout check stays independent. Results: [results/robustness/report.md](../results/robustness/report.md).

## Checks

| Check | What it does | Reported as |
| --- | --- | --- |
| Bootstrap | Resample men and women separately with replacement (100 times), rerun the full mining and selection of [rules by sex](rules_by_sex.md). | `boot_pass`: share of resamples in which the rule meets every per-rule criterion (FDR q < 0.05, lift, productive, readable, at most two conditions). `boot_selected`: share in which it is also picked for the hand-over list, which is stricter because rules compete for two slots per kind. |
| Settings grid | Rerun on the original data with at least 50, 100 or 150 respondents per rule and lift thresholds 1.15, 1.2 or 1.3 (9 settings). | `grid_pass`: settings under which the rule meets the criteria. A rule on fewer than 150 respondents necessarily fails the three settings with 150. |
| Survey weights | GSS `weight`-weighted affair rate of the rule / weighted rate of its population. | `weighted_lift` |
| Era | Lift within the 1990s, 2000s and 2010s+ separately, each against that era's own rate. | `era1_lift` ... `era3_lift` with their n |

**Grade.** A: passes in at least 70% of resamples, weighted lift on the claimed side of 1, same direction in all three eras. B: at least 40% and weighted lift on the claimed side. C: otherwise.

## Results

12 of 19 rules are grade A, 7 grade B, none grade C.

- **Survey weights change nothing that matters.** Every weighted lift stays on the claimed side, and close to the unweighted one (largest change: `E-FS02`, 1.84 → 1.59).
- **The strongest single conditions are rock-solid.** "Not too happy" marriages pass in 100% of resamples for both sexes, as do young men in very happy marriages.
- **Grade B rules** (men: life unhappy with 3+ children, young with high prestige, retired with no religion, retired with a spouse of another religion, young and very happy in life; women: 60+ and full-time, 60+ with low prestige) pass in 45%-69% of resamples. Most rest on 100-150 respondents. Treat them as weaker until task D's holdout check.
- **Era:** 18 of 19 keep their direction in all three decades. The exception is `E-MX02` (retired men with a spouse of another religion), whose 2000s lift is 0.75, on only 22 respondents.
- The sex-specific rule `E-MG01` (middle income, better-educated wife: lower rate for men) is grade A (87%), although its contrast with women was only exploratory.

## Run it

```text
python scripts/rule_robustness.py            # about 5 minutes (100 resamples)
python scripts/rule_robustness.py --n-boot 20 --no-figures   # quick look
```

Outputs: `results/robustness/rule_robustness.csv`, `report.md`, `rule_robustness.png`.

## What this does not show

These checks reuse the discovery respondents, so they measure how stable a rule is within that sample, not whether it replicates in new people. That is task D's holdout check. A rule can be grade A here and still fail the holdout.
