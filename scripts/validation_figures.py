"""Slide-ready figures for task D, labelled in Traditional Chinese."""

from __future__ import annotations

import logging
import unicodedata
import warnings

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.cm import ScalarMappable  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from matplotlib.ticker import NullLocator  # noqa: E402

import decision_tree as dt  # noqa: E402
import rule_tools as rt  # noqa: E402

# First installed font wins: Linux, Windows, macOS.
CJK_FONTS = [
    "Noto Sans CJK TC", "Noto Sans TC", "Microsoft JhengHei", "PingFang TC",
    "Heiti TC", "WenQuanYi Zen Hei", "Arial Unicode MS",
]
INK, INK_2 = "#191919", "#666666"
GRID, AXIS, SURFACE, NODE = "#e7e7e7", "#c2c2c2", "#ffffff", "#f4f4f4"
# Categorical slots 1-3 of the reference palette (validated for colour-vision deficiency).
HOLDOUT, NEVER_DIVORCED, WEIGHTED, ALL_DATA = "#257de0", "#f47230", "#00b894", "#9c9c9c"
# Diverging blue <-> red with a grey midpoint at the overall affair rate;
# the two arms are matched in OKLab lightness.
RISK_MAP = LinearSegmentedColormap.from_list(
    "risk", ["#1757ac", "#257de0", "#84b9f3", "#efefef", "#f19b97", "#d33b3c", "#a82a2b"]
)
COLUMN_ZH = {
    "sex": "性別", "era": "調查年代", "age_group": "年齡層", "cohort_group": "出生世代",
    "race": "種族", "education_3": "教育程度", "religion": "宗教", "ever_divorced": "曾離婚",
    "marital_now": "目前婚姻狀態", "marriage_happiness": "婚姻快樂程度",
    "life_happiness": "生活快樂程度", "has_children": "有無小孩", "children_3": "小孩數",
    "religiosity_3": "上教堂頻率", "work_status": "工作狀態", "income_3": "收入",
    "prestige_3": "職業聲望", "attitude": "對外遇的看法", "same_religion": "與配偶同宗教",
    "spouse_edu_gap": "與配偶的教育差距",
}
VERDICT_ZH = {
    "robust": "穩健", "supported": "大致成立", "mixed": "有疑慮",
    "not replicated": "不成立", "insufficient": "樣本不足",
}
SOURCE_ZH = {"C": "Task C 整體規則", "E": "Task E 男女分開的規則", "proposal": "提案假設"}


def use_cjk_font() -> None:
    # Fonts without a bold face (e.g. WenQuanYi) otherwise log a warning per label.
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    installed = {font.name for font in font_manager.fontManager.ttflist}
    chosen = [name for name in CJK_FONTS if name in installed]
    if not chosen:
        warnings.warn("No Traditional Chinese font found; labels may not render.", stacklevel=2)
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": chosen + ["DejaVu Sans"],
        "axes.unicode_minus": False,
        "text.color": INK,
        "axes.labelcolor": INK_2,
        "xtick.color": INK_2,
        "ytick.color": INK,
    })


def _label(value: str) -> str:
    return "無資料" if value == rt.MISSING else value


def conditions_zh(text: str, joiner: str = " ＋ ") -> str:
    return joiner.join(
        f"{COLUMN_ZH.get(c.column, c.column)}：{'/'.join(_label(v) for v in c.values)}"
        for c in rt.parse_conditions(text)
    )


def _em(text: str) -> float:
    """Approximate label width in em: wide (CJK) characters 1, others about half."""
    return sum(1.0 if unicodedata.east_asian_width(ch) in "WF" else 0.55 for ch in text)


def rule_label(rule_id: str, antecedent: str, population: str = "", max_em: float = 30) -> str:
    """Y-axis label: the conditions, wrapped to fit the left margin, then the population."""
    lines = [f"{rule_id}  "]
    for i, part in enumerate(conditions_zh(antecedent, "\n").splitlines()):
        if i and _em(lines[-1] + " ＋ " + part) > max_em:
            lines[-1] += " ＋"
            lines.append(part)
        else:
            lines[-1] += (" ＋ " if i else "") + part
    if population:
        lines.append(f"（僅限 {conditions_zh(population, '、')}）")
    return "\n".join(lines)


def _text_on(fill) -> str:
    """White label unless it would fall below 4:1 contrast on the fill; then dark ink."""
    channel = np.asarray(fill[:3], dtype=float)
    linear = np.where(channel <= 0.04045, channel / 12.92, ((channel + 0.055) / 1.055) ** 2.4)
    luminance = float(linear @ [0.2126, 0.7152, 0.0722])
    return SURFACE if 1.05 / (luminance + 0.05) >= 4.0 else INK


def _layout(tree) -> dict[int, tuple[float, int]]:
    """Leaves sit one unit apart in left-to-right order; parents centre over children."""
    positions, next_x = {}, [0]

    def place(node, depth):
        left, right = tree.children_left[node], tree.children_right[node]
        if left == right:
            positions[node] = (float(next_x[0]), depth)
            next_x[0] += 1
            return
        place(left, depth + 1)
        place(right, depth + 1)
        positions[node] = ((positions[left][0] + positions[right][0]) / 2, depth)

    place(0, 0)
    return positions


def plot_tree(result: dt.TreeResult, data: pd.DataFrame, path) -> None:
    """Draw the tree with Chinese questions; leaves coloured by affair rate."""
    use_cjk_font()
    tree, stats = result.model.tree_, result.node_stats
    positions = _layout(tree)
    leaves = [node for node in positions if tree.children_left[node] == tree.children_right[node]]
    max_depth = max(depth for _, depth in positions.values())
    discovery = data["split"] == "discovery"
    base = data.loc[discovery, rt.TARGET].mean()
    norm = TwoSlopeNorm(vmin=0, vcenter=base, vmax=max(0.5, stats["discovery_rate"].max()))
    level, leaf_w, leaf_h, node_w, node_h = 1.35, 0.88, 0.66, 1.72, 0.58
    top_in, tree_in, bottom_in = 1.3, 1.5 * (max_depth + 1), 1.0
    height = top_in + tree_in + bottom_in

    fig = plt.figure(figsize=(max(12, 1.3 * len(leaves)), height), dpi=200)
    ax = fig.add_axes([0.01, bottom_in / height, 0.98, tree_in / height])
    ax.set_xlim(-0.6, len(leaves) - 0.4)
    ax.set_ylim(-max_depth * level - 0.62, 0.42)
    ax.axis("off")

    for node, (x, depth) in positions.items():
        left, right = tree.children_left[node], tree.children_right[node]
        if left == right:
            continue
        y = -depth * level
        for child, answer in ((left, "否"), (right, "是")):
            cx, cdepth = positions[child]
            start, end = y - node_h / 2, -cdepth * level + (leaf_h if child in leaves else node_h) / 2
            ax.plot([x, cx], [start, end], color=AXIS, lw=1.2, zorder=1)
            ax.text(x + 0.45 * (cx - x), start + 0.45 * (end - start), answer, ha="center",
                    va="center", fontsize=9, color=INK_2, zorder=3,
                    bbox={"boxstyle": "round,pad=0.15", "fc": SURFACE, "ec": "none"})

    for node, (x, depth) in positions.items():
        y = -depth * level
        row = stats.loc[node]
        if node in leaves:
            fill = RISK_MAP(norm(row["discovery_rate"]))
            ink = _text_on(fill)
            ax.add_patch(FancyBboxPatch((x - leaf_w / 2, y - leaf_h / 2), leaf_w, leaf_h,
                                        boxstyle="round,pad=0,rounding_size=0.06", fc=fill,
                                        ec="none", zorder=2))
            ax.text(x, y + 0.11, f"{row['discovery_rate']:.0%} / {row['holdout_rate']:.0%}",
                    ha="center", va="center", fontsize=10.5, weight="bold", color=ink, zorder=3)
            ax.text(x, y - 0.15, f"n {int(row['discovery_n']):,} / {int(row['holdout_n']):,}",
                    ha="center", va="center", fontsize=7.5, color=ink, zorder=3)
            ax.text(x, y - leaf_h / 2 - 0.13, result.leaf_ids.get(node, ""), ha="center", va="center",
                    fontsize=8.5, color=INK_2)
            continue
        column, label = result.feature_names[tree.feature[node]].split("=", 1)
        ax.add_patch(FancyBboxPatch((x - node_w / 2, y - node_h / 2), node_w, node_h,
                                    boxstyle="round,pad=0,rounding_size=0.06", fc=NODE,
                                    ec="none", zorder=2))
        ax.text(x, y + 0.1, f"{COLUMN_ZH.get(column, column)} = {_label(label)}？",
                ha="center", va="center", fontsize=10, color=INK, zorder=3)
        ax.text(x, y - 0.14, f"外遇率 {row['discovery_rate']:.0%} · n {int(row['discovery_n']):,}",
                ha="center", va="center", fontsize=8, color=INK_2, zorder=3)

    fig.text(0.012, 1 - 0.3 / height, "決策樹：哪些條件組合的外遇率最高？", fontsize=17,
             weight="bold", ha="left", va="top")
    fig.text(0.012, 1 - 0.75 / height,
             f"用探索組 {int(discovery.sum()):,} 人訓練（深度 {result.depth}，每個葉節點至少 "
             f"{dt.MIN_SAMPLES_LEAF} 人），再用沒參與訓練的驗證組 {int((~discovery).sum()):,} 人檢查；"
             f"驗證組 AUC = {result.holdout_auc:.2f}",
             fontsize=10.5, color=INK_2, ha="left", va="top")
    fig.text(0.012, 0.45 / height,
             "葉節點：探索組外遇率 / 驗證組外遇率（n = 人數）。兩個數字接近，代表換一批人結果仍成立。\n"
             "「否」走左邊、「是」走右邊；「無資料」是該題沒有回答或沒有被問到。",
             fontsize=9.5, color=INK_2, ha="left", va="center", linespacing=1.6)
    bar = fig.add_axes([0.62, 0.36 / height, 0.33, 0.2 / height])
    colorbar = fig.colorbar(ScalarMappable(norm=norm, cmap=RISK_MAP), cax=bar, orientation="horizontal")
    ticks = [0, 0.1, base, 0.3, 0.4, 0.5]
    colorbar.set_ticks(ticks)
    colorbar.set_ticklabels(["0%", "10%", f"平均 {base:.1%}", "30%", "40%", "50%"])
    colorbar.outline.set_visible(False)
    colorbar.ax.tick_params(labelsize=8.5, color=AXIS, length=3)
    colorbar.ax.set_title("葉節點顏色 = 探索組外遇率（藍低、紅高）", fontsize=9.5, color=INK_2, loc="left")
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)


DENSE_LIFT_TICKS = (0.25, 0.33, 0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 3, 4)
# At least 2x apart, so labels stay apart when a small rule's interval stretches the axis.
WIDE_LIFT_TICKS = (0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8)


def lift_ticks(low: float, high: float) -> list[float]:
    """Log-axis ticks for lifts: dense near 1 unless the axis spans more than 20x."""
    pool = DENSE_LIFT_TICKS if high / low <= 20 else WIDE_LIFT_TICKS
    return [t for t in pool if low <= t <= high]


def plot_rule_lifts(table: pd.DataFrame, path, source: str | None = None) -> None:
    """Dot plot of each rule's lift under every check, with the verdict on the right."""
    use_cjk_font()
    rows = table.reset_index(drop=True).fillna({"population": ""})
    count = len(rows)
    top_in, row_in, bottom_in = 1.75, 0.68, 0.75
    height = top_in + row_in * count + bottom_in
    fig, ax = plt.subplots(figsize=(12.5, height), dpi=200)
    fig.subplots_adjust(left=0.36, right=0.88, top=1 - top_in / height, bottom=bottom_in / height)
    lifts = rows[["all_lift", "holdout_lift_low", "holdout_lift_high", "never_divorced_lift",
                  "weighted_lift"]].to_numpy(dtype=float)
    finite = lifts[np.isfinite(lifts) & (lifts > 0)]
    low, high = min(finite.min(), 0.8) / 1.12, max(finite.max(), 1.25) * 1.12

    # (column, vertical offset, marker, colour, size, legend label)
    series = [
        ("all_lift", 0.27, "|", ALL_DATA, 13, "全部資料"),
        ("holdout_lift", 0.09, "o", HOLDOUT, 8, "驗證組：換一批人（線 = 95% 信賴區間）"),
        ("never_divorced_lift", -0.09, "s", NEVER_DIVORCED, 7, "只看沒離過婚的人"),
        ("weighted_lift", -0.27, "D", WEIGHTED, 6.5, "加權外遇率"),
    ]

    def marker_style(marker, color):
        return {"mec": color, "mew": 2} if marker == "|" else {"mec": SURFACE, "mew": 1.2}

    for index, row in rows.iterrows():
        y = count - 1 - index
        if index:
            ax.axhline(y + 0.5, color=GRID, lw=0.8, zorder=1)
        ax.plot([row["holdout_lift_low"], row["holdout_lift_high"]], [y + 0.09] * 2,
                color=HOLDOUT, lw=1.6, solid_capstyle="round", zorder=2)
        for column, offset, marker, color, size, _ in series:
            value = row[column]
            if pd.notna(value) and value > 0:
                ax.plot(value, y + offset, marker=marker, color=color, ms=size, zorder=3,
                        **marker_style(marker, color))
        ax.text(1.015, y, VERDICT_ZH.get(row["verdict"], row["verdict"]),
                transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=11,
                weight="bold", color=INK)

    ax.axvline(1, color=AXIS, lw=1.2, zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(low, high)
    ticks = lift_ticks(low, high)
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylim(-0.5, count - 0.5)
    ax.set_yticks(range(count),
                  [rule_label(r["rule_id"], r["antecedent"], r["population"])
                   for _, r in rows.iloc[::-1].iterrows()],
                  fontsize=10)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", color=AXIS, labelsize=9.5)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.set_xlabel("Lift = 該組外遇率 ÷ 同一群人的整體外遇率（對數刻度）", fontsize=10)
    ax.text(1, count - 0.5, "← 外遇率較低（保護）  ", ha="right", va="bottom", fontsize=9.5,
            color=INK_2)
    ax.text(1, count - 0.5, "  外遇率較高（風險）→", ha="left", va="bottom", fontsize=9.5,
            color=INK_2)
    ax.text(1.015, count - 0.5, "判定", transform=ax.get_yaxis_transform(), ha="left",
            va="bottom", fontsize=9.5, color=INK_2)

    title = "候選規則換個方式檢查後還成立嗎？"
    if source:
        title += f"（{SOURCE_ZH.get(source, source)}）"
    fig.text(0.012, 1 - 0.22 / height, title, fontsize=15,
             weight="bold", ha="left", va="top")
    fig.text(0.012, 1 - 0.62 / height,
             "穩健 = 每項檢查都通過；大致成立 = 方向都對，但有檢查不顯著；"
             "有疑慮 = 有檢查方向相反；不成立 = 換一批人後方向就不對",
             fontsize=9.5, color=INK_2, ha="left", va="top")
    handles = [Line2D([], [], marker=m, color=c, ls="none", ms=size, label=label,
                      **marker_style(m, c)) for _, _, m, c, size, label in series]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 0.95 / height),
               ncol=4, frameon=False, fontsize=9.5, handletextpad=0.4, columnspacing=1.6)
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)
