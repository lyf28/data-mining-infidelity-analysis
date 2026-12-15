"""Go back to the distribution behind each headline pattern (instructor's suggestion).

For the proposal's claims and the report's top rules (results/final/top_rules.csv), this looks at
who the matching respondents are and whether the pattern holds in every era:

* size: respondents covered and their share of the rule's population;
* composition: share of the matching respondents in each era, sex and age group, against the
  population's share (positive = over-represented);
* stability: affair rate and lift in each era (Wilson 95% intervals), with cells under 30 flagged.

Uses the full GSS file (discovery and holdout together), so rates are descriptive, not a test.

Run from the repository root:
    python scripts/pattern_distributions.py [--no-figures]

Writes results/distributions/{pattern_summary.csv,pattern_groups.csv,report.md} and
reports/figures/final/09_pattern_composition.png, 10_pattern_rate_by_era.png.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

import rule_tools as rt

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results/distributions"
FIG_DIR = ROOT / "reports/figures/final"
MIN_N = 30
CONCENTRATION_PP = 15.0
GROUPS = {
    "era": ["1990年代", "2000年代", "2010年後"],
    "sex": ["男", "女"],
    "age_group": ["29歲以下", "30-39歲", "40-49歲", "50-59歲", "60歲以上"],
}
CLAIM_IDS = ["P1", "P2", "P4", "P5"]
# Patterns drawn in the era figure: the four claims and the strongest risk/protective rules.
FIGURE_IDS = ["P1", "P2", "P4", "P5", "C01", "C13", "C46", "E-FS03"]


def load_patterns(root: Path = ROOT) -> pd.DataFrame:
    proposal = pd.read_csv(root / "rules/proposal_hypotheses.csv", dtype=str)
    proposal = proposal[proposal["rule_id"].isin(CLAIM_IDS)].assign(kind="提案說法")
    top = pd.read_csv(root / "results/final/top_rules.csv", dtype=str)
    top = top.assign(kind=top["direction"].map({"risk": "風險規則", "protective": "保護規則"}))
    cols = ["rule_id", "source", "direction", "antecedent", "population", "kind"]
    return pd.concat([proposal[cols], top[cols]], ignore_index=True).fillna({"population": ""})


def profile(frame: pd.DataFrame, row: pd.Series) -> tuple[dict, list[dict]]:
    population = frame[rt.condition_mask(frame, rt.parse_conditions(row["population"]))]
    match = population[rt.condition_mask(population, rt.parse_conditions(row["antecedent"]))]
    base = population[rt.TARGET].mean()
    rate = match[rt.TARGET].mean()
    summary = {
        "rule_id": row["rule_id"], "kind": row["kind"], "direction": row["direction"],
        "antecedent": row["antecedent"], "population": row["population"] or "全部",
        "n": len(match), "population_n": len(population), "share": len(match) / len(population),
        "rate": rate, "base_rate": base, "lift": rate / base,
    }
    groups = []
    for column, levels in GROUPS.items():
        for level in levels:
            pop_level = population[population[column] == level]
            hit = match[match[column] == level]
            n_hit = len(hit)
            level_rate = hit[rt.TARGET].mean() if n_hit else float("nan")
            level_base = pop_level[rt.TARGET].mean() if len(pop_level) else float("nan")
            low, high = rt.wilson_interval(level_rate, n_hit)
            groups.append({
                "rule_id": row["rule_id"], "group": column, "level": level,
                "n": n_hit, "match_share": n_hit / len(match) if len(match) else float("nan"),
                "population_share": len(pop_level) / len(population),
                "over_pp": 100 * (n_hit / len(match) - len(pop_level) / len(population)) if len(match) else float("nan"),
                "rate": level_rate, "rate_low": low, "rate_high": high,
                "base_rate": level_base, "lift": level_rate / level_base if n_hit else float("nan"),
            })
    return summary, groups


def flags(summary: dict, groups: pd.DataFrame) -> str:
    notes = []
    era = groups[groups["group"] == "era"]
    small = era[era["n"] < MIN_N]
    if len(small):
        notes.append("人數少：" + "、".join(f"{r.level} {r.n} 人" for r in small.itertuples()))
    risky = summary["direction"] == "risk"
    wrong_side = era[(era["n"] >= MIN_N) & ((era["lift"] <= 1) if risky else (era["lift"] >= 1))]
    if len(wrong_side):
        notes.append("方向翻轉：" + "、".join(f"{r.level} lift {r.lift:.2f}" for r in wrong_side.itertuples()))
    concentrated = groups[groups["over_pp"] >= CONCENTRATION_PP]
    concentrated = concentrated[~concentrated["group"].isin(_used_columns(summary))]
    if len(concentrated):
        notes.append("集中在：" + "、".join(f"{r.level}（多 {r.over_pp:.0f} 個百分點）" for r in concentrated.itertuples()))
    return "；".join(notes) or "—"


def _used_columns(summary: dict) -> set[str]:
    conditions = rt.parse_conditions(summary["antecedent"]) + rt.parse_conditions(
        "" if summary["population"] == "全部" else summary["population"])
    return {c.column for c in conditions}


def era_text(groups: pd.DataFrame) -> str:
    era = groups[groups["group"] == "era"]
    return " → ".join(f"{r.rate:.0%}（{r.n}）" if r.n else "—" for r in era.itertuples())


def write_report(summary: pd.DataFrame, groups: pd.DataFrame, path: Path) -> None:
    lines = [
        "# 有趣的 pattern 回頭看分佈",
        "",
        "Generated by `python scripts/pattern_distributions.py`; do not edit by hand. "
        "說明與解讀見 [docs/era_context.md](../../docs/era_context.md)。",
        "",
        "用完整 GSS（探索組加驗證組）描述每個 pattern 涵蓋的人：有多少人、集中在哪些年代、性別和年齡，"
        "以及三個年代各自的外遇比例。比例是描述，不是檢定；檢定見 [rule validation](../../docs/rule_validation.md)。",
        "",
        "| 規則 | 類型 | 條件 | 母體 | 人數（佔母體） | 外遇比例（母體） | lift | 各年代外遇比例（人數）1990s → 2000s → 2010s | 提醒 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in summary.itertuples():
        g = groups[groups["rule_id"] == r.rule_id]
        lines.append(
            f"| {r.rule_id} | {r.kind} | {r.antecedent.replace(' & ', ' ＋ ')} | {r.population} | "
            f"{r.n:,}（{r.share:.1%}） | {r.rate:.1%}（{r.base_rate:.1%}） | {r.lift:.2f} | {era_text(g)} | {r.flags} |"
        )
    lines += [
        "",
        f"提醒的規則：年代人數少於 {MIN_N}；某年代 lift 跑到宣稱方向的另一側；"
        f"符合的人在某個年代、性別或年齡層比母體多 {CONCENTRATION_PP:.0f} 個百分點以上（規則本身用到的欄位不算）。",
        "",
        "完整數字：`pattern_summary.csv`（每條一列）、`pattern_groups.csv`（每條規則 × 年代、性別、年齡層）。",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)

    frame = rt.load_gss("full")
    patterns = load_patterns()
    summaries, all_groups = [], []
    for _, row in patterns.iterrows():
        summary, groups = profile(frame, row)
        summary["flags"] = flags(summary, pd.DataFrame(groups))
        summaries.append(summary)
        all_groups += groups
    summary = pd.DataFrame(summaries)
    groups = pd.DataFrame(all_groups)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary.round(4).to_csv(OUT_DIR / "pattern_summary.csv", index=False, encoding="utf-8")
    groups.round(4).to_csv(OUT_DIR / "pattern_groups.csv", index=False, encoding="utf-8")
    write_report(summary, groups, OUT_DIR / "report.md")
    if not args.no_figures:
        import context_figures as cf
        cf.pattern_composition(summary, groups, FIG_DIR / "09_pattern_composition.png")
        cf.pattern_rate_by_era(summary, groups, FIGURE_IDS, FIG_DIR / "10_pattern_rate_by_era.png")
    print(summary[["rule_id", "n", "share", "rate", "lift", "flags"]].to_string(index=False))


if __name__ == "__main__":
    main()
