"""Task E: how robust are the hand-over rules? (discovery split only)

Four checks on every rule in ``rules/E_by_sex.csv``, all on the GSS discovery
split of currently married respondents, so task D's holdout stays untouched:

1. Bootstrap: resample each sex with replacement (``--n-boot`` times) and
   rerun the whole mining and selection. ``boot_pass`` is the share of
   resamples in which the rule meets every per-rule criterion (FDR q, lift,
   productive, readable, length); ``boot_selected`` the share in which it is
   also picked for the hand-over list (stricter: it competes for a few slots).
2. Settings grid: rerun on the original data with min_count in (50, 100, 150)
   and min_lift in (1.15, 1.2, 1.3). ``grid_pass`` counts the 9 settings under
   which the rule meets the criteria.
3. Survey weights: GSS ``weight``-weighted affair rate of the rule divided by
   the weighted rate of its population.
4. Era: lift within each era (1990s, 2000s, 2010s+), against that era's own
   population rate.

Grade: **A** = bootstrap pass >= 70%, weighted lift on the claimed side of 1,
same direction in every era; **B** = bootstrap pass >= 40% and the weighted
lift on the claimed side; **C** = otherwise.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mine_rules_by_sex as mr  # noqa: E402
import rule_tools as rt  # noqa: E402

ROOT = rt.ROOT
OUT_DIR = Path("results/robustness")
ERAS = ("1990年代", "2000年代", "2010年後")
GRID = [(c, l) for c in (50, 100, 150) for l in (1.15, 1.2, 1.3)]
DEFAULTS = dict(n_boot=100, seed=2026)


def load_population(root: Path = ROOT) -> pd.DataFrame:
    data = mr.load_discovery(root)
    return data[rt.condition_mask(data, (mr.MARRIED,))].reset_index(drop=True)


def load_handover(root: Path = ROOT) -> pd.DataFrame:
    rules = pd.read_csv(root / mr.RULE_FILE, dtype=str, keep_default_na=False)
    rules["sex"] = rules["population"].str.extract(r"sex=(男|女)")[0]
    rules["kind"] = rules["note"].str.extract(r"^\[(\w+)\]")[0]
    return rules[["rule_id", "kind", "sex", "direction", "antecedent"]]


def _key_sets(mined: dict, params: dict) -> tuple[set, set]:
    cand = mined["candidates"]
    ok = mr.passes_filters(cand, params)
    passed = set(zip(cand.loc[ok, "sex"], cand.loc[ok, "antecedent"], cand.loc[ok, "direction"]))
    sel = mined["selected"]
    selected = set(zip(sel["sex"], sel["antecedent"], sel["direction"]))
    return passed, selected


def bootstrap(data: pd.DataFrame, rules: pd.DataFrame, n_boot: int, seed: int) -> pd.DataFrame:
    params = dict(mr.DEFAULTS)
    keys = list(zip(rules["sex"], rules["antecedent"], rules["direction"]))
    passed_count = dict.fromkeys(keys, 0)
    selected_count = dict.fromkeys(keys, 0)
    rng = np.random.default_rng(seed)
    groups = {sex: np.flatnonzero(data["sex"].to_numpy() == sex) for sex in mr.SEXES}
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(g, size=len(g), replace=True) for g in groups.values()])
        mined = mr.mine_all(data.iloc[idx].reset_index(drop=True), params)
        passed, selected = _key_sets(mined, params)
        for key in keys:
            passed_count[key] += key in passed
            selected_count[key] += key in selected
    return pd.DataFrame(dict(
        rule_id=rules["rule_id"],
        boot_pass=[passed_count[k] / n_boot for k in keys],
        boot_selected=[selected_count[k] / n_boot for k in keys],
    ))


def settings_grid(data: pd.DataFrame, rules: pd.DataFrame) -> pd.DataFrame:
    keys = list(zip(rules["sex"], rules["antecedent"], rules["direction"]))
    hits = {k: 0 for k in keys}
    sel_hits = {k: 0 for k in keys}
    for min_count, min_lift in GRID:
        params = {**mr.DEFAULTS, "min_count": min_count, "min_lift": min_lift}
        passed, selected = _key_sets(mr.mine_all(data, params), params)
        for key in keys:
            hits[key] += key in passed
            sel_hits[key] += key in selected
    return pd.DataFrame(dict(rule_id=rules["rule_id"],
                             grid_pass=[hits[k] for k in keys],
                             grid_selected=[sel_hits[k] for k in keys]))


def _weighted_rate(frame: pd.DataFrame) -> float:
    w = frame["weight"].to_numpy(dtype=float)
    return float((w * frame[rt.TARGET].to_numpy()).sum() / w.sum())


def weighted_and_era(data: pd.DataFrame, rules: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rule in rules.itertuples():
        pop = data[data["sex"] == rule.sex]
        cover = rt.condition_mask(pop, rt.parse_conditions(rule.antecedent))
        row = dict(rule_id=rule.rule_id,
                   lift=pop.loc[cover, rt.TARGET].mean() / pop[rt.TARGET].mean(),
                   weighted_lift=_weighted_rate(pop[cover]) / _weighted_rate(pop))
        for i, era in enumerate(ERAS, start=1):
            part = pop[pop["era"] == era]
            c = rt.condition_mask(part, rt.parse_conditions(rule.antecedent))
            n = int(c.sum())
            row[f"era{i}_n"] = n
            row[f"era{i}_lift"] = (part.loc[c, rt.TARGET].mean() / part[rt.TARGET].mean()) if n else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def grade(table: pd.DataFrame) -> pd.Series:
    risk = table["direction"] == "risk"
    claimed_side = np.where(risk, table["weighted_lift"] > 1, table["weighted_lift"] < 1)
    era_cols = [f"era{i}_lift" for i in range(1, len(ERAS) + 1)]
    eras = table[era_cols].to_numpy()
    era_same = np.where(risk.to_numpy()[:, None], eras > 1, eras < 1).all(axis=1)
    a = (table["boot_pass"] >= 0.7) & claimed_side & era_same
    b = (table["boot_pass"] >= 0.4) & claimed_side
    return pd.Series(np.where(a, "A", np.where(b, "B", "C")), index=table.index)


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def write_report(table: pd.DataFrame, path: Path, params: dict) -> None:
    counts = table["grade"].value_counts().reindex(["A", "B", "C"], fill_value=0)
    lines = [
        "# Robustness of the hand-over rules (task E)",
        "",
        "Generated by `python scripts/rule_robustness.py`; do not edit by hand. "
        "Method: [docs/robustness.md](../../docs/robustness.md). "
        "Discovery split, currently married respondents only; the holdout is not read.",
        "",
        f"Grades: **A** {counts['A']}, **B** {counts['B']}, **C** {counts['C']} of {len(table)} rules. "
        "A = passes in at least 70% of bootstrap resamples, survey-weighted lift on the claimed side of 1, "
        "same direction in all three eras; B = at least 40% and weighted lift on the claimed side; C = otherwise.",
        "",
        f"| ID | Kind | Conditions | Lift | Bootstrap pass / picked ({params['n_boot']}) | Settings passed (of {len(GRID)}) "
        "| Weighted lift | Lift 1990s / 2000s / 2010s+ (n) | Grade |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in table.itertuples():
        eras = " / ".join(f"{getattr(r, f'era{i}_lift'):.2f} ({getattr(r, f'era{i}_n')})"
                          for i in range(1, len(ERAS) + 1))
        lines.append(f"| {r.rule_id} | {r.kind} | {r.antecedent} | {r.lift:.2f} | "
                     f"{_pct(r.boot_pass)} / {_pct(r.boot_selected)} | {r.grid_pass} | "
                     f"{r.weighted_lift:.2f} | {eras} | **{r.grade}** |")
    lines += ["", "![Rule robustness](rule_robustness.png)", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def figure(table: pd.DataFrame, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from rules_by_sex_figures import KIND_ZH, short_label
    from validation_figures import INK, INK_2, use_cjk_font

    use_cjk_font()
    colors = {"A": "#2e8b57", "B": "#e0a526", "C": "#c0c0c0"}
    t = table.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.36 * len(t) + 1.6))
    y = np.arange(len(t))
    ax.barh(y, t["boot_pass"], color=[colors[g] for g in t["grade"]], height=0.6)
    for yy, (p, g) in enumerate(zip(t["boot_pass"], t["grade"])):
        ax.text(p + 0.01, yy, f"{p:.0%}  {g}", va="center", fontsize=8.5, color=INK)
    sex_zh = {"男": "男", "女": "女"}
    ax.set_yticks(y, [f"{sex_zh[s]}・[{KIND_ZH.get(k, k)}] {short_label(a)}"
                      for s, k, a in zip(t["sex"], t["kind"], t["antecedent"])], fontsize=8, color=INK)
    ax.axvline(0.7, color=INK_2, linestyle="--", linewidth=1)
    ax.axvline(0.4, color=INK_2, linestyle=":", linewidth=1)
    ax.set_xlim(0, 1.12)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Bootstrap 重抽樣中仍通過篩選的比例(綠 A、黃 B、灰 C)", fontsize=9, color=INK_2)
    ax.set_title("19 條規則換一批樣本還在嗎?(僅 discovery 資料)", fontsize=12, color=INK, loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def run(root: Path = ROOT, out_dir: Path | None = None, params: dict | None = None,
        figures: bool = True) -> pd.DataFrame:
    params = {**DEFAULTS, **(params or {})}
    out = root / (out_dir or OUT_DIR)
    out.mkdir(parents=True, exist_ok=True)
    data = load_population(root)
    rules = load_handover(root)
    table = (rules.merge(bootstrap(data, rules, params["n_boot"], params["seed"]), on="rule_id")
                  .merge(settings_grid(data, rules), on="rule_id")
                  .merge(weighted_and_era(data, rules), on="rule_id"))
    table["grade"] = grade(table)
    table.to_csv(out / "rule_robustness.csv", index=False, float_format="%.6g")
    write_report(table, out / "report.md", params)
    if figures:
        figure(table, out / "rule_robustness.png")
    return table


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--n-boot", type=int, default=DEFAULTS["n_boot"])
    parser.add_argument("--seed", type=int, default=DEFAULTS["seed"])
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    table = run(params=dict(n_boot=args.n_boot, seed=args.seed), figures=not args.no_figures)
    print(table["grade"].value_counts().reindex(["A", "B", "C"], fill_value=0).to_dict())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
