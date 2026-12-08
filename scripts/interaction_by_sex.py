"""Task E: does the effect of one condition depend on another? (interaction check)

Each hypothesis in ``hypotheses/E_interactions.csv`` compares two groups of one
population (for example married men under 40 and married men aged 50+). In each
group, the rate ratio is the affair rate of ``exposure`` divided by that of
``reference`` (for example "pretty happy" / "very happy" marriages). The
hypothesis ``a_larger`` says the ratio is larger in ``group_a`` than in
``group_b``.

Test: z-test on the difference of log rate ratios (two-sided p-value), with
95% intervals for each ratio. A hypothesis is

- ``supported``: ratio of ratios in the claimed direction and p < 0.05;
- ``same direction, not significant``: in the claimed direction, p >= 0.05;
- ``not supported``: in the other direction.

Task E found the hypotheses on the discovery split and runs this script there
only (the default). Task D runs the same file on the holdout:

    python scripts/interaction_by_sex.py --split holdout

Outputs go to ``results/interactions/<split>/``.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402

ROOT = rt.ROOT
HYPOTHESES = Path("hypotheses/E_interactions.csv")
OUT_DIR = Path("results/interactions")
COLUMNS = ("hypothesis_id", "population", "exposure", "reference", "group_a", "group_b", "claim", "note")
ALPHA = 0.05


def load_hypotheses(path: Path) -> pd.DataFrame:
    table = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{path}: missing columns {missing}")
    if table["hypothesis_id"].duplicated().any():
        raise ValueError(f"{path}: duplicate hypothesis_id")
    bad = set(table["claim"]) - {"a_larger", "b_larger"}
    if bad:
        raise ValueError(f"{path}: claim must be a_larger or b_larger, got {sorted(bad)}")
    return table


def check_labels(table: pd.DataFrame, data: pd.DataFrame) -> None:
    for column in ("population", "exposure", "reference", "group_a", "group_b"):
        for text in table[column]:
            for condition in rt.parse_conditions(text):
                if condition.column not in data.columns:
                    raise ValueError(f"unknown column {condition.column!r} in {text!r}")
                known = set(data[condition.column].dropna().astype(str))
                unknown = [v for v in condition.values if v != rt.MISSING and v not in known]
                if unknown:
                    raise ValueError(f"unknown label(s) {unknown} for {condition.column!r}; "
                                     f"valid: {sorted(known)}")


def load_split(split: str, root: Path = ROOT) -> pd.DataFrame:
    data = rt.attach_split(rt.load_gss("full", root), rt.load_split(root))
    return data[data["split"] == split].reset_index(drop=True)


def ratio(exposed: pd.Series, reference: pd.Series) -> dict:
    """Rate ratio exposed/reference with its log-scale standard error and 95% interval."""
    n1, a1 = len(exposed), int(exposed.sum())
    n0, a0 = len(reference), int(reference.sum())
    out = dict(n_exposure=n1, rate_exposure=a1 / n1 if n1 else np.nan,
               n_reference=n0, rate_reference=a0 / n0 if n0 else np.nan)
    if min(a1, a0) == 0:
        out.update(rate_ratio=np.nan, log_se=np.nan, ratio_low=np.nan, ratio_high=np.nan)
        return out
    rr = (a1 / n1) / (a0 / n0)
    se = math.sqrt(1 / a1 - 1 / n1 + 1 / a0 - 1 / n0)
    out.update(rate_ratio=rr, log_se=se,
               ratio_low=math.exp(math.log(rr) - 1.96 * se), ratio_high=math.exp(math.log(rr) + 1.96 * se))
    return out


def evaluate(table: pd.DataFrame, data: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for h in table.itertuples():
        population = data[rt.condition_mask(data, rt.parse_conditions(h.population))]
        exposure, reference = rt.parse_conditions(h.exposure), rt.parse_conditions(h.reference)
        result = dict(hypothesis_id=h.hypothesis_id, population=h.population, exposure=h.exposure,
                      reference=h.reference, group_a=h.group_a, group_b=h.group_b, claim=h.claim)
        logs = {}
        for tag, group in (("a", h.group_a), ("b", h.group_b)):
            part = population[rt.condition_mask(population, rt.parse_conditions(group))]
            r = ratio(part.loc[rt.condition_mask(part, exposure), rt.TARGET],
                      part.loc[rt.condition_mask(part, reference), rt.TARGET])
            result.update({f"{k}_{tag}": v for k, v in r.items()})
            logs[tag] = (math.log(r["rate_ratio"]) if r["rate_ratio"] == r["rate_ratio"] else np.nan, r["log_se"])
        diff = logs["a"][0] - logs["b"][0]
        se = math.sqrt(logs["a"][1] ** 2 + logs["b"][1] ** 2)
        z = diff / se
        p = 2 * norm.sf(abs(z))
        claimed = diff > 0 if h.claim == "a_larger" else diff < 0
        result.update(ratio_of_ratios=math.exp(diff), z=z, p_value=p,
                      verdict=("supported" if claimed and p < ALPHA else
                               "same direction, not significant" if claimed else "not supported"))
        rows.append(result)
    return pd.DataFrame(rows)


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def _cell(text: str) -> str:
    """Escape '|' (alternatives in a condition) inside a Markdown table cell."""
    return text.replace("|", "\\|")


def write_report(results: pd.DataFrame, split: str, path: Path, hypotheses_file: Path) -> None:
    lines = [
        f"# Interaction checks, {split} split (task E hypotheses)",
        "",
        "Generated by `python scripts/interaction_by_sex.py"
        + ("" if split == "discovery" else f" --split {split}")
        + "`; do not edit by hand. Hypotheses: "
        f"[{hypotheses_file.as_posix()}](../../../{hypotheses_file.as_posix()}). "
        "Method: [docs/interactions.md](../../../docs/interactions.md).",
        "",
        "Rate ratio = affair rate with the exposure / with the reference, within one group. "
        "Ratio of ratios = group a / group b; the claim `a_larger` expects it above 1.",
        "",
        "| ID | Population | Exposure vs reference | Group a: ratio (95% CI) | Group b: ratio (95% CI) | Ratio of ratios | p | Verdict |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results.itertuples():
        lines.append(
            f"| {r.hypothesis_id} | {_cell(r.population)} | {_cell(r.exposure)} vs {_cell(r.reference)} | "
            f"{_cell(r.group_a)}: {r.rate_ratio_a:.2f} ({r.ratio_low_a:.2f}-{r.ratio_high_a:.2f}) | "
            f"{_cell(r.group_b)}: {r.rate_ratio_b:.2f} ({r.ratio_low_b:.2f}-{r.ratio_high_b:.2f}) | "
            f"{r.ratio_of_ratios:.2f} | {r.p_value:.2g} | **{r.verdict}** |")
    lines += ["", "Affair rates behind the ratios:", "",
              "| ID | Group | Exposure: n, rate | Reference: n, rate |", "| --- | --- | --- | --- |"]
    for r in results.itertuples():
        for tag, group in (("a", r.group_a), ("b", r.group_b)):
            lines.append(
                f"| {r.hypothesis_id} | {_cell(group)} | {getattr(r, 'n_exposure_' + tag):,}, "
                f"{_pct(getattr(r, 'rate_exposure_' + tag))} | {getattr(r, 'n_reference_' + tag):,}, "
                f"{_pct(getattr(r, 'rate_reference_' + tag))} |")
    lines += ["", "![Rate ratios by group](interaction.png)", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def figure(results: pd.DataFrame, split: str, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullFormatter

    from validation_figures import AXIS, GRID, INK, INK_2, use_cjk_font

    use_cjk_font()
    sex_zh = {"男": "已婚男性", "女": "已婚女性"}
    fig, ax = plt.subplots(figsize=(8, 1.3 * len(results) + 1.4))
    labels, positions, y = [], [], 0.0
    for r in results.itertuples():
        sex = rt.parse_conditions(r.population)[0].values[0]
        for tag, name, color in (("a", "40歲以下", "#d33b3c"), ("b", "50歲以上", "#257de0")):
            rr, lo, hi = (getattr(r, f"{k}_{tag}") for k in ("rate_ratio", "ratio_low", "ratio_high"))
            ax.hlines(y, lo, hi, color=color, linewidth=2.2, alpha=0.5)
            ax.scatter(rr, y, color=color, s=45, zorder=3)
            ax.text(hi * 1.04, y, f"{rr:.1f} 倍", va="center", fontsize=9, color=INK)
            labels.append(f"{sex_zh.get(sex, sex)}・{name}")
            positions.append(y)
            y += 1
        ax.text(0.98, y - 1.5, f"交互作用 p = {r.p_value:.2g}", transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=9, color=INK_2)
        y += 0.6
    ax.set_yticks(positions, labels, fontsize=10, color=INK)
    ax.invert_yaxis()
    ax.axvline(1, color=INK_2, linestyle="--", linewidth=1)
    ax.set_xscale("log")
    ticks = [0.5, 1, 2, 4, 8]
    ax.set_xlim(0.6, 10)
    ax.set_xticks([t for t in ticks if 0.6 <= t <= 10], [f"{t:g}" for t in ticks if 0.6 <= t <= 10])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("婚姻「還算快樂」÷「很快樂」的外遇率(線段為 95% 信賴區間)", fontsize=9, color=INK_2)
    split_zh = {"discovery": "discovery 資料", "holdout": "holdout 資料"}.get(split, split)
    ax.set_title(f"婚姻從「很快樂」降到「還算快樂」,年輕人受的影響比較大嗎?({split_zh})",
                 fontsize=11.5, color=INK, loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK_2)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def run(split: str = "discovery", root: Path = ROOT, hypotheses: Path = HYPOTHESES,
        out_dir: Path | None = None, figures: bool = True) -> pd.DataFrame:
    table = load_hypotheses(root / hypotheses)
    data = load_split(split, root)
    check_labels(table, data)
    results = evaluate(table, data)
    out = root / (out_dir or OUT_DIR / split)
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "interactions.csv", index=False, float_format="%.6g")
    write_report(results, split, out / "report.md", hypotheses)
    if figures:
        figure(results, split, out / "interaction.png")
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--split", choices=("discovery", "holdout"), default="discovery",
                        help="discovery (task E, default) or holdout (task D only)")
    parser.add_argument("--hypotheses", type=Path, default=HYPOTHESES)
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    results = run(args.split, hypotheses=args.hypotheses, figures=not args.no_figures)
    for r in results.itertuples():
        print(f"{r.hypothesis_id} ({args.split}): ratio a {r.rate_ratio_a:.2f}, ratio b {r.rate_ratio_b:.2f}, "
              f"p={r.p_value:.2g} -> {r.verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
