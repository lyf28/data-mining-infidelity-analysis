"""Task D: check whether candidate rules still hold under four tests.

1. Other people: the 30% holdout split, and each survey era separately.
2. Never divorced: only respondents with ever_divorced = 否.
3. Survey weights: weighted instead of raw affair rates.
4. Decision tree: does an independently grown tree split on the same columns?

Run from the repository root:

    python scripts/validate_rules.py                    # full extract, every rules/*.csv
    python scripts/validate_rules.py --data balanced
    python scripts/validate_rules.py --rules rules/proposal_hypotheses.csv
    python scripts/validate_rules.py --check-only --rules rules/C_overall.csv

Results are written to results/validation/<data>/ (report.md, CSVs, figures).
``--check-only`` checks the format and labels of rule files without computing
or writing anything, so rule miners can test a file without seeing holdout results.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import decision_tree as dt  # noqa: E402
import rule_tools as rt  # noqa: E402

MIN_N = 30
FDR_Q = 0.05  # holdout false discovery rate reported next to the verdicts
# Not "n/a": pandas.read_csv would turn that label into a missing value.
NOT_APPLICABLE = "not applicable"
NEVER_DIVORCED = rt.Condition("ever_divorced", ("否",))
ERA_KEYS = {"1990年代": "1990s", "2000年代": "2000s", "2010年後": "2010s"}
CHECKS = ("holdout", "eras", "never_divorced", "weighted")
CHECK_NAMES = {
    "holdout": "holdout",
    "eras": "eras",
    "never_divorced": "never divorced",
    "weighted": "weighted",
}
VERDICT_ORDER = ("robust", "supported", "mixed", "not replicated", "insufficient")


def direction_status(direction: str, group: rt.Rate, base: float, min_n: int = MIN_N) -> str:
    """pass: 95% CI on the claimed side of the base rate; weak: right side, CI overlaps;
    fail: wrong side (or equal); few: fewer than ``min_n`` covered respondents."""
    if group.n < min_n:
        return "few"
    if direction == "risk":
        if group.low > base:
            return "pass"
        return "weak" if group.rate > base else "fail"
    if group.high < base:
        return "pass"
    return "weak" if group.rate < base else "fail"


def compare(prefix, frame, covered, direction, weighted=False) -> dict:
    """Rate, interval and lift of the covered rows against all rows of ``frame``."""
    base = rt.outcome_rate(frame, weighted).rate
    group = rt.outcome_rate(frame[covered], weighted)
    lift = group.rate / base if base > 0 else math.nan
    row = {
        f"{prefix}_n": group.n,
        f"{prefix}_rate": group.rate,
        f"{prefix}_rate_low": group.low,
        f"{prefix}_rate_high": group.high,
        f"{prefix}_base_rate": base,
        f"{prefix}_lift": lift,
        f"{prefix}_lift_low": group.low / base if base > 0 else math.nan,
        f"{prefix}_lift_high": group.high / base if base > 0 else math.nan,
        f"{prefix}_status": direction_status(direction, group, base),
    }
    if weighted:
        row[f"{prefix}_n_eff"] = group.n_eff
    return row


def one_sided_p(outcomes: pd.Series, base: float, direction: str) -> float:
    """Exact binomial p-value for the covered rate being on the claimed side of ``base``."""
    if not len(outcomes) or not 0 < base < 1:
        return math.nan
    alternative = "greater" if direction == "risk" else "less"
    return float(binomtest(int(outcomes.sum()), len(outcomes), base, alternative=alternative).pvalue)


def bh_qvalues(p_values: pd.Series) -> pd.Series:
    """Benjamini-Hochberg adjusted p-values; missing p-values stay missing and are not counted."""
    valid = p_values.dropna().sort_values()
    ranked = valid.to_numpy() * len(valid) / np.arange(1, len(valid) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1].clip(max=1.0)
    return pd.Series(q, index=valid.index, dtype=float).reindex(p_values.index)


def fdr_summary(rules_table: pd.DataFrame) -> str:
    """How many rules of each verdict keep holdout q below FDR_Q."""
    kept = rules_table["holdout_q"] < FDR_Q
    counts = [
        f"{int((kept & (rules_table['verdict'] == v)).sum())} of {int((rules_table['verdict'] == v).sum())} {v}"
        for v in VERDICT_ORDER if (rules_table["verdict"] == v).any()
    ]
    return (
        "Holdout false discovery rate: a one-sided exact binomial test compares each rule's holdout "
        "rate with its population's holdout rate, adjusted with Benjamini-Hochberg over all "
        f"{len(rules_table)} rules (`holdout_q` in `rule_checks.csv`). q < {FDR_Q}: " + ", ".join(counts) + "."
    )


def era_check(population, covered, direction) -> dict:
    """Is the rate on the claimed side of each era's own base rate?"""
    row, available, consistent = {}, 0, 0
    for era in sorted(population["era"].dropna().unique()):
        key = ERA_KEYS.get(era, era)
        in_era = population["era"] == era
        base = population.loc[in_era, rt.TARGET].mean()
        group = population.loc[in_era & covered, rt.TARGET]
        lift = group.mean() / base if len(group) and base > 0 else math.nan
        row[f"era_{key}_n"] = len(group)
        row[f"era_{key}_lift"] = lift
        if len(group) >= MIN_N:
            available += 1
            consistent += bool(lift > 1) if direction == "risk" else bool(lift < 1)
    if available < 2:
        status = "few"
    elif consistent == available:
        status = "pass"
    elif consistent == available - 1:
        status = "weak"
    else:
        status = "fail"
    row["eras_consistent"] = f"{consistent}/{available}"
    row["eras_status"] = status
    return row


def impossible_in(rule: rt.Rule, subset: pd.DataFrame) -> bool:
    """True when no respondent in ``subset`` can meet the rule (e.g. a divorced-only rule)."""
    return any(
        not set(condition.values) & set(rt.observed_labels(subset[condition.column]))
        for condition in rule.population + rule.antecedent
    )


def verdict(statuses: dict) -> tuple[str, str]:
    """Combine the check statuses into one verdict plus a short reason."""
    holdout = statuses["holdout"]
    if holdout == "few":
        return "insufficient", f"fewer than {MIN_N} covered respondents in the holdout"
    if holdout == "fail":
        return "not replicated", "holdout rate is not on the claimed side of the base rate"
    applicable = {check: s for check, s in statuses.items() if s not in (NOT_APPLICABLE, "few")}
    failed = [CHECK_NAMES[c] for c, s in applicable.items() if s == "fail"]
    weak = [CHECK_NAMES[c] for c, s in applicable.items() if s == "weak"]
    if failed:
        return "mixed", "fails: " + ", ".join(failed)
    if weak:
        return "supported", "right direction but not significant: " + ", ".join(weak)
    return "robust", "passes every applicable check"


def evaluate_rule(rule: rt.Rule, data: pd.DataFrame, tree_columns: set[str]) -> dict:
    population = data[rt.condition_mask(data, rule.population)]
    covered = rt.condition_mask(population, rule.antecedent)
    row = {
        "rule_id": rule.rule_id,
        "source": rule.source,
        "direction": rule.direction,
        "population": rule.population_text,
        "antecedent": rule.antecedent_text,
        "note": rule.note,
    }
    # Reference: every respondent, i.e. what the rule search itself could see.
    row.update(compare("all", population, covered, rule.direction))
    # 1. Other people: holdout respondents, then each survey era.
    holdout = population["split"] == "holdout"
    row.update(compare("holdout", population[holdout], covered[holdout], rule.direction))
    row["holdout_p"] = one_sided_p(
        population.loc[holdout & covered, rt.TARGET], row["holdout_base_rate"], rule.direction
    )
    row.update(era_check(population, covered, rule.direction))
    # 2. Only respondents who never divorced.
    never = rt.condition_mask(population, (NEVER_DIVORCED,))
    row.update(compare("never_divorced", population[never], covered[never], rule.direction))
    if impossible_in(rule, population[never]):
        row["never_divorced_status"] = NOT_APPLICABLE
    # 3. Survey weights.
    row.update(compare("weighted", population, covered, rule.direction, weighted=True))
    # 4. Columns the decision tree also chose (informational, not part of the verdict).
    matched = [c for c in rule.columns if dt.FEATURE_ALIASES.get(c, c) in tree_columns]
    row["tree_columns_used"] = f"{len(matched)}/{len(rule.columns)}"
    row["tree_matched_columns"] = ", ".join(matched)
    row["verdict"], row["reason"] = verdict({check: row[f"{check}_status"] for check in CHECKS})
    return row


def base_rate_table(data: pd.DataFrame) -> pd.DataFrame:
    groups = {
        "All respondents": data.index == data.index,
        "Discovery split": data["split"] == "discovery",
        "Holdout split": data["split"] == "holdout",
        "Never divorced": rt.condition_mask(data, (NEVER_DIVORCED,)),
        "Men (男)": data["sex"] == "男",
        "Women (女)": data["sex"] == "女",
    }
    rows = []
    for name, mask in groups.items():
        frame = data[mask]
        rows.append({
            "group": name,
            "respondents": len(frame),
            "affair_rate": rt.outcome_rate(frame).rate,
            "weighted_affair_rate": rt.outcome_rate(frame, weighted=True).rate,
        })
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- report

def pct(value: float) -> str:
    return "-" if pd.isna(value) else f"{100 * value:.1f}%"


def num(value: float) -> str:
    return "-" if pd.isna(value) else f"{value:.2f}"


def display_conditions(text: str, categories: dict) -> str:
    """Shorten tree-style conditions: ``a=x|y|z`` with one label left out becomes ``a ≠ w``."""
    parts = []
    for condition in rt.parse_conditions(text):
        labels = categories.get(condition.column, [])
        excluded = [label for label in labels if label not in condition.values]
        if len(condition.values) == 1:
            parts.append(condition.text())
        elif len(excluded) == 1:
            parts.append(f"{condition.column}≠{excluded[0]}")
        elif excluded and len(excluded) < len(condition.values):
            parts.append(f"{condition.column}∉{{{', '.join(excluded)}}}")
        else:
            parts.append(condition.text())
    return " & ".join(parts)


def lift_with_status(lift: float, status: str) -> str:
    return status if status == NOT_APPLICABLE else f"{num(lift)} {status}"


def markdown_table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |" for row in rows]
    return lines


def check_cells(row) -> list[str]:
    eras = " / ".join(num(row.get(f"era_{key}_lift")) for key in ERA_KEYS.values())
    return [
        f"{num(row['all_lift'])}",
        f"{num(row['holdout_lift'])} ({num(row['holdout_lift_low'])}-{num(row['holdout_lift_high'])}) "
        f"{row['holdout_status']}",
        f"{eras} {row['eras_status']}",
        lift_with_status(row["never_divorced_lift"], row["never_divorced_status"]),
        lift_with_status(row["weighted_lift"], row["weighted_status"]),
    ]


def lift_figure_name(source: str) -> str:
    """One lift figure per rule source (C, E, proposal), so each stays slide-sized."""
    return f"rule_lifts_{re.sub(r'[^0-9A-Za-z_-]+', '_', source)}.png"


def render_report(data_name, data, rules_table, leaf_table, tree, rule_paths, categories) -> str:
    base = base_rate_table(data)
    verdict_counts = rules_table["verdict"].value_counts() if len(rules_table) else pd.Series(dtype=int)
    lines = [
        "# Rule validation results (task D)",
        "",
        f"Generated by `python scripts/validate_rules.py --data {data_name}`; do not edit by hand. "
        "Method, rule format and how to read each status: "
        "[docs/rule_validation.md](../../../docs/rule_validation.md).",
        "",
        "Rule files: " + ", ".join(f"`{p}`" for p in rule_paths) + ".",
        "",
        "## Respondents and base rates",
        "",
        "Lift = affair rate of the respondents a rule covers / affair rate of everyone in the same "
        "group. Risk rules claim lift > 1, protective rules lift < 1.",
        "",
    ]
    lines += markdown_table(
        ["Group", "Respondents", "Affair rate", "Weighted affair rate"],
        [[r.group, f"{r.respondents:,}", pct(r.affair_rate), pct(r.weighted_affair_rate)]
         for r in base.itertuples()],
    )
    if data_name != "full":
        lines += ["", "Note: the stored weights were not re-scaled for the balanced subset, so the "
                  "weighted check is only indicative here."]

    lines += [
        "",
        "## Candidate rules",
        "",
        "Each cell shows the lift and the status of that check: **pass** (95% interval entirely "
        "on the claimed side of the base rate), **weak** (right side, interval overlaps), "
        "**fail** (wrong side), **few** (fewer than 30 covered respondents), **not applicable** "
        "(nobody in that subset can meet the rule). Eras: lift in the 1990s / 2000s / 2010s; "
        "pass = right side in every era, weak = all but one era. Tree: rule columns that the "
        "decision tree also split on (informational, not part of the verdict).",
        "",
        "Verdicts: " + ", ".join(f"{name} {int(verdict_counts.get(name, 0))}" for name in VERDICT_ORDER) + ".",
        "",
    ]
    if len(rules_table):
        lines += [fdr_summary(rules_table), ""]
    has_population = bool(len(rules_table)) and rules_table["population"].astype(bool).any()
    header = ["ID", "Claim", "Conditions"] + (["Population"] if has_population else []) + [
        "All data", "Holdout (95% CI)", "Eras", "Never divorced", "Weighted", "Tree", "Verdict"]
    body = []
    for _, row in rules_table.iterrows():
        cells = [row["rule_id"], row["direction"], row["antecedent"]]
        cells += [row["population"] or "everyone"] if has_population else []
        cells += check_cells(row) + [row["tree_columns_used"], f"**{row['verdict']}**"]
        body.append(cells)
    lines += markdown_table(header, body)
    notes = [f"- **{r['rule_id']}** ({r['verdict']}): {r['reason']}." for _, r in rules_table.iterrows()
             if r["verdict"] != "robust"]
    if notes:
        lines += ["", "Why a rule is not robust:", ""] + notes
    if len(rules_table):
        lines += ["", "Lift under each check, one figure per rule source:"]
        for source in rules_table["source"].unique():
            lines += ["", f"![Rule lift under each check: {source}]({lift_figure_name(source)})"]

    best = tree.cv_table.loc[tree.cv_table["cv_auc_mean"].idxmax()]
    lines += [
        "",
        "## Decision tree",
        "",
        f"Grown on the discovery split only ({int((data['split'] == 'discovery').sum()):,} respondents), "
        f"one-hot conditions with blanks as `(missing)`, at least {dt.MIN_SAMPLES_LEAF} respondents "
        f"per leaf. {dt.CV_FOLDS}-fold cross-validation picks depth {tree.one_se_depth} (smallest depth "
        f"within one standard error of the best AUC, {best['cv_auc_mean']:.3f}); the tree "
        f"is capped at depth {tree.depth} to stay readable. ROC AUC: discovery "
        f"{tree.discovery_auc:.3f}, holdout {tree.holdout_auc:.3f}.",
        "",
    ]
    lines += markdown_table(
        ["Max depth", "CV AUC (mean)", "Standard error"],
        [[str(r.max_depth), f"{r.cv_auc_mean:.4f}", f"{r.cv_auc_se:.4f}"] for r in tree.cv_table.itertuples()],
    )
    lines += ["", "![Decision tree](decision_tree.png)", "", "Columns the tree splits on:", ""]
    used = tree.importance[tree.importance["importance"] > 0]
    lines += markdown_table(
        ["Column", "Importance"], [[r.column, f"{r.importance:.3f}"] for r in used.itertuples()]
    )
    lines += [
        "",
        "Leaves as rules, highest discovery affair rate first. The holdout columns are the "
        "out-of-sample replication of each leaf.",
        "",
    ]
    leaf_rows = []
    for _, row in leaf_table.iterrows():
        discovery_n = int(row["all_n"] - row["holdout_n"])
        leaf_rows.append([
            row["rule_id"], display_conditions(row["antecedent"], categories), f"{discovery_n:,}",
            pct(row["discovery_rate"]), f"{int(row['holdout_n']):,}", pct(row["holdout_rate"]),
            lift_with_status(row["holdout_lift"], row["holdout_status"]),
            lift_with_status(row["never_divorced_lift"], row["never_divorced_status"]),
            lift_with_status(row["weighted_lift"], row["weighted_status"]), f"**{row['verdict']}**",
        ])
    lines += markdown_table(
        ["Leaf", "Conditions", "Discovery n", "Discovery rate", "Holdout n", "Holdout rate",
         "Holdout lift", "Never divorced", "Weighted", "Verdict"],
        leaf_rows,
    )
    return "\n".join(lines) + "\n"


# -------------------------------------------------------------------- run

def shown(path: Path) -> str:
    """Repository-relative path for messages and the report."""
    resolved = Path(path).resolve()
    return resolved.relative_to(rt.ROOT).as_posix() if resolved.is_relative_to(rt.ROOT) else str(path)


def rule_files(rule_paths=None) -> list[Path]:
    """The given rule files, or every ``rules/*.csv`` when none are given."""
    if rule_paths is None:
        return sorted((rt.ROOT / "rules").glob("*.csv"))
    return [Path(p) for p in rule_paths]


def check_rule_files(data_name: str = "full", rule_paths=None) -> list[rt.Rule]:
    """Parse rule files and check their labels against the data; compute no results."""
    rules = rt.load_rules(rule_files(rule_paths))
    rt.check_vocabulary(rules, rt.load_gss(data_name))
    return rules


def run(data_name: str = "full", rule_paths=None, out_dir=None, figures: bool = True) -> dict:
    data = rt.attach_split(rt.load_gss(data_name), rt.load_split())
    rule_paths = rule_files(rule_paths)
    rules = rt.load_rules(rule_paths)
    rt.check_vocabulary(rules, data)

    tree = dt.fit_tree(data)
    tree_columns = set(tree.importance.loc[tree.importance["importance"] > 0, "column"])
    rules_table = pd.DataFrame([evaluate_rule(rule, data, tree_columns) for rule in rules])
    if len(rules_table):
        rules_table.insert(rules_table.columns.get_loc("holdout_p") + 1, "holdout_q",
                           bh_qvalues(rules_table["holdout_p"]))
    leaf_table = pd.DataFrame([evaluate_rule(rule, data, tree_columns) for rule in tree.leaf_rules])
    discovery = data["split"] == "discovery"
    leaf_table.insert(
        leaf_table.columns.get_loc("holdout_n"),
        "discovery_rate",
        [data.loc[discovery & rt.condition_mask(data, r.antecedent), rt.TARGET].mean()
         for r in tree.leaf_rules],
    )
    leaf_table = leaf_table.drop(columns=["tree_columns_used", "tree_matched_columns"])

    out = Path(out_dir) if out_dir else rt.ROOT / "results" / "validation" / data_name
    out.mkdir(parents=True, exist_ok=True)
    categories = {column: rt.observed_labels(data[column]) for column in data.columns
                  if column not in rt.NOT_CONDITIONS}
    csv_options = {"index": False, "float_format": "%.4f", "lineterminator": "\n"}
    rules_table.to_csv(out / "rule_checks.csv", **csv_options)
    leaf_table.to_csv(out / "tree_leaf_checks.csv", **csv_options)
    (out / "tree.txt").write_text(tree.text, encoding="utf-8")
    report = render_report(
        data_name, data, rules_table, leaf_table, tree, [shown(p) for p in rule_paths], categories
    )
    (out / "report.md").write_text(report, encoding="utf-8")
    if figures:
        import validation_figures as vf

        vf.plot_tree(tree, data, out / "decision_tree.png")
        if len(rules_table):
            for source, part in rules_table.groupby("source", sort=False):
                vf.plot_rule_lifts(part, out / lift_figure_name(source), source)
    return {"rules": rules_table, "leaves": leaf_table, "tree": tree, "out": out}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate candidate rules (task D).")
    parser.add_argument("--data", choices=sorted(rt.DATASETS), default="full")
    parser.add_argument("--rules", nargs="+", help="rule CSV files (default: every rules/*.csv)")
    parser.add_argument("--out", help="output folder (default: results/validation/<data>)")
    parser.add_argument("--no-figures", action="store_true", help="skip the PNG figures")
    parser.add_argument("--check-only", action="store_true",
                        help="only check the rule files' format and labels; compute and write nothing")
    args = parser.parse_args(argv)
    try:
        if args.check_only:
            rules = check_rule_files(args.data, args.rules)
            files = rule_files(args.rules)
            print(f"{len(rules)} rule{'s' if len(rules) != 1 else ''} in "
                  f"{', '.join(shown(p) for p in files)} match the {args.data} extract. "
                  "Nothing was computed or written.")
            return 0
        result = run(args.data, args.rules, args.out, figures=not args.no_figures)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    table = result["rules"]
    if len(table):
        columns = ["rule_id", "direction", "antecedent", "holdout_lift", "verdict"]
        print(table[columns].round(2).to_string(index=False))
    print(f"\nWrote {shown(result['out'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
