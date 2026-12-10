"""Final summary for the written report and slides.

Writes summary tables to results/final/ and slide figures (Traditional Chinese labels) to
reports/figures/final/. It reads the GSS extract, the 1969 and 1974 surveys, and the
committed results of the other analyses; run those first:

    python scripts/validate_rules.py
    python scripts/external_validation.py
    python scripts/model_comparison.py
    python scripts/final_report.py

Options: --out (tables), --fig-dir (figures), --no-figures.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402

TABLE_DIR = rt.ROOT / "results" / "final"
FIGURE_DIR = rt.ROOT / "reports" / "figures" / "final"
RULE_CHECKS = rt.ROOT / "results" / "validation" / "full" / "rule_checks.csv"
LEAF_CHECKS = rt.ROOT / "results" / "validation" / "full" / "tree_leaf_checks.csv"
CLAIM_CHECKS = rt.ROOT / "results" / "validation" / "external" / "claim_checks.csv"
ADJUSTED = rt.ROOT / "results" / "validation" / "external" / "adjusted_ratios.csv"
MODEL_DIR = rt.ROOT / "results" / "models"
SURVEY_1969 = rt.ROOT / "data" / "raw" / "affairs_both_1969.csv"
SURVEY_1974 = rt.ROOT / "data" / "raw" / "affairs_women_1974.csv"
MIN_N = 30
TOP_RULES = 6

# Columns shown per sex, in a natural category order. The first nine are drawn.
FACTORS = {
    "marriage_happiness": ["很快樂", "還算快樂", "不太快樂"],
    "life_happiness": ["很快樂", "還算快樂", "不太快樂"],
    "religiosity_3": ["高(幾乎每週去)", "中(偶爾去)", "低(幾乎不去教堂)"],
    "children_3": ["沒有", "1到2個", "3個以上"],
    "age_group": ["29歲以下", "30-39歲", "40-49歲", "50-59歲", "60歲以上"],
    "education_3": ["高中以下", "大學", "研究所"],
    "prestige_3": ["低", "中", "高"],
    "ever_divorced": ["否", "是"],
    "era": ["1990年代", "2000年代", "2010年後"],
    "religion": ["基督新教", "天主教", "其他宗教", "無宗教"],
    "income_3": ["低", "中", "高", "無收入或未回答"],
    "work_status": ["全職", "兼職", "持家", "退休", "失業", "其他"],
    "race": ["白人", "黑人", "其他"],
    "marital_now": ["已婚", "分居", "離婚", "喪偶"],
    "attitude": ["總是錯", "幾乎總是錯", "有時錯", "完全沒錯"],
    "same_religion": ["相同", "不同"],
    "spouse_edu_gap": ["配偶較低", "相同", "配偶較高"],
}
FIGURE_FACTORS = list(FACTORS)[:9]
SOURCES = {"proposal": "提案假設", "C": "Task C 整體規則", "E": "Task E 男女分開", "tree": "決策樹的葉節點"}
MINED = ("C", "E")
SPLITS = ("discovery", "holdout")
PASS = "pass"


def _rate_row(outcome: pd.Series) -> dict:
    n, affairs = len(outcome), int(outcome.sum())
    rate = affairs / n if n else math.nan
    low, high = rt.wilson_interval(rate, n) if n else (math.nan, math.nan)
    return {"n": n, "affairs": affairs, "rate": rate, "rate_low": low, "rate_high": high}


def survey_overview(gss: pd.DataFrame) -> pd.DataFrame:
    """Affair rate by survey and sex. The three outcome definitions differ."""
    old = pd.read_csv(SURVEY_1969)
    women_1974 = pd.read_csv(SURVEY_1974)
    groups = [
        ("GSS 1991-2022", "男", gss.loc[gss["sex"] == "男", rt.TARGET]),
        ("GSS 1991-2022", "女", gss.loc[gss["sex"] == "女", rt.TARGET]),
        ("GSS 1991-2022", "全部", gss[rt.TARGET]),
        ("1969 Psychology Today", "男", (old.loc[old["gender"] == "male", "affairs"] > 0).astype(int)),
        ("1969 Psychology Today", "女", (old.loc[old["gender"] == "female", "affairs"] > 0).astype(int)),
        ("1969 Psychology Today", "全部", (old["affairs"] > 0).astype(int)),
        ("1974 Redbook", "女", (women_1974["affairs"] > 0).astype(int)),
    ]
    return pd.DataFrame([{"survey": s, "sex": sex, **_rate_row(y)} for s, sex, y in groups])


def factor_rates(gss: pd.DataFrame) -> pd.DataFrame:
    """Affair rate in every category of every condition, for men, women and everyone."""
    rows = []
    for column, categories in FACTORS.items():
        for category in categories:
            in_category = gss[column] == category
            for sex in ("男", "女", "全部"):
                mask = in_category if sex == "全部" else in_category & (gss["sex"] == sex)
                rows.append({"column": column, "category": category, "sex": sex,
                             **_rate_row(gss.loc[mask, rt.TARGET])})
    return pd.DataFrame(rows)


def _claimed_side(lift: pd.Series, direction: pd.Series) -> pd.Series:
    """True where a lift lies on the side of 1 that the rule claims."""
    return ((direction == "risk") & (lift > 1)) | ((direction == "protective") & (lift < 1))


def rule_metrics(gss: pd.DataFrame, rules: pd.DataFrame) -> pd.DataFrame:
    """Association-rule metrics of every checked rule, on the discovery and the holdout split.

    For a rule X => affair within its population P (everyone, or e.g. married men):
    coverage = |P & X| / |P|, support = |P & X & affair| / |P|,
    confidence = |P & X & affair| / |P & X| (the covered respondents' affair rate),
    lift = confidence / affair rate of P.

    `retained` = ln(holdout lift) / ln(discovery lift), for the mined rules (tasks C and E):
    1 = the discovery effect replicates in full, 0 = nothing is left, negative = the other side of 1.
    """
    loaded = {r.rule_id: r for r in rt.load_rules(sorted((rt.ROOT / "rules").glob("*.csv")))}
    rows = []
    for row in rules.itertuples():
        rule = loaded[row.rule_id]
        out = {"rule_id": rule.rule_id, "source": rule.source, "direction": rule.direction,
               "population": rule.population_text, "antecedent": rule.antecedent_text,
               "length": len(rule.antecedent)}
        for split in SPLITS:
            part = gss[gss["split"] == split]
            population = part[rt.condition_mask(part, rule.population)]
            covered = population[rt.condition_mask(population, rule.antecedent)]
            n_pop, n, affairs = len(population), len(covered), int(covered[rt.TARGET].sum())
            base = population[rt.TARGET].mean()
            out.update({
                f"{split}_population_n": n_pop, f"{split}_population_affairs": int(population[rt.TARGET].sum()),
                f"{split}_n": n, f"{split}_affairs": affairs,
                f"{split}_coverage": n / n_pop, f"{split}_support": affairs / n_pop,
                f"{split}_confidence": affairs / n if n else math.nan,
                f"{split}_base_rate": base, f"{split}_lift": affairs / n / base if n else math.nan,
            })
        out.update({"holdout_lift_low": row.holdout_lift_low, "holdout_lift_high": row.holdout_lift_high,
                    "holdout_q": row.holdout_q})
        mined = rule.source in MINED
        ratio = math.log(out["holdout_lift"]) / math.log(out["discovery_lift"])
        out["retained"] = ratio if mined else math.nan
        out["closer_to_1"] = (abs(math.log(out["holdout_lift"])) < abs(math.log(out["discovery_lift"]))
                              if mined else pd.NA)
        rows.append(out)
    return pd.DataFrame(rows)


def check_summary(rules: pd.DataFrame, leaves: pd.DataFrame, metrics: pd.DataFrame) -> pd.DataFrame:
    """Per rule source, how many rules meet each check, counted from the numbers themselves.

    `*_ci_claimed_side` = the whole 95% interval of the lift lies on the claimed side of 1 (status
    "pass" in rule_checks.csv); `eras_same_side` = the lift is on the claimed side in all three eras.
    Shrinkage columns are filled for the mined rules only.
    """
    rows = []
    for source, label in SOURCES.items():
        part = leaves if source == "tree" else rules[rules["source"] == source]
        row = {
            "source": source, "label": label, "rules": len(part),
            "holdout_claimed_side": int(_claimed_side(part["holdout_lift"], part["direction"]).sum()),
            "holdout_ci_claimed_side": int((part["holdout_status"] == PASS).sum()),
            "holdout_q_below_005": int((part["holdout_q"] < 0.05).sum()) if "holdout_q" in part else math.nan,
            "eras_same_side": int((part["eras_status"] == PASS).sum()),
            "never_divorced_ci_claimed_side": int((part["never_divorced_status"] == PASS).sum()),
            "never_divorced_not_applicable": int((part["never_divorced_status"] == "not applicable").sum()),
            "weighted_ci_claimed_side": int((part["weighted_status"] == PASS).sum()),
            "closer_to_1": math.nan, "median_retained": math.nan,
        }
        if source in MINED:
            mined = metrics[metrics["source"] == source]
            row["closer_to_1"] = int(mined["closer_to_1"].sum())
            row["median_retained"] = mined["retained"].median()
        rows.append(row)
    return pd.DataFrame(rows)


def _condition_set(row) -> frozenset[str]:
    text = " & ".join(t for t in (row["population"], row["antecedent"]) if isinstance(t, str) and t)
    return frozenset(part.strip() for part in text.split("&"))


def within_sex(gss: pd.DataFrame, rules: pd.DataFrame) -> pd.DataFrame:
    """Holdout lift of rules that name a sex in their conditions, measured against that sex only.

    A rule such as `race=黑人 & sex=男` measured against everyone partly restates that men
    report more affairs; comparing with men alone removes that part.
    """
    loaded = {r.rule_id: r for r in rt.load_rules(sorted((rt.ROOT / "rules").glob("*.csv")))}
    holdout = gss["split"] == "holdout"
    rows = []
    for row in rules.itertuples():
        rule = loaded[row.rule_id]
        sexes = [c for c in rule.antecedent if c.column == "sex"]
        if not sexes or any(c.column == "sex" for c in rule.population):
            continue
        population = holdout & rt.condition_mask(gss, rule.population)
        same_sex = population & rt.condition_mask(gss, tuple(sexes))
        covered = population & rt.condition_mask(gss, rule.antecedent)
        rate = gss.loc[covered, rt.TARGET].mean()
        rows.append({
            "rule_id": rule.rule_id, "source": rule.source, "direction": rule.direction,
            "sex": "/".join(sexes[0].values), "holdout_n": int(covered.sum()), "holdout_rate": rate,
            "holdout_lift": row.holdout_lift, "same_sex_base_rate": gss.loc[same_sex, rt.TARGET].mean(),
            "same_sex_lift": rate / gss.loc[same_sex, rt.TARGET].mean(), "verdict": row.verdict,
        })
    return pd.DataFrame(rows)


def top_rules(rules: pd.DataFrame, sex_lifts: pd.DataFrame) -> pd.DataFrame:
    """Strongest replicated combinations from tasks C and E, by conservative holdout lift.

    Only robust rules whose holdout result survives the false discovery rate; a rule whose
    conditions equal a higher-ranked one (same people, e.g. C01 and E-MS01) is skipped.
    """
    mined = rules[rules["source"].isin(["C", "E"]) & (rules["verdict"] == "robust")
                  & (rules["holdout_q"] < 0.05)].copy()
    mined = mined.merge(sex_lifts[["rule_id", "same_sex_lift"]], on="rule_id", how="left")
    picked = []
    for direction, key, ascending in (("risk", "holdout_lift_low", False),
                                      ("protective", "holdout_lift_high", True)):
        seen = set()
        part = mined[mined["direction"] == direction].sort_values(key, ascending=ascending)
        for _, row in part.iterrows():
            conditions = _condition_set(row)
            if conditions in seen:
                continue
            seen.add(conditions)
            picked.append({**row.to_dict(), "rank": len(seen)})
            if len(seen) == TOP_RULES:
                break
    columns = ["direction", "rank", "rule_id", "source", "population", "antecedent", "holdout_n",
               "holdout_rate", "holdout_rate_low", "holdout_rate_high", "holdout_base_rate",
               "holdout_lift", "holdout_lift_low", "holdout_lift_high", "holdout_q", "same_sex_lift"]
    return pd.DataFrame(picked)[columns].fillna({"population": ""})


def run(out_dir=None, fig_dir=None, figures: bool = True) -> dict:
    gss = rt.attach_split(rt.load_gss("full"), rt.load_split())
    rules = pd.read_csv(RULE_CHECKS).fillna({"population": ""})
    leaves = pd.read_csv(LEAF_CHECKS)
    sex_lifts = within_sex(gss, rules[rules["source"] == "C"])
    metrics = rule_metrics(gss, rules)
    tables = {
        "survey_overview": survey_overview(gss),
        "factors_by_sex": factor_rates(gss),
        "rule_metrics": metrics,
        "check_summary": check_summary(rules, leaves, metrics),
        "c_rules_within_sex": sex_lifts,
        "top_rules": top_rules(rules, sex_lifts),
    }
    out = Path(out_dir) if out_dir else TABLE_DIR
    out.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False, float_format="%.4f", lineterminator="\n")
    if figures:
        import final_figures as ff

        figs = Path(fig_dir) if fig_dir else FIGURE_DIR
        figs.mkdir(parents=True, exist_ok=True)
        ff.plot_survey_overview(tables["survey_overview"], figs / "01_survey_overview.png")
        ff.plot_factors_by_sex(tables["factors_by_sex"], FIGURE_FACTORS, figs / "02_factors_by_sex.png")
        ff.plot_four_claims(pd.read_csv(CLAIM_CHECKS), pd.read_csv(ADJUSTED), figs / "03_four_claims.png")
        ff.plot_lift_shrinkage(metrics[metrics["source"].isin(MINED)], figs / "04_discovery_vs_holdout_lift.png")
        top = tables["top_rules"]
        ff.plot_top_rules(top[top["direction"] == "risk"], "risk", figs / "05_top_risk_rules.png")
        ff.plot_top_rules(top[top["direction"] == "protective"], "protective",
                          figs / "06_top_protective_rules.png")
        summary = pd.read_csv(MODEL_DIR / "summary.csv").iloc[0]
        ff.plot_odds_ratios(pd.read_csv(MODEL_DIR / "odds_ratios.csv"), summary,
                            figs / "07_adjusted_odds_ratios.png")
        ff.plot_model_comparison(pd.read_csv(MODEL_DIR / "model_auc.csv"),
                                 pd.read_csv(MODEL_DIR / "permutation_importance.csv"), summary,
                                 figs / "08_model_comparison.png")
    return {"tables": tables, "out": out}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Final summary tables and slide figures.")
    parser.add_argument("--out", help=f"table folder (default: {TABLE_DIR.relative_to(rt.ROOT)})")
    parser.add_argument("--fig-dir", help=f"figure folder (default: {FIGURE_DIR.relative_to(rt.ROOT)})")
    parser.add_argument("--no-figures", action="store_true", help="skip the PNG figures")
    args = parser.parse_args(argv)
    result = run(args.out, args.fig_dir, figures=not args.no_figures)
    summary = result["tables"]["check_summary"]
    print(summary.drop(columns="source").to_string(index=False))
    print(f"\nWrote {result['out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
