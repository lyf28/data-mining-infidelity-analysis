"""Slide figures for the final report, labelled in Traditional Chinese. Called by final_report.py."""

from __future__ import annotations

import math

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator, NullLocator  # noqa: E402

import external_figures as ef  # noqa: E402
import validation_figures as vf  # noqa: E402

MIN_N = 30
PCT = FuncFormatter(lambda value, _: f"{value:.0%}")
# Categorical slots 1-2 of the reference palette (validated for colour-vision deficiency).
SEX_STYLE = {"男": ("#257de0", "o", "男性"), "女": ("#f47230", "s", "女性")}
RISK_COLOR, PROTECTIVE_COLOR = "#d33b3c", "#1757ac"
PANEL_TITLES = {"marriage_happiness": "婚姻快樂程度（只問目前已婚者）", "ever_divorced": "是否曾離婚"}
SURVEY_GROUPS = [
    ("GSS 1991-2022", "GSS 1991–2022\n結過婚的美國成人"),
    ("1969 Psychology Today", "1969 年 Psychology Today\n已婚男女"),
    ("1974 Redbook", "1974 年 Redbook\n已婚女性"),
]
# The proposal's four hypotheses, in its order: claim ID, saying, our guess, verdict.
CLAIMS = [
    ("P2", "「滿意度低的人容易出軌」", "猜測：應該成立，而且是最強的影響因素", "成立"),
    ("Y1", "「結婚越久越容易出軌」", "猜測：不一定，可能要看婚姻滿意度", "大致成立"),
    ("P4", "「有小孩就不會出軌」", "猜測：可能只是結婚年數造成的假象", "不成立"),
    ("P5", "「有信仰的人比較忠誠」", "猜測：應該成立", "成立"),
]


def _title(fig, height: float, title: str, subtitle: str) -> None:
    fig.text(0.012, 1 - 0.22 / height, title, fontsize=15, weight="bold", ha="left", va="top",
             color=vf.INK)
    fig.text(0.012, 1 - 0.62 / height, subtitle, fontsize=9.5, color=vf.INK_2, ha="left", va="top",
             linespacing=1.5)


def _note(fig, height: float, text: str) -> None:
    fig.text(0.012, 0.15 / height, text, fontsize=8.5, color=vf.INK_2, ha="left", va="bottom",
             linespacing=1.5)


def _style(ax, grid: str = "x") -> None:
    ax.grid(axis=grid, color=vf.GRID, lw=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(vf.AXIS)
    ax.tick_params(axis="x", colors=vf.INK_2, labelsize=9.5, color=vf.AXIS)
    ax.tick_params(axis="y", length=0, labelcolor=vf.INK)


def _save(fig, path) -> None:
    fig.savefig(path, facecolor=vf.SURFACE)
    plt.close(fig)


def plot_survey_overview(table: pd.DataFrame, path) -> None:
    """Affair rate by survey and sex; the definitions differ, so compare within a survey only."""
    vf.use_cjk_font()
    height = 6.4
    fig, ax = plt.subplots(figsize=(11, height), dpi=200)
    fig.subplots_adjust(left=0.08, right=0.98, top=1 - 1.75 / height, bottom=1.35 / height)
    width = 0.34
    for i, (key, _) in enumerate(SURVEY_GROUPS):
        part = table[(table["survey"] == key) & (table["sex"] != "全部")]
        for row in part.itertuples():
            x = i if len(part) == 1 else i + (-1 if row.sex == "男" else 1) * (width / 2 + 0.015)
            ax.bar(x, row.rate, width=width, color=SEX_STYLE[row.sex][0], zorder=2)
            ax.plot([x, x], [row.rate_low, row.rate_high], color=vf.INK_2, lw=1.2, zorder=3)
            ax.text(x, row.rate_high + 0.015, f"{row.rate:.1%}\n{row.n:,} 人", ha="center", va="bottom",
                    fontsize=9.5, color=vf.INK, linespacing=1.3)
    ax.set_xticks(range(len(SURVEY_GROUPS)), [label for _, label in SURVEY_GROUPS], fontsize=10)
    ax.set_ylim(0, 0.45)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylabel("有外遇的比例", fontsize=10, color=vf.INK_2)
    _style(ax, grid="y")
    ax.tick_params(axis="x", length=0, colors=vf.INK)
    ax.tick_params(axis="y", colors=vf.INK_2)
    handles = [Patch(color=color, label=label) for color, _, label in SEX_STYLE.values()]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.0 / height), ncol=2,
               frameon=False, fontsize=10, handlelength=1.2, columnspacing=1.6)
    _title(fig, height, "三份問卷的外遇比例", "長條 = 有外遇的比例；黑線 = 95% 信賴區間")
    _note(fig, height,
          "三份問卷問法不同：GSS 的變數應是「婚後是否曾和配偶以外的人發生性關係」（一生；原始題目未經證實），"
          "1969 年問過去一年，1974 年問花在外遇上的時間。\n所以只能在同一份問卷內比較，"
          "不能說哪個年代或哪份問卷的外遇比較多。")
    _save(fig, path)


def plot_factors_by_sex(table: pd.DataFrame, columns: list[str], path) -> None:
    """Small multiples: affair rate per category, men and women, one panel per condition."""
    vf.use_cjk_font()
    categories = {c: table.loc[(table["column"] == c) & (table["sex"] == "全部"), "category"].tolist()
                  for c in columns}
    shown = table[table["column"].isin(columns) & table["sex"].isin(list(SEX_STYLE))]
    xmax = math.ceil(shown["rate_high"].max() * 10) / 10
    rows = [max(len(categories[c]) for c in columns[r:r + 3]) for r in range(0, len(columns), 3)]
    top_in, bottom_in, row_in, gap_in = 1.85, 0.75, 0.42, 0.95
    height = top_in + bottom_in + sum(row_in * k for k in rows) + gap_in * (len(rows) - 1)
    fig = plt.figure(figsize=(14, height), dpi=200)
    grid = fig.add_gridspec(len(rows), 3, height_ratios=rows, left=0.1, right=0.985,
                            top=1 - top_in / height, bottom=bottom_in / height,
                            hspace=gap_in / (row_in * sum(rows) / len(rows)), wspace=0.62)
    for index, column in enumerate(columns):
        ax = fig.add_subplot(grid[index // 3, index % 3])
        cats = categories[column]
        for y, category in enumerate(cats):
            for sex, dy in (("男", -0.16), ("女", 0.16)):
                row = shown[(shown["column"] == column) & (shown["category"] == category)
                            & (shown["sex"] == sex)].iloc[0]
                color, marker, _ = SEX_STYLE[sex]
                ax.plot([row["rate_low"], row["rate_high"]], [y + dy] * 2, color=color, lw=1.5,
                        solid_capstyle="round", zorder=2)
                hollow = row["n"] < MIN_N
                ax.plot(row["rate"], y + dy, marker=marker, ms=6.5, color=color, zorder=3,
                        mfc=vf.SURFACE if hollow else color, mec=color if hollow else vf.SURFACE,
                        mew=1.5 if hollow else 1.0)
        ax.set_yticks(range(len(cats)), cats, fontsize=9.5)
        ax.set_ylim(len(cats) - 0.5, -0.5)
        ax.set_xlim(0, xmax)
        ax.xaxis.set_major_formatter(PCT)
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_title(PANEL_TITLES.get(column, vf.COLUMN_ZH.get(column, column)), loc="left",
                     fontsize=11, weight="bold", color=vf.INK, pad=7)
        _style(ax)
    handles = [Line2D([], [], marker=m, color=c, ls="none", ms=7, mec=vf.SURFACE, label=label)
               for c, m, label in SEX_STYLE.values()]
    if (shown["n"] < MIN_N).any():
        handles.append(Line2D([], [], marker="o", color=vf.INK_2, mfc=vf.SURFACE, ls="none", ms=7,
                              label="空心 = 不到 30 人"))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.05 / height), ncol=3,
               frameon=False, fontsize=10, handletextpad=0.3, columnspacing=1.6)
    # Every respondent has a survey era, so the era rows give the totals per sex.
    totals = table[(table["column"] == "era")].groupby("sex")[["n", "affairs"]].sum()
    rate = totals["affairs"] / totals["n"]
    answered = int(shown.loc[shown["column"] == "marriage_happiness", "n"].sum())
    _title(fig, height, "每個條件下的外遇比例：男性與女性（GSS 1991–2022）",
           "點 = 有外遇的比例，線 = 95% 信賴區間。每個條件下男性都比女性高，"
           "但高低的模式大多相同（例如婚姻越不快樂，兩性都越高）。")
    _note(fig, height, f"樣本：{int(totals.loc['全部', 'n']):,} 位結過婚的受訪者（男性 {rate['男']:.1%}、"
          f"女性 {rate['女']:.1%} 有外遇）。婚姻快樂程度只問目前已婚者（{answered:,} 人回答）；"
          "空白（沒回答）不列入。")
    _save(fig, path)


def _span(values, fmt) -> str:
    low, high = fmt(min(values)), fmt(max(values))
    return low if low == high else f"{low}–{high}"


def claim_explanations(claims: pd.DataFrame, adjusted: pd.DataFrame) -> dict[str, str]:
    """One-line evidence per claim, computed from the committed check results."""
    by_id = claims.set_index("claim_id")
    lifts = {cid: [by_id.loc[cid, f"{p}_lift"] for p in ("gss", "y1969", "y1974")
                   if pd.notna(by_id.loc[cid, f"{p}_lift"])] for cid in by_id.index}

    def adjusted_ratio(comparison, adjusted_for):
        rows = adjusted[(adjusted["comparison"] == comparison) & (adjusted["adjusted_for"] == adjusted_for)]
        return rows["risk_ratio"].tolist()

    times = lambda v: f"{v:.1f}"  # noqa: E731
    return {
        "P2": f"三份資料都是平均的 {_span(lifts['P2'], times)} 倍，是四個說法裡最強的",
        "Y1": (f"舊問卷都較高；只比滿意度相同的人，仍高 {_span(adjusted_ratio('married_10_years', 'marriage rating'), times)} 倍。"
               "\n但和年齡分不開，GSS 也沒有婚齡資料"),
        "P4": (f"有小孩的人沒有比較少，舊問卷反而較高；\n只比結婚年數相同的人，只高 "
               f"{_span(adjusted_ratio('children', 'years married'), times)} 倍（猜測正確）"),
        "P5": f"常上教堂或很虔誠的人，外遇比例少 {_span([1 - v for v in lifts['P5']], lambda v: f'{v:.0%}')}",
    }


def plot_four_claims(claims: pd.DataFrame, adjusted: pd.DataFrame, path) -> None:
    """The proposal's four hypotheses: our guess, the lift in each survey, and the verdict."""
    vf.use_cjk_font()
    explain = claim_explanations(claims, adjusted)
    by_id = claims.set_index("claim_id")
    height = 7.4
    fig, ax = plt.subplots(figsize=(15, height), dpi=200)
    fig.subplots_adjust(left=0.29, right=0.58, top=1 - 2.0 / height, bottom=1.0 / height)
    keys = [("gss", "gss", -0.22), ("1969", "y1969", 0.0), ("1974", "y1974", 0.22)]
    bounds = []
    for y, (cid, saying, guess, verdict) in enumerate(CLAIMS):
        for key, prefix, dy in keys:
            color, marker, _ = ef.SURVEY_STYLE[key]
            lift = by_id.loc[cid, f"{prefix}_lift"]
            if pd.isna(lift):
                note = ef.MISSING_NOTES.get((cid, key), "沒有資料")
                ax.text(1.0, y + dy, f"  {note}", ha="left", va="center", fontsize=8.5, color=vf.INK_2)
                continue
            low, high = by_id.loc[cid, f"{prefix}_lift_low"], by_id.loc[cid, f"{prefix}_lift_high"]
            bounds += [low, high]
            ax.plot([low, high], [y + dy] * 2, color=color, lw=1.6, solid_capstyle="round", zorder=2)
            ax.plot(lift, y + dy, marker=marker, ms=7.5, color=color, mec=vf.SURFACE, mew=1.2, zorder=3)
        if y:
            ax.axhline(y - 0.5, color=vf.GRID, lw=0.8, zorder=1)
        ax.text(-0.04, y - 0.12, saying, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=12, weight="bold", color=vf.INK)
        ax.text(-0.04, y + 0.2, guess, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=9.5, color=vf.INK_2)
        ax.text(1.04, y - 0.16, verdict, transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=12.5, weight="bold", color=vf.INK)
        ax.text(1.04, y + 0.16, explain[cid], transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=9.5, color=vf.INK_2, linespacing=1.4)
    low, high = min(min(bounds), 0.8) / 1.1, max(max(bounds), 1.25) * 1.1
    ax.axvline(1, color=vf.AXIS, lw=1.2, zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(low, high)
    ticks = vf.lift_ticks(low, high)
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_yticks([])
    ax.set_ylim(len(CLAIMS) - 0.5, -0.5)
    _style(ax)
    ax.set_xlabel("Lift = 該組外遇比例 ÷ 同一份問卷的整體外遇比例（對數刻度）", fontsize=9.5, color=vf.INK_2)
    ax.text(1, -0.5, "← 外遇較少  ", ha="right", va="bottom", fontsize=9.5, color=vf.INK_2)
    ax.text(1, -0.5, "  外遇較多 →", ha="left", va="bottom", fontsize=9.5, color=vf.INK_2)
    for x, label, ha in ((-0.04, "常見說法與我們的猜測", "right"), (1.04, "資料的結果", "left")):
        ax.text(x, -0.62, label, transform=ax.get_yaxis_transform(), ha=ha, va="bottom", fontsize=9.5,
                color=vf.INK_2)
    handles = [Line2D([], [], marker=m, color=c, ls="none", ms=7.5, mec=vf.SURFACE, label=label)
               for c, m, label in ef.SURVEY_STYLE.values()]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.05 / height), ncol=3,
               frameon=False, fontsize=10, handletextpad=0.3, columnspacing=1.6)
    _title(fig, height, "預期發現：四個常見說法，資料怎麼說？",
           "點 = lift，線 = 95% 信賴區間。GSS 只算目前已婚者，和兩份已婚者問卷對照；"
           "信仰在 GSS 用「幾乎每週上教堂」，舊問卷用自評虔誠度。")
    _note(fig, height, "「只比相同的人」= Mantel-Haenszel 分層調整（同一組結婚年數或同一個滿意度分數內比較）。"
          "1974 年問卷只有女性；結婚年數只有兩份舊問卷有。")
    _save(fig, path)


SOURCE_MARKERS = {"C": ("o", "C：全體樣本的規則"), "E": ("s", "E：已婚男性、已婚女性分開的規則")}
# Rules annotated on the shrinkage figure, with the label offset in points.
SHRINK_LABELS = {"C24": (-24, -14), "E-FS02": (14, -14), "E-FX02": (14, 12), "C28": (10, 16),
                 "C36": (-16, 14), "C01": (-16, 8)}


def plot_lift_shrinkage(metrics: pd.DataFrame, path) -> None:
    """Discovery lift against holdout lift for every mined rule (log axes).

    Points on the diagonal replicate in full; points between the diagonal and the line at 1
    shrank towards "no difference"; points across the line at 1 reversed.
    """
    vf.use_cjk_font()
    height = 8.6
    fig, ax = plt.subplots(figsize=(12, height), dpi=200)
    fig.subplots_adjust(left=0.1, right=0.97, top=1 - 1.55 / height, bottom=1.25 / height)
    xlow, xhigh = metrics["discovery_lift"].min() / 1.3, metrics["discovery_lift"].max() * 1.3
    ylow, yhigh = metrics["holdout_lift_low"].min() / 1.3, metrics["holdout_lift_high"].max() * 1.3
    edge = (min(xlow, ylow), max(xhigh, yhigh))
    ax.plot(edge, edge, color=vf.AXIS, lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.axhline(1, color=vf.INK_2, lw=1, zorder=1)
    ax.axvline(1, color=vf.INK_2, lw=1, zorder=1)
    for row in metrics.itertuples():
        color = RISK_COLOR if row.direction == "risk" else PROTECTIVE_COLOR
        marker = SOURCE_MARKERS[row.source][0]
        ax.plot([row.discovery_lift] * 2, [row.holdout_lift_low, row.holdout_lift_high], color=color,
                lw=1, alpha=0.35, solid_capstyle="round", zorder=2)
        ax.plot(row.discovery_lift, row.holdout_lift, marker=marker, ms=7, color=color, mec=vf.SURFACE,
                mew=1, zorder=3)
        if row.rule_id in SHRINK_LABELS:
            ax.annotate(f"{row.rule_id}  {row.discovery_lift:.2f} → {row.holdout_lift:.2f}",
                        (row.discovery_lift, row.holdout_lift), xytext=SHRINK_LABELS[row.rule_id],
                        textcoords="offset points", fontsize=9, color=vf.INK, zorder=4,
                        ha="left" if SHRINK_LABELS[row.rule_id][0] > 0 else "right", va="center",
                        bbox={"boxstyle": "square,pad=0.15", "fc": vf.SURFACE, "ec": "none", "alpha": 0.85},
                        arrowprops={"arrowstyle": "-", "color": vf.INK_2, "lw": 0.6, "shrinkA": 0, "shrinkB": 4})
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(xlow, xhigh)
    ax.set_ylim(ylow, yhigh)
    for axis, (low, high) in ((ax.xaxis, (xlow, xhigh)), (ax.yaxis, (ylow, yhigh))):
        axis.set_major_locator(FixedLocator(vf.lift_ticks(low, high)))
        axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        axis.set_minor_locator(NullLocator())
    ax.grid(color=vf.GRID, lw=0.8, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(vf.AXIS)
    ax.tick_params(colors=vf.INK_2, labelsize=9.5, color=vf.AXIS)
    ax.set_xlabel("探索組的 lift（C、E 找規則時看到的；對數刻度）", fontsize=10, color=vf.INK_2)
    ax.set_ylabel("驗證組的 lift（沒看過的 30%；對數刻度）", fontsize=10, color=vf.INK_2)
    ax.text(xlow * 1.15, xlow * 1.15 / 1.6, "虛線：兩組一樣（完全重現）", ha="left", va="top", fontsize=9,
            color=vf.INK_2)
    handles = [Line2D([], [], marker=m, color=vf.INK_2, ls="none", ms=7, mec=vf.SURFACE, label=label)
               for m, label in SOURCE_MARKERS.values()]
    handles += [Line2D([], [], marker="o", color=c, ls="none", ms=7, mec=vf.SURFACE, label=label)
                for c, label in ((RISK_COLOR, "風險規則（宣稱 lift > 1）"),
                                 (PROTECTIVE_COLOR, "保護規則（宣稱 lift < 1）"))]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.05 / height), ncol=4,
               frameon=False, fontsize=9.5, handletextpad=0.3, columnspacing=1.3)
    closer = int(metrics["closer_to_1"].sum())
    small = metrics["discovery_n"] < 200
    reversed_ = int((metrics["retained"] < 0).sum())
    _title(fig, height, "探索組挑出來的規則，到驗證組會縮水",
           f"{closer} / {len(metrics)} 條規則的 lift 在驗證組更接近 1；以對數計，中位數保留探索組效果的 "
           f"{metrics['retained'].median():.0%}（探索組不到 200 人的規則 {metrics.loc[small, 'retained'].median():.0%}，"
           f"200 人以上 {metrics.loc[~small, 'retained'].median():.0%}）；{reversed_} 條跑到 1 的另一側。")
    _note(fig, height, "lift = 該組外遇比例 ÷ 同一族群的外遇比例（C 和全體或已婚者比，E 和已婚男性或已婚女性比）。"
          "線 = 驗證組 lift 的 95% 信賴區間。\n保留比例 = ln(驗證組 lift) ÷ ln(探索組 lift)："
          "1 = 完全重現，0 = 沒有差別，負數 = 方向相反。")
    _save(fig, path)


def _versus_average(lift: float, risk: bool, short: bool = False) -> str:
    if risk:
        return f"{lift:.1f} 倍" if short else f"是族群平均的 {lift:.1f} 倍"
    return f"少 {1 - lift:.0%}" if short else f"比族群平均少 {1 - lift:.0%}"


def plot_top_rules(table: pd.DataFrame, direction: str, path) -> None:
    """Replicated combinations with the highest (or lowest) affair rate in the holdout."""
    vf.use_cjk_font()
    rows = table.sort_values("rank").reset_index(drop=True).fillna({"population": ""})
    risk = direction == "risk"
    color = RISK_COLOR if risk else PROTECTIVE_COLOR
    count = len(rows)
    top_in, row_in, bottom_in = 1.75, 0.78, 1.05
    height = top_in + row_in * count + bottom_in
    fig, ax = plt.subplots(figsize=(13, height), dpi=200)
    fig.subplots_adjust(left=0.38, right=0.74, top=1 - top_in / height, bottom=bottom_in / height)
    for y, row in rows.iterrows():
        ax.plot([row["holdout_rate_low"], row["holdout_rate_high"]], [y, y], color=color, lw=1.8,
                solid_capstyle="round", zorder=2)
        ax.plot(row["holdout_base_rate"], y, marker="|", ms=17, mew=2, color=vf.ALL_DATA, zorder=2)
        ax.plot(row["holdout_rate"], y, "o", ms=8.5, color=color, mec=vf.SURFACE, mew=1.2, zorder=3)
        text = f"{row['holdout_rate']:.1%}，{_versus_average(row['holdout_lift'], risk)}"
        if pd.notna(row.get("same_sex_lift")):
            text += f"\n只跟同性別比：{_versus_average(row['same_sex_lift'], risk, short=True)}"
        ax.text(1.03, y, text, transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=10,
                color=vf.INK, linespacing=1.4)
        if y:
            ax.axhline(y - 0.5, color=vf.GRID, lw=0.8, zorder=1)
    ax.set_yticks(range(count), [vf.rule_label(r["rule_id"], r["antecedent"], r["population"])
                                 for _, r in rows.iterrows()], fontsize=10)
    ax.set_ylim(count - 0.5, -0.5)
    xmax = max(rows["holdout_rate_high"].max(), rows["holdout_base_rate"].max())
    step = 0.05 if xmax <= 0.3 else 0.1
    ax.set_xlim(0, (math.floor(xmax / step) + 1) * step)
    ax.xaxis.set_major_locator(MultipleLocator(step))
    ax.xaxis.set_major_formatter(PCT)
    ax.xaxis.set_minor_locator(NullLocator())
    _style(ax)
    ax.set_xlabel("驗證組（換一批人）的外遇比例", fontsize=10, color=vf.INK_2)
    handles = [Line2D([], [], marker="o", color=color, ls="none", ms=8, mec=vf.SURFACE,
                      label="驗證組外遇比例（線 = 95% 信賴區間）"),
               Line2D([], [], marker="|", color=vf.ALL_DATA, ls="none", ms=14, mew=2,
                      label="同一族群的平均")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.0 / height), ncol=2,
               frameon=False, fontsize=10, handletextpad=0.4, columnspacing=1.8)
    if risk:
        title = "換一批人後依然成立：外遇比例最高的條件組合"
        note = ("只列 Task C、E 找到、D 判定穩健且校正多重比較後仍顯著的組合，依保守估計（信賴區間下限）排序；"
                "條件完全相同的只留一條。\n含「性別：男」的組合是跟男女全體比，第二行是只跟男性比的倍數。"
                "種族等條件反映的是群體處境的差異，關聯不代表因果。")
    else:
        title = "換一批人後依然成立：外遇比例最低的條件組合"
        note = ("只列 Task C、E 找到、D 判定穩健且校正多重比較後仍顯著的組合，依保守估計（信賴區間上限）排序；"
                "條件完全相同的只留一條。\n人數少的組合信賴區間很寬，比例接近 0 不代表沒有人外遇。")
    _title(fig, height, title, "依驗證組（holdout）的結果；「僅限」= 這條規則只在該族群內比較")
    _note(fig, height, note)
    _save(fig, path)


# Multivariable models (results/models/) ------------------------------------------------------

# Odds-ratio panels, drawn in two columns. Education, income, prestige and era stay in the
# model but are not drawn; their rows are in results/models/odds_ratios.csv.
OR_COLUMNS = (
    ("marriage_happiness", "life_happiness", "sex", "age_group", "children_3"),
    ("religiosity_3", "religion", "work_status", "race"),
)
LEVEL_ZH = {"男": "男性", "女": "女性"}
OR_TICKS = (0.5, 0.67, 1, 1.5, 2, 3, 4)
MODEL_ZH = {"logistic": "邏輯斯迴歸", "tree": "決策樹（深度 4）", "forest": "隨機森林",
            "boosting": "梯度提升"}
# Categorical slots 1-2: the second feature set adds divorce history and attitude.
SET_STYLE = {
    "background": ("#257de0", "o", "背景與婚姻條件"),
    "with_divorce_attitude": ("#f47230", "s", "再加上離婚史與對外遇的看法"),
}
LATER_COLUMNS = {"ever_divorced", "attitude"}


def _or_color(row) -> str:
    """Red or blue when the adjusted interval excludes 1, grey when it does not."""
    if row["adjusted_low"] > 1:
        return RISK_COLOR
    if row["adjusted_high"] < 1:
        return PROTECTIVE_COLOR
    return vf.ALL_DATA


def plot_odds_ratios(table: pd.DataFrame, summary: pd.Series, path) -> None:
    """Crude and adjusted odds ratios of the logistic regression, one small panel per condition."""
    vf.use_cjk_font()
    row_in, head_in, gap_in, top_in, bottom_in = 0.34, 0.40, 0.24, 1.5, 1.15
    counts = table["column"].value_counts()
    body = max(sum(head_in + row_in * counts[c] for c in cols) + gap_in * (len(cols) - 1)
               for cols in OR_COLUMNS)
    width, height = 13.0, top_in + body + bottom_in
    fig = plt.figure(figsize=(width, height), dpi=200)
    drawn = table[table["column"].isin([c for cols in OR_COLUMNS for c in cols])]
    low = min(drawn["adjusted_low"].min(), drawn["crude_or"].min()) / 1.12
    high = max(drawn["adjusted_high"].max(), drawn["crude_or"].max()) * 1.12
    ticks = [t for t in OR_TICKS if low <= t <= high]
    for index, columns in enumerate(OR_COLUMNS):
        plot_left, plot_width = 1.75 + index * 6.45, 3.55
        y_top = height - top_in
        for position, column in enumerate(columns):
            part = table[table["column"] == column].reset_index(drop=True)
            panel = row_in * len(part)
            y_top -= head_in
            ax = fig.add_axes([plot_left / width, (y_top - panel) / height, plot_width / width,
                               panel / height])
            reference = LEVEL_ZH.get(part.loc[0, "reference"], part.loc[0, "reference"])
            fig.text((plot_left - 1.6) / width, (y_top + 0.12) / height,
                     f"{vf.COLUMN_ZH[column]}（對照：{reference}）", fontsize=10.5, weight="bold",
                     color=vf.INK, ha="left", va="bottom")
            ax.axvline(1, color=vf.AXIS, lw=1.2, zorder=1)
            for y, row in part.iterrows():
                color = _or_color(row)
                ax.plot([row["adjusted_low"], row["adjusted_high"]], [y, y], color=color, lw=1.8,
                        solid_capstyle="round", zorder=2)
                ax.plot(row["crude_or"], y, "o", ms=7, mfc="none", mec=vf.INK_2, mew=1.1, zorder=3)
                ax.plot(row["adjusted_or"], y, "o", ms=8, color=color, mec=vf.SURFACE, mew=1.2,
                        zorder=4)
                ax.text(1.03, y, f"{row['adjusted_or']:.2f}", transform=ax.get_yaxis_transform(),
                        ha="left", va="center", fontsize=9.5, color=vf.INK)
            ax.set_xscale("log")
            ax.set_xlim(low, high)
            ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
            ax.xaxis.set_minor_locator(NullLocator())
            ax.set_yticks(range(len(part)), [LEVEL_ZH.get(v, v) for v in part["level"]], fontsize=10)
            ax.set_ylim(len(part) - 0.5, -0.5)
            _style(ax)
            last = position == len(columns) - 1
            ax.tick_params(axis="x", labelbottom=last, length=3 if last else 0)
            ax.spines["bottom"].set_visible(last)
            if last:
                ax.set_xlabel("勝算比（對數刻度；1 = 和對照組一樣）", fontsize=9.5, color=vf.INK_2)
            y_top -= panel + gap_in
    handles = [
        Line2D([], [], marker="o", color=RISK_COLOR, ls="none", ms=8, mec=vf.SURFACE, label="調整後：顯著較高"),
        Line2D([], [], marker="o", color=PROTECTIVE_COLOR, ls="none", ms=8, mec=vf.SURFACE,
               label="調整後：顯著較低"),
        Line2D([], [], marker="o", color=vf.ALL_DATA, ls="none", ms=8, mec=vf.SURFACE, label="調整後：不顯著"),
        Line2D([], [], marker="o", ls="none", ms=7, mfc="none", mec=vf.INK_2, mew=1.1,
               label="未調整（只看這一個條件）"),
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.0 / height), ncol=4,
               frameon=False, fontsize=10, handletextpad=0.4, columnspacing=1.8)
    _title(fig, height, "控制其他條件後，哪些條件還和外遇有關？",
           "邏輯斯迴歸的勝算比：大於 1 = 外遇較多。實心點 = 同時控制其他條件後，線 = 95% 信賴區間；"
           "空心圈 = 只看這一個條件；右側數字 = 調整後的勝算比。")
    _note(fig, height,
          f"樣本：{int(summary['n']):,} 位目前已婚、各條件都有回答的 GSS 受訪者（外遇比例 {summary['rate']:.1%}）。"
          "模型同時控制圖中所有條件和教育、收入、職業聲望、調查年代（後四項未畫出）。\n"
          "離婚史和對外遇的看法可能是外遇之後的結果，所以沒有放進模型。"
          "外遇比例約 13% 時，勝算比會略大於比例的倍數。關聯不代表因果。")
    _save(fig, path)


def plot_model_comparison(aucs: pd.DataFrame, importance: pd.DataFrame, summary: pd.Series,
                          path) -> None:
    """Holdout ROC AUC of four classifiers, and which conditions carry the prediction."""
    vf.use_cjk_font()
    height = 6.4
    fig = plt.figure(figsize=(13, height), dpi=200)
    top, bottom = 1 - 1.85 / height, 1.25 / height
    ax = fig.add_axes([0.15, bottom, 0.33, top - bottom])
    models = list(MODEL_ZH)
    offsets = {"background": -0.17, "with_divorce_attitude": 0.17}
    for set_name, (color, marker, _) in SET_STYLE.items():
        part = aucs[aucs["feature_set"] == set_name].set_index("model")
        for y, model in enumerate(models):
            row = part.loc[model]
            yy = y + offsets[set_name]
            ax.plot([row["auc_low"], row["auc_high"]], [yy, yy], color=color, lw=1.8,
                    solid_capstyle="round", zorder=2)
            ax.plot(row["auc"], yy, marker=marker, ms=8, color=color, mec=vf.SURFACE, mew=1.2, zorder=3)
            ax.text(row["auc_high"] + 0.006, yy, f"{row['auc']:.2f}", ha="left", va="center",
                    fontsize=9.5, color=vf.INK)
    baseline = aucs.loc[aucs["feature_set"] == "marriage_only", "auc"].iloc[0]
    ax.axvline(0.5, color=vf.AXIS, lw=1.2, zorder=1)
    ax.axvline(baseline, color=vf.ALL_DATA, lw=1.2, ls=(0, (4, 3)), zorder=1)
    ax.text(0.5, -0.62, " 隨機猜測", ha="left", va="center", fontsize=9, color=vf.INK_2)
    ax.text(baseline, -0.62, f" 只用婚姻快樂程度 {baseline:.2f}", ha="left", va="center", fontsize=9,
            color=vf.INK_2)
    ax.set_yticks(range(len(models)), [MODEL_ZH[m] for m in models], fontsize=10.5)
    ax.set_ylim(len(models) - 0.45, -0.85)
    ax.set_xlim(0.48, 0.8)
    ax.xaxis.set_major_locator(MultipleLocator(0.05))
    ax.xaxis.set_minor_locator(NullLocator())
    _style(ax)
    ax.set_xlabel("驗證組的 AUC（0.5 = 隨機猜測，1 = 完全正確）", fontsize=9.5, color=vf.INK_2)
    ax.set_title("四種模型的預測力", loc="left", fontsize=11.5, weight="bold", color=vf.INK, pad=10)

    part = importance[(importance["feature_set"] == "with_divorce_attitude")
                      & (importance["model"] == "logistic")]
    part = part.sort_values("auc_drop", ascending=False).head(8).reset_index(drop=True)
    ax2 = fig.add_axes([0.66, bottom, 0.25, top - bottom])
    colors = [SET_STYLE["with_divorce_attitude"][0] if c in LATER_COLUMNS else SET_STYLE["background"][0]
              for c in part["column"]]
    ax2.barh(range(len(part)), part["auc_drop"], height=0.62, color=colors, zorder=2)
    for y, value in enumerate(part["auc_drop"]):
        ax2.text(value + 0.0008, y, f"{value:.3f}", ha="left", va="center", fontsize=9.5, color=vf.INK)
    ax2.set_yticks(range(len(part)), [vf.COLUMN_ZH[c] for c in part["column"]], fontsize=10.5)
    ax2.set_ylim(len(part) - 0.5, -0.5)
    ax2.set_xlim(0, part["auc_drop"].max() * 1.22)
    ax2.xaxis.set_minor_locator(NullLocator())
    _style(ax2)
    ax2.set_xlabel("把這個條件打亂後，驗證組 AUC 下降多少", fontsize=9.5, color=vf.INK_2)
    ax2.set_title("哪些條件最有預測力（邏輯斯迴歸）", loc="left", fontsize=11.5, weight="bold",
                  color=vf.INK, pad=10)
    handles = [Line2D([], [], marker=marker, color=color, ls="none", ms=8, mec=vf.SURFACE, label=label)
               for color, marker, label in SET_STYLE.values()]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.0 / height), ncol=2,
               frameon=False, fontsize=10, handletextpad=0.4, columnspacing=1.8)
    _title(fig, height, "用這些條件能預測誰有外遇嗎？",
           "在探索組訓練、在驗證組評分；線 = 95% 信賴區間（重抽樣 1,000 次）。右圖的顏色同左圖：橘色是離婚史與看法。")
    _note(fig, height,
          f"樣本：目前已婚者，訓練 {int(summary['n_discovery']):,} 人、驗證 {int(summary['n_holdout']):,} 人"
          f"（驗證組外遇比例 {summary['holdout_rate']:.1%}）。模型設定事先固定，驗證組只用來評分。\n"
          "離婚史和對外遇的看法可能是外遇之後的結果，所以分開比較。AUC 約 0.7 代表條件只能粗略排序，無法判斷個人。")
    _save(fig, path)
