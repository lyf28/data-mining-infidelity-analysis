# Candidate rules

Every `*.csv` file in this folder is checked by `python scripts/validate_rules.py` (task D). Tasks C and E hand over their rules by adding a file here, for example `C_overall.csv` or `E_by_sex.csv`; task D then runs the checks and commits the results. `proposal_hypotheses.csv` holds the claims from the project proposal.

## Format

One row per rule, saved as **CSV UTF-8** (in Excel: *Save As → CSV UTF-8*).

| Column | Required | Meaning |
| --- | --- | --- |
| `rule_id` | yes | Unique ID across all files, e.g. `C01`, `E-M03`. |
| `source` | no | Who found it (`C`, `E`, `proposal`); defaults to the file name. |
| `direction` | yes | `risk` (higher affair rate than the population) or `protective` (lower). |
| `antecedent` | yes | Conditions joined by ` & `, e.g. `marriage_happiness=不太快樂 & religiosity_3=低(幾乎不去教堂)`. |
| `population` | no | Who the rule was mined on, e.g. `sex=男` for a men-only rule. Blank means everyone. Lift is then measured against that population's own affair rate. |
| `note` | no | Free text: support, confidence or lift from your own run, mining settings. |

Example:

```csv
rule_id,source,direction,antecedent,population,note
C01,C,risk,marriage_happiness=不太快樂 & religion=無宗教,,"support and confidence from your own run"
E-M01,E,risk,attitude=有時錯|完全沒錯,sex=男,mined on men only
```

Condition rules:

- Column names and labels must match `data/raw/gss_clean_full.csv` exactly. Unknown labels stop the script with the list of valid ones.
- `|` lists alternatives within one column: `attitude=有時錯|完全沒錯`.
- `(missing)` matches blank cells: `marriage_happiness=(missing)`.
- `id`, `year`, `weight`, `had_affair` and raw `age` cannot be conditions; use `age_group` for age.

## Mine on the discovery split

The holdout check is only an independent test if the rule was found without the holdout respondents. Please mine on rows where `split == "discovery"` in `data/splits/gss_holdout_split.csv` (join on `year` and `id`):

```python
import pandas as pd

gss = pd.read_csv("data/raw/gss_clean_full.csv")
split = pd.read_csv("data/splits/gss_holdout_split.csv")
discovery = gss.merge(split, on=["year", "id"])
discovery = discovery[discovery["split"] == "discovery"]
```

The same keys work for `data/processed/gss_clean_balanced.csv`. Rules mined on all rows are still checked, but treat their holdout result as a stability check rather than an independent replication, and say so in `note`.

## Check your file before handing it over

```text
python scripts/validate_rules.py --check-only --rules rules/C_overall.csv
```

This checks the columns, directions, duplicate IDs and every label against the data, then stops: nothing is computed or written. Use it instead of a full run while you are still choosing rules, so holdout results cannot influence which rules you keep.

See [docs/rule_validation.md](../docs/rule_validation.md) for what each check means.
