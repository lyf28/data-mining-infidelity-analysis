"""Slide-ready figures for the 1969/1974 survey check (task D), labelled in Traditional Chinese."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import NullLocator, PercentFormatter  # noqa: E402

import validation_figures as vf  # noqa: E402

# Categorical slots 1-3 of the reference palette, validated together (all pairs).
SURVEY_STYLE = {
    "gss": ("#257de0", "o", "GSS 1991–2022（目前已婚）"),
    "1969": ("#f47230", "s", "1969 年 Psychology Today（已婚男女）"),
    "1974": ("#00b894", "D", "1974 年 Redbook（已婚女性）"),
}
SURVEY_PREFIX = {"gss": "gss", "1969": "y1969", "1974": "y1974"}
SURVEY_YEAR = {"gss": "GSS", "1969": "1969 年", "1974": "1974 年"}
# Two steps of one blue ramp, validated as an ordinal pair (lighter = shorter / none).
LIGHT, DARK = "#84b9f3", "#1757ac"
MIN_N = 30


def _style_axis(ax, grid_axis: str) -> None:
    ax.grid(axis=grid_axis, color=vf.GRID, lw=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(vf.AXIS)
    ax.tick_params(axis="x", color=vf.AXIS, labelsize=9.5)
    ax.tick_params(axis="y", length=0)


def _title(fig, height: float, title: str, subtitle: str) -> None:
    fig.text(0.012, 1 - 0.22 / height, title, fontsize=15, weight="bold", ha="left", va="top")
    fig.text(0.012, 1 - 0.62 / height, subtitle, fontsize=9.5, color=vf.INK_2, ha="left", va="top",
             linespacing=1.5)


def _marker(ax, x, y, marker, color, small: bool, size: float = 7.5) -> None:
    """Filled marker with a surface ring; hollow when fewer than MIN_N respondents."""
    if small:
        ax.plot(x, y, marker=marker, ms=size, color=color, mfc=vf.SURFACE, mec=color, mew=1.6, zorder=3)
    else:
        ax.plot(x, y, marker=marker, ms=size, color=color, mec=vf.SURFACE, mew=1.2, zorder=3)


# Why a survey cannot check a claim; other cases fall back to a generic note.
MISSING_NOTES = {("P1", "1974"): "1974 年只訪問女性", ("Y1", "gss"): "GSS 沒有婚齡資料"}


def _missing_note(row) -> str:
    notes = [MISSING_NOTES.get((row["claim_id"], key), f"{SURVEY_YEAR[key]}無法檢查")
             for key in ("gss", "1969", "1974") if row[f"{SURVEY_PREFIX[key]}_status"] == "not applicable"]
    return f"\n（{'；'.join(notes)}）" if notes else ""


def plot_survey_lifts(claims: pd.DataFrame, path) -> None:
    """Each claim's lift in the three surveys, with the old-survey verdict on the right."""
    vf.use_cjk_font()
    rows = claims.reset_index(drop=True)
    count = len(rows)
    top_in, row_in, bottom_in = 1.75, 0.66, 1.25
    height = top_in + row_in * count + bottom_in
    fig, ax = plt.subplots(figsize=(12.5, height), dpi=200)
    fig.subplots_adjust(left=0.3, right=0.86, top=1 - top_in / height, bottom=bottom_in / height)
    offsets = {"gss": 0.22, "1969": 0.0, "1974": -0.22}
    bounds = np.concatenate([rows[f"{SURVEY_PREFIX[k]}_lift_{end}"].to_numpy(dtype=float)
                             for k in offsets for end in ("low", "high")])
    bounds = bounds[np.isfinite(bounds) & (bounds > 0)]
    low, high = min(bounds.min(), 0.8) / 1.1, max(bounds.max(), 1.25) * 1.1

    for index, row in rows.iterrows():
        y = count - 1 - index
        if index:
            ax.axhline(y + 0.5, color=vf.GRID, lw=0.8, zorder=1)
        for key, offset in offsets.items():
            prefix = SURVEY_PREFIX[key]
            if row[f"{prefix}_status"] == "not applicable" or pd.isna(row[f"{prefix}_lift"]):
                continue
            color, marker, _ = SURVEY_STYLE[key]
            ax.plot([row[f"{prefix}_lift_low"], row[f"{prefix}_lift_high"]], [y + offset] * 2,
                    color=color, lw=1.6, solid_capstyle="round", zorder=2)
            _marker(ax, row[f"{prefix}_lift"], y + offset, marker, color, row[f"{prefix}_n"] < MIN_N)
        ax.text(1.015, y, vf.VERDICT_ZH.get(row["verdict"], row["verdict"]),
                transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=11,
                weight="bold", color=vf.INK)

    ax.axvline(1, color=vf.AXIS, lw=1.2, zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(low, high)
    ticks = [t for t in (0.33, 0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 3, 4) if low <= t <= high]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylim(-0.5, count - 0.5)
    ax.set_yticks(range(count), [f"{r['claim_id']}  {r['label']}{_missing_note(r)}"
                                 for _, r in rows.iloc[::-1].iterrows()], fontsize=10)
    _style_axis(ax, "x")
    ax.set_xlabel("Lift = 該組外遇率 ÷ 同一份問卷的整體外遇率（對數刻度；線 = 95% 信賴區間）", fontsize=10)
    ax.text(1, count - 0.5, "← 外遇率較低  ", ha="right", va="bottom", fontsize=9.5, color=vf.INK_2)
    ax.text(1, count - 0.5, "  外遇率較高 →", ha="left", va="bottom", fontsize=9.5, color=vf.INK_2)
    ax.text(1.015, count - 0.5, "舊問卷判定", transform=ax.get_yaxis_transform(), ha="left",
            va="bottom", fontsize=9.5, color=vf.INK_2)

    _title(fig, height, "同樣的說法，換成 1969、1974 年的問卷還成立嗎？",
           "判定只看兩份舊問卷：穩健 = 兩份都顯著；大致成立 = 方向都對，但有一份不顯著；"
           "不成立 = 方向相反。GSS 是原本的發現（只算目前已婚的人）")
    handles = [Line2D([], [], marker=m, color=c, ls="none", ms=7.5, mec=vf.SURFACE, mew=1.2, label=label)
               for c, m, label in SURVEY_STYLE.values()]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.0 / height), ncol=3,
               frameon=False, fontsize=9.5, handletextpad=0.4, columnspacing=1.6)
    fig.text(0.012, 0.42 / height,
             "信仰：GSS 用上教堂頻率（P5 幾乎每週去、P6 無宗教、P7 幾乎不去教堂），舊問卷用自評虔誠度。"
             "結婚 10 年以上依問卷的婚齡代碼分組。\n"
             "三份問卷的題目和時間範圍不同，所以比較的是方向和倍數，不是外遇率本身。空心 = 不到 30 人。",
             fontsize=9, color=vf.INK_2, ha="left", va="center", linespacing=1.6)
    fig.savefig(path, facecolor=vf.SURFACE)
    plt.close(fig)


def plot_years_married(rates: pd.DataFrame, path) -> None:
    """Affair rate by years married in both old surveys."""
    vf.use_cjk_font()
    data = rates[rates["table"] == "years_married"].assign(years=lambda d: d["row"].astype(float))
    height = 6.4
    fig, ax = plt.subplots(figsize=(11, height), dpi=200)
    fig.subplots_adjust(left=0.08, right=0.9, top=1 - 1.6 / height, bottom=1.0 / height)
    for key in ("1969", "1974"):
        color, marker, _ = SURVEY_STYLE[key]
        part = data[data["survey"] == key].sort_values("years")
        # No band where a group has fewer than MIN_N respondents; its hollow marker says so.
        enough = part["n"] >= MIN_N
        ax.fill_between(part["years"], part["low"].where(enough), part["high"].where(enough),
                        color=color, alpha=0.14, lw=0, zorder=1)
        ax.plot(part["years"], part["affair_rate"], color=color, lw=2, zorder=2)
        for r in part.itertuples():
            _marker(ax, r.years, r.affair_rate, marker, color, r.n < MIN_N)
        last = part.iloc[-1]
        ax.text(last["years"] + 0.5, last["affair_rate"], SURVEY_YEAR[key], ha="left", va="center",
                fontsize=10.5, color=vf.INK)
    top = float(np.ceil(data["high"].max() * 10) / 10)
    ax.set_ylim(0, top)
    ax.set_xlim(0, 25)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_xticks([0, 1, 2, 3, 5, 10, 15, 20, 25])
    ax.set_xlabel("結婚年數（問卷以區間代表值記錄，例如 1974 年的 16.5 年）", fontsize=10)
    ax.set_ylabel("外遇率", fontsize=10)
    _style_axis(ax, "y")
    ax.tick_params(axis="y", labelsize=9.5)
    _title(fig, height, "結婚越久，外遇率越高嗎？",
           "每個點是一個婚齡組；色帶 = 95% 信賴區間；空心 = 不到 30 人（不畫色帶）。"
           "1969 年問的是過去一年，1974 年是外遇時間指標，兩者都以「大於 0」算有外遇")
    handles = [Line2D([], [], marker=SURVEY_STYLE[k][1], color=SURVEY_STYLE[k][0], lw=2, ms=7.5,
                      mec=vf.SURFACE, mew=1.2, label=SURVEY_STYLE[k][2]) for k in ("1969", "1974")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.0 / height), ncol=2,
               frameon=False, fontsize=9.5, handletextpad=0.5, columnspacing=1.8)
    fig.savefig(path, facecolor=vf.SURFACE)
    plt.close(fig)


def _plot_pairs(rates, table, row_labels, group_labels, path, title, subtitle) -> None:
    """Two panels (1969, 1974); each row compares two groups' affair rates with 95% intervals."""
    vf.use_cjk_font()
    data = rates[rates["table"] == table].set_index(["survey", "row", "group"])
    styles = list(zip(group_labels.items(), (LIGHT, DARK), ("o", "s"), (0.13, -0.13)))
    count = len(row_labels)
    top_in, row_in, bottom_in = 1.95, 0.72, 0.95
    height = top_in + row_in * count + bottom_in
    fig, axes = plt.subplots(1, 2, figsize=(12.5, height), dpi=200, sharex=True, sharey=True)
    fig.subplots_adjust(left=0.15, right=0.98, top=1 - top_in / height, bottom=bottom_in / height,
                        wspace=0.08)
    right = float(np.ceil(data["high"].max() * 10) / 10)
    for ax, survey in zip(axes, ("1969", "1974")):
        for index, row in enumerate(row_labels):
            y = count - 1 - index
            if index:
                ax.axhline(y + 0.5, color=vf.AXIS if index == 1 else vf.GRID, lw=0.8, zorder=1)
            for (group, _), color, marker, offset in styles:
                cell = data.loc[(survey, row, group)]
                if cell["n"] == 0:
                    continue
                ax.plot([cell["low"], cell["high"]], [y + offset] * 2, color=color, lw=1.6,
                        solid_capstyle="round", zorder=2)
                _marker(ax, cell["affair_rate"], y + offset, marker, color, cell["n"] < MIN_N)
        ax.set_title(SURVEY_STYLE[survey][2], loc="left", fontsize=11, color=vf.INK, pad=8)
        ax.set_xlim(0, right)
        ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_ylim(-0.5, count - 0.5)
        _style_axis(ax, "x")
        ax.set_xlabel("外遇率（線 = 95% 信賴區間）", fontsize=10)
    axes[0].set_yticks(range(count), list(row_labels.values())[::-1], fontsize=10.5)
    _title(fig, height, title, subtitle)
    handles = [Line2D([], [], marker=marker, color=color, ls="none", ms=7.5, mec=vf.SURFACE, mew=1.2,
                      label=label) for (_, label), color, marker, _ in styles]
    handles.append(Line2D([], [], marker="o", color=vf.INK_2, ls="none", ms=7.5, mfc=vf.SURFACE,
                          mec=vf.INK_2, mew=1.6, label="空心 = 不到 30 人"))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - 1.05 / height), ncol=3,
               frameon=False, fontsize=9.5, handletextpad=0.4, columnspacing=1.8)
    fig.savefig(path, facecolor=vf.SURFACE)
    plt.close(fig)


def plot_happiness_by_years(rates: pd.DataFrame, path) -> None:
    _plot_pairs(
        rates, "happiness_by_years",
        {"全部": "全部", "很快樂": "婚姻很快樂", "還算快樂": "婚姻還算快樂", "不太快樂": "婚姻不太快樂"},
        {"未滿10年": "結婚未滿 10 年", "10年以上": "結婚 10 年以上"}, path,
        "婚姻快樂程度相同時，結婚久的人外遇率還是比較高嗎？",
        "每一列只比較婚姻快樂程度相同的人；婚齡依問卷的代碼分組，邊界是約略值",
    )


def plot_children_by_years(rates: pd.DataFrame, path) -> None:
    _plot_pairs(
        rates, "children_by_years",
        {"全部": "全部", "未滿3年": "結婚未滿 3 年", "3到10年": "結婚 3 到 10 年", "10年以上": "結婚 10 年以上"},
        {"沒有": "沒有小孩", "有": "有小孩"}, path,
        "有小孩的人外遇率比較高，是因為結婚比較久嗎？",
        "第一列是全部的人，下面每一列只比較婚齡相近的人；婚齡依問卷的代碼分組，邊界是約略值",
    )
