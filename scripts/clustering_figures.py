"""Slide-ready figure for task E clustering, labelled in Traditional Chinese."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from validation_figures import AXIS, GRID, INK, INK_2, use_cjk_font  # noqa: E402

SURVEY_ZH = {"fair_1974": "1974 Redbook(已婚女性)", "aer_1969": "1969 Psychology Today(已婚男女)"}
FEATURE_ZH = {
    "age_group": "年齡", "years_married_group": "婚齡", "children_count_group": "小孩",
    "has_children": "小孩", "marriage_quality": "婚姻品質", "marriage_happiness": "婚姻快樂",
    "religiousness": "宗教虔誠",
}
LABEL_ZH = {
    # age
    "under_20": "20歲以下", "20_24": "20-24歲", "25_29": "25-29歲", "30_34": "30-34歲",
    "35_39": "35-39歲", "40_44": "40-44歲", "45_49": "45-49歲", "50_54": "50-54歲",
    "55_plus": "55歲以上", "40_plus": "40歲以上",
    # years married
    "under_1_year": "未滿1年", "1_4_years": "1-4年", "5_7_years": "5-7年", "8_10_years": "8-10年",
    "over_10_years_oldest_child_under_12": "10年以上", "over_10_years_oldest_child_12_17": "10年以上",
    "over_10_years_oldest_child_18_plus": "10年以上(子女成年)", "up_to_3_months": "3個月內",
    "4_6_months": "4-6個月", "6_12_months": "半年-1年", "1_2_years": "1-2年", "3_5_years": "3-5年",
    "6_8_years": "6-8年", "9_11_years": "9-11年", "12_plus_years": "12年以上",
    # children
    "none": "無小孩", "one": "1個小孩", "two": "2個小孩", "three": "3個小孩", "four": "4個小孩",
    "five_plus": "5個以上小孩", "yes": "有小孩", "no": "無小孩",
}
COLOR_LOW, COLOR_HIGH, BASE = "#257de0", "#d33b3c", "#666666"


def cluster_name(profile, cluster: int) -> str:
    """Life-stage name from the cluster centre: age, years married, children."""
    part = profile[profile["cluster"] == cluster].set_index("feature")["mode"]
    pieces = []
    for feature in ("age_group", "years_married_group", "children_count_group", "has_children"):
        if feature in part.index:
            label = part[feature]
            text = LABEL_ZH.get(label, label)
            if feature == "years_married_group":
                text = f"婚齡{text}"
            pieces.append(text)
    return "、".join(pieces)


def cluster_figure(result: dict, path: Path) -> None:
    use_cjk_font()
    rates = result["rates"]
    base = result["test"]["base_rate"]
    names = [f"第{c}群:{cluster_name(result['profile'], c)}\n({n:,}人,{share:.0%})"
             for c, n, share in zip(rates["cluster"], rates["n"], rates["share"])]
    y = np.arange(len(rates))[::-1]
    colors = [COLOR_HIGH if r > base else COLOR_LOW for r in rates["affair_rate"]]
    fig, ax = plt.subplots(figsize=(9, 0.9 * len(rates) + 1.6))
    ax.barh(y, rates["affair_rate"], color=colors, alpha=0.85, height=0.55)
    ax.errorbar(rates["affair_rate"], y,
                xerr=[rates["affair_rate"] - rates["rate_low"], rates["rate_high"] - rates["affair_rate"]],
                fmt="none", ecolor=INK, elinewidth=1, capsize=3)
    for yy, rate, high in zip(y, rates["affair_rate"], rates["rate_high"]):
        ax.text(high + 0.008, yy, f"{rate:.1%}", va="center", fontsize=10, color=INK)
    ax.axvline(base, color=BASE, linestyle="--", linewidth=1)
    ax.set_ylim(-0.75, len(rates) - 0.5)
    ax.text(base, -0.7, f" 整體 {base:.1%}", color=BASE, fontsize=9, va="bottom")
    ax.set_yticks(y, names, fontsize=9.5, color=INK)
    ax.set_xlim(0, max(rates["rate_high"]) * 1.25)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("外遇比例(誤差線為 95% 信賴區間)", fontsize=9, color=INK_2)
    p = result["test"]["p_value"]
    ax.set_title(f"{SURVEY_ZH.get(result['survey'], result['survey'])}:K-Modes 分出 {result['k']} 種婚姻型態"
                 f"\n分群時沒有使用外遇資料;卡方檢定 p = {p:.1g}", fontsize=11.5, color=INK, loc="left")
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
