# Initial literature review

## Primary reference and verification

Fair, R. C. (1978). *A Theory of Extramarital Affairs*. **Journal of Political Economy, 86**(1), 45-61. [Publisher and DOI: 10.1086/260646](https://www.journals.uchicago.edu/doi/10.1086/260646).

The [author-hosted full paper](https://fairmodel.econ.yale.edu/rayfair/pdf/1978a200.pdf) was accessible. These notes follow Sections I-III (question, data, method) and IV (results, pp. 58-60), without replicating the estimates.

Fair models time allocation among work, marriage, and an extramarital relationship, asking whether respondent characteristics support predictions about affair-related activity. Psychology Today (1969) supplies 601 respondents of both sexes; Redbook (1974) supplies 6,366 women. Samples are restricted to employed, first-married respondents with relevant responses. Voluntary magazine participation raises selection concerns.

Tobit equations accommodate the many zero outcomes. Section IV reports negative coefficients for marital happiness, age, and religiousness, and positive coefficients for marriage duration. The Psychology Today sex indicator is not significant; occupation and education findings vary across samples. These are model-dependent associations, not established causal effects. The paper calls for further evidence. [Source: Fair, Sections III-IV](https://fairmodel.econ.yale.edu/rayfair/pdf/1978a200.pdf).

## Relationship to this project

Our questions concern **associations and combinations of conditions**: which demographic, marital, religious, and family characteristics co-occur with the recorded outcome, and how combinations differ across sources or GSS years. We do not seek causal identification or individual judgments.

Future association rules can describe recurring combinations; decision trees can organize predictive splits; clustering can explore respondent profiles. These analyses are not implemented in this phase. They will need separate validation, adequate sample sizes, explicit missingness handling, and separation of exploration from evaluation.

Currently, `affairs > 0` is calculated only for validation summaries. Dichotomization discards intensity information and cannot make different source measures interchangeable. Confirm GSS target provenance and weights before interpreting it as comparable to either magazine measure. The [dataset documentation](datasets.md) records measurement differences and unresolved mappings.

The theoretical predictions provide context for future descriptive analysis, without requiring a desired result. A tree split is not evidence of causality; associations need not persist across populations and decades. This phase validates files and documents limitations rather than reproducing econometric estimates.

## Initial scope and follow-up

This is an initial review of one verified primary study, not a systematic review. AER and statsmodels dictionaries support measurement documentation; NORC codebooks support candidate GSS mappings. They are not additional substantive findings. No results from inaccessible or unreviewed papers are attributed here.

Next, reconcile exact Fair time-measure units and grouped endpoints, obtain GSS transformation provenance, and identify accessible subsequent studies with explicit outcomes, populations, and methods. A later review should record search terms, databases, selection criteria, and each study's evidence and limitations before synthesizing findings.
