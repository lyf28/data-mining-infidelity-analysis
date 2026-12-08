# Task C — Overall Infidelity Pattern Discovery

## 1. Objective

Identify interpretable risk and protective patterns associated with reported past infidelity using the GSS dataset.

## 2. Datasets

| Dataset | Discovery Samples | Baseline Affair Rate |
|---|---:|---:|
| Full | 17,652 | 17.56% |
| Balanced | 14,911 | 18.32% |

The Full dataset serves as the primary discovery dataset, while the gender-balanced dataset is used for sensitivity analysis. Holdout samples are reserved for Task D.

## 3. Mining Algorithms

- Apriori
- FP-Growth
- Subgroup Discovery with Beam Search and WRAcc

Apriori and FP-Growth produced identical frequent itemsets and evaluation metrics. Subgroup Discovery prioritized patterns with substantial coverage and outcome-rate differences.

## 4. Experimental Settings

| Parameter | Value |
|---|---:|
| Minimum sample count | 100 |
| Minimum rule length | 2 |
| Maximum rule length | 6 |
| Minimum risk lift | 1.5 |
| Maximum protective lift | 0.7 |
| FDR threshold | 0.05 |
| Minimum improvement | 0.02 |
| Beam width | 500 |
| Subgroup results per direction | 200 |

## 5. Mining Results

| Dataset | Algorithm | Patterns | Mining Time (s) |
|---|---|---:|---:|
| Full | Apriori | 136,167 | 29.41 |
| Full | FP-Growth | 136,167 | 7.13 |
| Full | Subgroup Discovery | 400 | 78.99 |
| Balanced | Apriori | 110,923 | 12.56 |
| Balanced | FP-Growth | 110,923 | 5.41 |
| Balanced | Subgroup Discovery | 400 | 66.64 |

Mining times are single-run measurements. Subgroup Discovery uses a different search objective and result limit.

## 6. Rule Selection Pipeline

1. Frequent itemset mining
2. Lift-based filtering
3. Two-sided Fisher's exact test
4. Benjamini–Hochberg FDR correction
5. Redundant rule pruning
6. Cross-dataset stability comparison
7. Ambiguous condition filtering
8. Multi-criterion pattern ranking
9. Population review

Benjamini–Yekutieli correction was additionally calculated as a conservative sensitivity analysis.

## 7. Selection Results

| Stage | Remaining Patterns |
|---|---:|
| Frequent itemsets (Full) | 136,167 |
| Lift filtering | 57,993 |
| FDR filtering | 44,376 |
| Redundancy pruning | 1,431 |
| Cross-dataset stability | 867 |
| Ambiguity filtering | 733 |
| Final shortlist | 57 |
| Population review | 47 |

## 8. Final Deliverables

The final rule file is located at `rules/C_overall.csv`.

| Population | Risk | Protective | Total |
|---|---:|---:|---:|
| Overall | 26 | 7 | 33 |
| Married | 1 | 13 | 14 |
| Total | 27 | 20 | 47 |

All 47 rules passed the rule-format validation.

## 9. Reproduction

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Execute the following scripts in order from the repository root:

```bash
python scripts/overall_pattern_tools.py
python scripts/mine_apriori.py --dataset both
python scripts/mine_fp_growth.py --dataset both
python scripts/compare_mining_results.py
python scripts/mine_subgroups.py --dataset both
python scripts/statistical_filter.py
python scripts/prune_redundant_patterns.py
python scripts/compare_datasets.py
python scripts/rank_final_patterns.py
python scripts/inspect_marriage_features.py
python scripts/review_rule_population.py
python scripts/export_c_rules.py
python scripts/visualize_patterns.py
```

Validate the exported rule format:

```bash
python scripts/validate_rules.py --check-only --rules rules/C_overall.csv
```

## 10. Visualization

Figures are generated under `results/overall_patterns/figures/`.

- Mining time comparison
- Rule selection pipeline
- Pattern length distribution
- Cross-dataset pattern overlap
- Top risk patterns
- Top protective patterns

## 11. Limitations

- The findings represent associations rather than causal relationships.
- The outcome measures reported past infidelity, not future infidelity probability.
- Full and Balanced datasets share observations and do not constitute independent validation.
- Marriage-related rules require population-specific evaluation.
- Statistical analysis is unweighted and exploratory.
- Population-specific statistical significance requires further validation.
- Independent holdout validation is reserved for Task D.