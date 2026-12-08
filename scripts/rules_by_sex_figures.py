"""Slide-ready figures for task E (rules by sex), labelled in Traditional Chinese."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import NullFormatter  # noqa: E402

from validation_figures import AXIS, COLUMN_ZH, GRID, INK, INK_2, use_cjk_font  # noqa: E402

MEN, WOMEN = "#257de0", "#f47230"
RISK, PROTECTIVE = "#d33b3c", "#257de0"
KIND_ZH = {"strongest": "最強", "synergy": "1+1>2", "sex_specific": "男女不同"}


def short_label(antecedent: str) -> str:
    """``marriage_happiness=很快樂 & age_group=29歲以下`` -> ``婚姻快樂程度:很快樂 + 年齡層:29歲以下``."""
    parts = []
    for condition in antecedent.split(" & "):
        column, _, value = condition.partition("=")
        parts.append(f"{COLUMN_ZH.get(column, column)}:{value}")
    return " + ".join(parts)


def _style(ax) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK_2, labelsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def selected_rules_figure(selected: pd.DataFrame, path: Path, summary: dict) -> None:
    use_cjk_font()
    panels = [("男", "已婚男性"), ("女", "已婚女性")]
    rows = max(len(selected[selected["sex"] == s]) for s, _ in panels) or 1
    fig, axes = plt.subplots(1, 2, figsize=(13, 0.42 * rows + 1.6), sharex=True)
    for ax, (sex, title) in zip(axes, panels):
        part = selected[selected["sex"] == sex].iloc[::-1]
        y = np.arange(len(part))
        floor = 0.055  # lift 0 cannot sit on a log axis; drawn at the left edge
        low = (part["rate_low"] / part["base_rate"]).clip(lower=floor)
        high = (part["rate_high"] / part["base_rate"]).clip(lower=floor)
        lift = part["lift"].clip(lower=floor)
        colors = [RISK if d == "risk" else PROTECTIVE for d in part["direction"]]
        ax.hlines(y, low, high, color=colors, linewidth=2, alpha=0.45)
        ax.scatter(lift, y, color=colors, s=36, zorder=3)
        ax.axvline(1, color=INK_2, linewidth=1, linestyle="--")
        ax.set_yticks(y, [f"[{KIND_ZH.get(k, k)}] {short_label(a)}"
                          for k, a in zip(part["kind"], part["antecedent"])], fontsize=8.5, color=INK)
        ax.set_xscale("log")
        ax.set_xlim(0.05, 4)
        ax.set_xticks([0.1, 0.25, 0.5, 1, 2, 4], ["0.1", "0.25", "0.5", "1", "2", "4"])
        ax.xaxis.set_minor_formatter(NullFormatter())
        base = summary["base_rate"][sex]
        ax.set_title(f"{title}(整體外遇率 {base:.1%})", fontsize=11, color=INK, loc="left")
        ax.set_xlabel("Lift(相對於同性別已婚者;線段為 95% 信賴區間)", fontsize=9, color=INK_2)
        _style(ax)
    fig.suptitle("男女分開挖出的風險與保護條件組合(僅 discovery 資料;[最強] [1+1>2] [男女不同])", fontsize=13, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def contrast_figure(contrasts: pd.DataFrame, path: Path, alpha: float) -> None:
    use_cjk_font()
    single = contrasts[contrasts["length"] == 1].copy()
    fig, ax = plt.subplots(figsize=(7.5, 7))
    sig = single["q_single"] < alpha
    lim = (0.4, 3.0)
    ax.plot(lim, lim, color=INK_2, linewidth=1, linestyle="--", zorder=1)
    ax.axhline(1, color=GRID, linewidth=1, zorder=0)
    ax.axvline(1, color=GRID, linewidth=1, zorder=0)
    ax.scatter(single.loc[~sig, "rate_ratio_women"], single.loc[~sig, "rate_ratio_men"],
               s=26, color="#9c9c9c", zorder=2, label="男女差異不顯著")
    ax.scatter(single.loc[sig, "rate_ratio_women"], single.loc[sig, "rate_ratio_men"],
               s=60, color=WOMEN, edgecolor=INK, linewidth=0.6, zorder=3,
               label=f"男女差異顯著(FDR q < {alpha})")
    strongest = single.loc[sig | (single["p_value"].rank() <= 4)
                           | (np.abs(np.log(single["rate_ratio_men"])) > math.log(1.8))]
    for row in strongest.itertuples():
        right = row.rate_ratio_women > 1.8
        ax.annotate(short_label(row.antecedent), (row.rate_ratio_women, row.rate_ratio_men),
                    xytext=(-5 if right else 5, 4), textcoords="offset points", fontsize=8,
                    color=INK, ha="right" if right else "left")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ticks = [0.5, 0.75, 1, 1.5, 2, 3]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.set_yticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("女性:符合 / 不符合 的外遇率比", fontsize=10, color=INK_2)
    ax.set_ylabel("男性:符合 / 不符合 的外遇率比", fontsize=10, color=INK_2)
    ax.set_title("同一個條件,對男女的影響一樣嗎?\n點落在虛線上 = 影響相同", fontsize=12, color=INK, loc="left")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    _style(ax)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def make_figures(selected: pd.DataFrame, contrasts: pd.DataFrame, out_dir: Path, summary: dict) -> None:
    selected_rules_figure(selected, out_dir / "selected_rules.png", summary)
    contrast_figure(contrasts, out_dir / "sex_contrast.png", summary["params"]["alpha"])
