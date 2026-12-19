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
- **The newlywed type reports the fewest affairs in both surveys** (about 19%, against 38% and 29%; chi-square p = 1e-45 and 0.009), **but that is years married, not the type of marriage.** Within the same years-married group, the newlywed cluster's odds of an affair are almost the same as everyone else's (Mantel-Haenszel odds ratio 0.94 in Fair and 0.95 in AER, against crude 0.40 and 0.57). In AER, cluster membership adds nothing once years married is known (likelihood-ratio p = 0.86). See [checks](#checks).
- In Fair, the clusters do add something beyond years married (likelihood-ratio p = 7e-11), but through differences among the established-family clusters, not through the newlywed one.
- AER's newlywed type is 57% women, against 50% in the other cluster.

## Checks

`python scripts/cluster_checks.py` writes [results/clustering_checks/report.md](../results/clustering_checks/report.md).

1. **Years married.** Likelihood-ratio test of a logistic model of `had_affair` on `years_married_group` with and without the cluster dummies, and a Mantel-Haenszel odds ratio of the lowest-rate cluster against the rest within years-married groups. Result above: the headline difference is time married.
2. **Latent class analysis (LCA).** A model-based alternative for categorical items: each class has its own probability for every label of every feature, fitted by EM (20 random starts, small smoothing so no probability is exactly 0), number of classes by BIC (1-6).

   | Survey | Classes by BIC | Entropy | Agreement with K-Modes (ARI) |
   | --- | --- | --- | --- |
   | Fair 1974 | 6 (BIC still falling slowly) | 0.88 | 0.42 |
   | AER 1969 | 3 | 0.89 | 0.31 |

   The two methods agree only moderately. Both separate respondents married under a year (LCA class with 4.2% in Fair), but the remaining groups differ. So the "marriage types" are a description that depends on the method; the robust pattern underneath is years married.

## Follow-up with the GSS

To see whether the weak structure comes from the small magazine samples, the same K-Modes was run on 8,997 currently married GSS respondents with nine richer features (attitude, work, income, prestige and more): [clustering_gss](clustering_gss.md). It also finds only two overlapping groups (silhouette 0.16, or 0.38 with the four happiness and values items), split by marital happiness and church attendance rather than life stage, and predicts no better than marital happiness alone (holdout AUC about 0.58). So the weak structure is a property of the data.

## Limits

- **Weak structure.** Silhouettes around 0.2 mean the clusters overlap heavily; they are a convenient summary, not natural groups. Fair's four-cluster solution is unstable (median ARI 0.34); AER's two clusters are moderately stable (0.65); LCA and K-Modes agree only moderately (ARI 0.42 and 0.31).
- **Exposure time.** Longer marriages have had more time for an affair; the checks show this explains the newlywed difference. Fair's outcome measures time in affairs, AER's the past year.
- Volunteer magazine samples from 1969 and 1974; not representative, and not comparable in size (601 versus 6,366).
- Results are associations, not causes.
