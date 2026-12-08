# Marriage types (task E clustering)

Can married respondents be grouped into a few marriage types, and do the types differ in affair rates? Results: [results/clustering/report.md](../results/clustering/report.md).

## Data

The outcome-free feature files from [preprocessing](preprocessing.md), one survey at a time; the surveys are never combined.

| Survey | Respondents | Features (marriage only) |
| --- | --- | --- |
| Fair / Redbook 1974 (women) | 6,366 | age_group, years_married_group, children_count_group, marriage_quality, religiousness |
| AER / Psychology Today 1969 (men and women) | 601 | age_group, years_married_group, has_children, marriage_happiness, religiousness |

Education and occupation are left out so the clusters describe marriages rather than social class (`--all-features` puts them back). AER `gender` is not a feature; each cluster's gender mix is reported afterwards. `had_affair` is joined by `source_row` only after fitting.

## Method

- **K-Modes** (Huang 1998), implemented in `scripts/cluster_marriage_types.py` so no extra package is needed. Distance = number of features on which two respondents differ; a cluster centre takes the most common label of each feature. Every category is treated as a label, so no distance between, say, "25-29" and "30-34" is assumed. This suits the categorical-only features better than K-Prototypes, which needs numeric features too (see [preprocessing](preprocessing.md)).
- Each fit keeps the lowest-cost of 20 random starts; clusters are numbered by size.
- **Choosing k** (2-6): highest mean silhouette (Hamming distance) among solutions whose smallest cluster holds at least 5% of respondents.
- **Stability**: 30 bootstrap refits; each refit's centres assign the original respondents and the adjusted Rand index (ARI) compares that partition with the chosen one (1 = identical, 0 = chance).
- **Outcome comparison**: affair rate per cluster with Wilson 95% intervals, and a chi-square test of independence between cluster and `had_affair`.

## Run it

```text
python scripts/cluster_marriage_types.py
python -m pytest tests/test_task_e.py
```

Options: `--max-k`, `--n-init`, `--min-share`, `--n-boot`, `--seed`, `--all-features`, `--no-figures`. Outputs in `results/clustering/`, per survey: `*_k_selection.csv`, `*_cluster_rates.csv`, `*_cluster_profiles.csv`, `*_assignments.csv` (cluster per `source_row`), `*_clusters.png`, plus `report.md`.

## Findings

| Survey | k | Silhouette | ARI (median) | Lowest-rate type | Other types |
| --- | --- | --- | --- | --- | --- |
| Fair 1974 | 4 | 0.21 | 0.34 | 20-24, married 1-4 years, no children: 19.5% | 37.7%-38.5% |
| AER 1969 | 2 | 0.22 | 0.65 | 20-24, married 1-2 years, no children: 18.8% | 28.6% |

- **The clusters are life stages.** Both surveys split mainly by age, years married and children, not by happiness or religion.
- **Newly married couples without children report affairs least often in both surveys** (about 19%, against 38% and 29% in the other types; chi-square p = 1e-45 and 0.009). The same pattern in two independent surveys makes it more credible than either alone.
- In Fair, the three later-stage types have the same rate (about 38%), so beyond "new marriage versus established family" the types do not separate affair rates.
- AER's newlywed type is 57% women, against 50% in the other cluster.

## Limits

- **Weak structure.** Silhouettes around 0.2 mean the clusters overlap heavily; they are a convenient summary, not natural groups. Fair's four-cluster solution is unstable (median ARI 0.34); AER's two clusters are moderately stable (0.65).
- **Exposure time.** Longer marriages have had more time for an affair, so part of the newlywed difference may be time at risk rather than the type of marriage. Fair's outcome measures time in affairs, AER's the past year, which reduces but does not remove this.
- Volunteer magazine samples from 1969 and 1974; not representative, and not comparable in size (601 versus 6,366).
- Results are associations, not causes.
