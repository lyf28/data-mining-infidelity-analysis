"""Numbers behind the slide deck in presentation/, taken from the committed results.

The tables, charts and numbers in the slide text are read from the files this script writes; only
a few counts in titles (such as 73 rules or the 601 respondents of 1969) and the speaker notes are
typed by hand:

- presentation/slides/dm-final-findings/assets/data.json: all tables and charts;
- presentation/slides/dm-final-findings/assets/e_candidates.json: task E's 9,716 candidate rules
  (one row per rule, for the volcano plot).

It reads results/ and the survey files only. Rerun it after the analyses change:

    python scripts/final_report.py
    python scripts/presentation_data.py
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mine_rules_by_sex as erules  # noqa: E402
import rule_tools as rt  # noqa: E402

RESULTS = rt.ROOT / "results"
OUT_DIR = rt.ROOT / "presentation" / "slides" / "dm-final-findings" / "assets"
FACTOR_COLUMNS = ["marriage_happiness", "religiosity_3", "children_3", "age_group", "life_happiness",
                  "ever_divorced", "attitude", "religion"]
MISSING_COLUMNS = ["same_religion", "attitude", "marriage_happiness", "spouse_edu_gap"]
NO_ANSWER = ("income_3", "無收入或未回答")
SURVEYS = {"fair_1974": "affairs_women_1974.csv", "aer_1969": "affairs_both_1969.csv"}
YEARS_AND_AGE = {"fair_1974": ("yrs_married", "age"), "aer_1969": ("yearsmarried", "age")}


# ------------------------------------------------------------------ helpers

def _value(x, digits: int = 4):
    """JSON-safe scalar: floats rounded, NaN as null, numpy types as Python types.

    Floats keep `digits` decimals; smaller ones (p-values, say) keep 3 significant digits instead.
    """
    if x is None or x is pd.NA:
        return None
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        if math.isnan(x):
            return None
        if x != 0 and abs(x) < 10.0 ** (1 - digits):
            return float(f"{x:.3g}")
        return round(float(x), digits)
    return x


def _records(frame: pd.DataFrame, digits: int = 4) -> list[dict]:
    return [{k: _value(v, digits) for k, v in row.items()} for row in frame.to_dict("records")]


def _number(text: str):
    text = text.strip().replace(",", "").replace("**", "")
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def md_table(text: str, header: str) -> list[dict]:
    """Rows of the markdown table whose header row starts with `header` (cells as numbers)."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(header))
    columns = [c.strip() for c in lines[start].strip("|").split("|")]
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append({col: _number(cell) for col, cell in zip(columns, cells)})
    return rows


def _search(pattern: str, text: str) -> list[float]:
    return [float(v) for v in re.search(pattern, text).groups()]


# ------------------------------------------------------------------ sections

def gss_overview(gss: pd.DataFrame) -> dict:
    def rate(part: pd.DataFrame) -> dict:
        return {"n": len(part), "affairs": int(part[rt.TARGET].sum()), "rate": _value(part[rt.TARGET].mean())}

    conditions = [c for c in gss.columns if c not in rt.NOT_CONDITIONS and c != "split"]
    never = gss[gss["ever_divorced"] == "否"]
    married = gss[gss["marital_now"] == "已婚"]
    return {
        "all": rate(gss), "men": rate(gss[gss["sex"] == "男"]), "women": rate(gss[gss["sex"] == "女"]),
        "discovery": rate(gss[gss["split"] == "discovery"]), "holdout": rate(gss[gss["split"] == "holdout"]),
        "never_divorced": rate(never), "married": rate(married),
        "years": int(gss["year"].nunique()), "strata": int(gss.groupby(["year", "sex", rt.TARGET]).ngroups),
        "condition_columns": len(conditions),
        "items": int(sum(gss[c].dropna().nunique() for c in conditions)),
        "missing": [{"column": c, "missing": int(gss[c].isna().sum()), "share": _value(gss[c].isna().mean()),
                     "rate_missing": _value(gss.loc[gss[c].isna(), rt.TARGET].mean()),
                     "rate_present": _value(gss.loc[gss[c].notna(), rt.TARGET].mean())}
                    for c in MISSING_COLUMNS],
        "no_answer_income": int((gss[NO_ANSWER[0]] == NO_ANSWER[1]).sum()),
        "split_by_year": [{"year": int(year), **{f"{split}_{k}": v for split in ("discovery", "holdout")
                                                 for k, v in rate(part[part["split"] == split]).items()}}
                          for year, part in gss.groupby("year")],
    }


def factors() -> list[dict]:
    table = pd.read_csv(RESULTS / "final" / "factors_by_sex.csv")
    return _records(table[table["column"].isin(FACTOR_COLUMNS)])


def c_mining() -> dict:
    text = (RESULTS / "overall_patterns" / "report.md").read_text(encoding="utf-8")
    notes = pd.read_csv(rt.ROOT / "rules" / "C_overall.csv")
    selection = notes["note"].str.extract(r"selection=([^;]+)")[0].str.strip()
    return {
        "datasets": md_table(text, "| Dataset | Discovery Samples"),
        "settings": md_table(text, "| Parameter | Value"),
        "mining": md_table(text, "| Dataset | Algorithm"),
        "funnel": md_table(text, "| Stage | Remaining Patterns"),
        "selection": {rid: sel for rid, sel in zip(notes["rule_id"], selection)},
    }


def rules() -> list[dict]:
    metrics = pd.read_csv(RESULTS / "final" / "rule_metrics.csv")
    checks = pd.read_csv(RESULTS / "validation" / "full" / "rule_checks.csv")
    keep = ["rule_id", "holdout_status", "era_1990s_lift", "era_2000s_lift", "era_2010s_lift", "eras_status",
            "never_divorced_n", "never_divorced_lift", "never_divorced_status", "weighted_lift",
            "weighted_status", "holdout_rate_low", "holdout_rate_high", "holdout_p"]
    table = metrics.merge(checks[keep], on="rule_id", how="left").fillna({"population": ""})
    table["wracc"] = table["discovery_coverage"] * (table["discovery_confidence"] - table["discovery_base_rate"])
    return _records(table, digits=5)


def rules_by_sex(gss: pd.DataFrame) -> dict:
    folder = RESULTS / "rules_by_sex"
    candidates = pd.read_csv(folder / "candidate_rules.csv")
    selected = pd.read_csv(folder / "selected_rules.csv")
    contrast = pd.read_csv(folder / "sex_contrast.csv")
    handover = pd.read_csv(rt.ROOT / "rules" / "E_by_sex.csv")
    handover["sex"] = np.where(handover["population"].str.contains("sex=男"), "男", "女")
    selected = selected.merge(handover[["rule_id", "sex", "antecedent"]], on=["sex", "antecedent"])
    settings = erules.DEFAULTS
    significant = candidates["q_value"] < settings["alpha"]
    strong = (((candidates["direction"] == "risk") & (candidates["lift"] >= settings["min_lift"]))
              | ((candidates["direction"] == "protective") & (candidates["lift"] <= 1 / settings["min_lift"])))
    productive = significant & strong & candidates["productive"]
    disc = gss[(gss["split"] == "discovery") & (gss["marital_now"] == "已婚")]
    singles = contrast[contrast["length"] == 1]
    robustness = pd.read_csv(RESULTS / "robustness" / "rule_robustness.csv")
    return {
        "settings": {k: _value(v) for k, v in settings.items()},
        "populations": {sex: {"n": int((disc["sex"] == sex).sum()),
                              "rate": _value(disc.loc[disc["sex"] == sex, rt.TARGET].mean())}
                        for sex in ("男", "女")},
        "funnel": {
            "candidates": len(candidates), "men": int((candidates["sex"] == "男").sum()),
            "women": int((candidates["sex"] == "女").sum()),
            "by_length": {int(k): int(v) for k, v in candidates.groupby("length").size().items()},
            "significant": int(significant.sum()), "strong": int((significant & strong).sum()),
            "productive": int(productive.sum()),
            "readable": int((productive & (candidates["length"] <= settings["handover_max_len"])).sum()),
            "handover": len(handover),
        },
        "selected": _records(selected, digits=5),
        "contrast": {
            "singles": _records(singles[["antecedent", "n_men", "n_women", "rate_ratio_men", "rate_ratio_women",
                                         "ratio_of_ratios", "p_value", "q_single"]], digits=5),
            "shared_itemsets": len(contrast),
            "singles_significant": int((singles["q_single"] < 0.05).sum()),
            "itemsets_significant": int((contrast["q_value"] < 0.05).sum()),
            "itemsets_min_q": _value(contrast["q_value"].min()),
        },
        "interactions": {split: _records(pd.read_csv(RESULTS / "interactions" / split / "interactions.csv"))
                         for split in ("discovery", "holdout")},
        "robustness": _records(robustness[["rule_id", "boot_pass", "grade"]]),
    }


def candidate_points() -> dict:
    """Task E's candidates, compactly: lift, q, risk?, n, productive?, men?, length."""
    table = pd.read_csv(RESULTS / "rules_by_sex" / "candidate_rules.csv")
    rows = [[_value(r.lift, 4), float(f"{r.q_value:.3g}"), int(r.direction == "risk"), int(r.n),
             int(bool(r.productive)), int(r.sex == "男"), int(r.length)] for r in table.itertuples()]
    return {"columns": ["lift", "q", "risk", "n", "productive", "men", "length"], "rows": rows}


def parse_tree(path: Path) -> dict:
    """sklearn's export_text tree as nested splits; leaves in reading (node-id) order."""
    lines = path.read_text(encoding="utf-8").splitlines()
    pos = 0

    def node(depth: int) -> dict:
        nonlocal pos
        line = lines[pos]
        leaf = re.match(r"^[| ]*\|--- weights: \[([\d.]+), ([\d.]+)\]", line)
        if leaf:
            pos += 1
            no, yes = float(leaf.group(1)), float(leaf.group(2))
            return {"n": int(no + yes), "affairs": int(yes)}
        split = re.match(r"^[| ]*\|--- (.+?) <= 0\.5$", line)
        feature = split.group(1)
        pos += 1
        left = node(depth + 1)  # the condition is false (<= 0.5)
        assert lines[pos].endswith(f"{feature} >  0.5")
        pos += 1
        right = node(depth + 1)  # the condition is true
        return {"split": feature, "no": left, "yes": right}

    return node(0)


def tree() -> dict:
    folder = RESULTS / "validation" / "full"
    text = (folder / "report.md").read_text(encoding="utf-8")
    leaves = pd.read_csv(folder / "tree_leaf_checks.csv")
    leaves["discovery_n"] = leaves["all_n"] - leaves["holdout_n"]
    leaves["node"] = leaves["note"].str.extract(r"node (\d+)")[0].astype(int)
    keep = ["rule_id", "node", "direction", "antecedent", "discovery_n", "discovery_rate", "holdout_n",
            "holdout_rate", "holdout_lift", "holdout_status", "never_divorced_lift", "never_divorced_status",
            "weighted_lift", "verdict"]
    auc = _search(r"ROC AUC: discovery (\d\.\d+), holdout (\d\.\d+)", text)
    return {
        "structure": parse_tree(folder / "tree.txt"),
        "leaves": _records(leaves.sort_values("node")[keep]),
        "cv": md_table(text, "| Max depth | CV AUC"),
        "importance": md_table(text, "| Column | Importance"),
        "auc": {"discovery": auc[0], "holdout": auc[1]},
        "base_rates": md_table(text, "| Group | Respondents"),
    }


def external() -> dict:
    folder = RESULTS / "validation" / "external"
    correlations = {}
    for survey, (years, age) in YEARS_AND_AGE.items():
        raw = pd.read_csv(rt.ROOT / "data" / "raw" / SURVEYS[survey])
        correlations[survey] = _value(np.corrcoef(raw[years], raw[age])[0, 1], 2)
    return {
        "claims": _records(pd.read_csv(folder / "claim_checks.csv")),
        "adjusted": _records(pd.read_csv(folder / "adjusted_ratios.csv")),
        "groups": _records(pd.read_csv(folder / "group_rates.csv").astype({"row": str})),
        "years_age_correlation": correlations,
    }


def clusters() -> dict:
    folder, checks = RESULTS / "clustering", RESULTS / "clustering_checks"
    report = (folder / "report.md").read_text(encoding="utf-8")
    check_text = (checks / "report.md").read_text(encoding="utf-8")
    out = {"checks": md_table(check_text, "| Survey | Lowest-rate cluster")}
    stability = re.findall(r"adjusted Rand index median ([\d.]+) \(range ([\d.]+)-([\d.]+)\)", report)
    chi = re.findall(r"chi-square = ([\d.]+), df = (\d+), p = ([\d.e-]+)", report)
    agreement = re.findall(r"Agreement with the \d K-Modes clusters: adjusted Rand index (\d\.\d+)", check_text)
    for i, survey in enumerate(("fair_1974", "aer_1969")):
        out[survey] = {
            "k_selection": _records(pd.read_csv(folder / f"{survey}_k_selection.csv")),
            "rates": _records(pd.read_csv(folder / f"{survey}_cluster_rates.csv")),
            "ari": {"median": float(stability[i][0]), "low": float(stability[i][1]), "high": float(stability[i][2])},
            "chi_square": {"value": float(chi[i][0]), "df": int(chi[i][1]), "p": float(chi[i][2])},
            "lca": _records(pd.read_csv(checks / f"{survey}_lca_selection.csv")),
            "lca_ari": float(agreement[i]),
            "within_years": _records(pd.read_csv(checks / f"{survey}_within_years_married.csv")),
        }
    return out


def models() -> dict:
    folder = RESULTS / "models"
    return {
        "summary": _records(pd.read_csv(folder / "summary.csv"))[0],
        "odds_ratios": _records(pd.read_csv(folder / "odds_ratios.csv")),
        "auc": _records(pd.read_csv(folder / "model_auc.csv")),
        "importance": _records(pd.read_csv(folder / "permutation_importance.csv")),
    }


def build() -> tuple[dict, dict]:
    gss = rt.attach_split(rt.load_gss("full"), rt.load_split())
    data = {
        "surveys": _records(pd.read_csv(RESULTS / "final" / "survey_overview.csv")),
        "gss": gss_overview(gss),
        "factors": factors(),
        "c": c_mining(),
        "rules": rules(),
        "within_sex": _records(pd.read_csv(RESULTS / "final" / "c_rules_within_sex.csv")),
        "checks": _records(pd.read_csv(RESULTS / "final" / "check_summary.csv")),
        "e": rules_by_sex(gss),
        "tree": tree(),
        "external": external(),
        "clusters": clusters(),
        "models": models(),
    }
    return data, candidate_points()


def write(out_dir=None) -> Path:
    out = Path(out_dir) if out_dir else OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    data, candidates = build()
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "e_candidates.json").write_text(
        json.dumps(candidates, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write the numbers behind the slide deck.")
    parser.add_argument("--out", help=f"output folder (default: {OUT_DIR.relative_to(rt.ROOT)})")
    args = parser.parse_args(argv)
    print(f"Wrote {write(args.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
