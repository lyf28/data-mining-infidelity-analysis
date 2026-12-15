"""Figures 09-12 for the instructor's two suggestions and the GSS clustering, in the style of final_figures.py.

Called by pattern_distributions.py (09, 10), era_context.py (11) and cluster_gss.py (12).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

import rule_tools as rt  # noqa: E402
import validation_figures as vf  # noqa: E402

PCT = FuncFormatter(lambda value, _: f"{value:.0%}")
# Categorical slots 1-2 of the reference palette (validated for colour-vision deficiency).
BLUE, ORANGE = "#257de0", "#f47230"
RISK_COLOR, PROTECTIVE_COLOR, BASE_COLOR = "#d33b3c", "#1757ac", "#9c9c9c"
# Over-/under-representation: blue (fewer than the population) - grey - orange (more).
SHARE_MAP = LinearSegmentedColormap.from_list(
    "share", ["#1757ac", "#84b9f3", "#efefef", "#f7b38c", "#c4561f"])
GROUP_COLUMNS = [("era", "調查年代"), ("sex", "性別"), ("age_group", "年齡層")]


def _title(fig, height: float, title: str, subtitle: str) -> None:
    fig.text(0.012, 1 - 0.22 / height, title, fontsize=15, weight="bold", ha="left", va="top", color=vf.INK)
    fig.text(0.012, 1 - 0.62 / height, subtitle, fontsize=9.5, color=vf.INK_2, ha="left", va="top",
             linespacing=1.5)


def _note(fig, height: float, text: str) -> None:
    fig.text(0.012, 0.15 / height, text, fontsize=8.5, color=vf.INK_2, ha="left", va="bottom", linespacing=1.5)


def _style(ax, grid: str = "y") -> None:
    ax.grid(axis=grid, color=vf.GRID, lw=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(vf.AXIS)
    ax.tick_params(axis="x", colors=vf.INK_2, labelsize=9, color=vf.AXIS)
    ax.tick_params(axis="y", length=0, labelcolor=vf.INK_2, labelsize=9)


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor=vf.SURFACE)
    plt.close(fig)


def _used(row) -> set[str]:
    population = "" if row.population == "全部" else row.population
    return {c.column for c in rt.parse_conditions(row.antecedent) + rt.parse_conditions(population)}


def pattern_composition(summary, groups, path: Path) -> None:
    """09: where each pattern's respondents sit, compared with the rule's population."""
    vf.use_cjk_font()
    levels = [(col, lvl) for col, _ in GROUP_COLUMNS for lvl in groups.loc[groups["group"] == col, "level"].unique()]
    rows = list(summary.itertuples())
    height = 2.6 + 0.46 * len(rows)
    fig = plt.figure(figsize=(14, height), dpi=200)
    ax = fig.add_axes([0.30, 0.9 / height, 0.62, (height - 2.9) / height])
    norm = TwoSlopeNorm(vmin=-40, vcenter=0, vmax=40)
    for i, row in enumerate(rows):
        used = _used(row)
        g = groups[groups["rule_id"] == row.rule_id].set_index(["group", "level"])
        for j, (col, lvl) in enumerate(levels):
            if col in used:
                ax.add_patch(Rectangle((j, i), 1, 1, facecolor=vf.NODE, edgecolor=vf.SURFACE, lw=2, hatch="///"))
                continue
            value = g.loc[(col, lvl), "over_pp"]
            ax.add_patch(Rectangle((j, i), 1, 1, facecolor=SHARE_MAP(norm(np.clip(value, -40, 40))),
                                   edgecolor=vf.SURFACE, lw=2))
            if abs(value) >= 5:
                ax.text(j + 0.5, i + 0.5, f"{value:+.0f}", ha="center", va="center", fontsize=8.5,
                        color=vf.INK if abs(value) < 30 else vf.SURFACE)
    ax.set_xlim(0, len(levels))
    ax.set_ylim(len(rows), 0)
    ax.set_xticks([j + 0.5 for j in range(len(levels))], [lvl for _, lvl in levels], fontsize=9, color=vf.INK)
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(rows))],
                  [f"{r.rule_id}  {vf.conditions_zh(r.antecedent)}" for r in rows], fontsize=8.5, color=vf.INK)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    start = 0
    for col, name in GROUP_COLUMNS:
        count = sum(1 for c, _ in levels if c == col)
        ax.text(start + count / 2, -1.1, name, ha="center", va="bottom", fontsize=9.5, weight="bold", color=vf.INK_2)
        if start:
            ax.axvline(start, color=vf.AXIS, lw=1)
        start += count
    _title(fig, height, "這些人是誰？規則涵蓋的人，在年代、性別、年齡上和母體差多少",
           "每格 = 符合規則的人在該類別的比例，減去規則母體在該類別的比例（百分點）。橘色 = 比母體多，藍色 = 比母體少；斜線 = 規則本身的條件。")
    _note(fig, height, "資料：GSS 1991–2022 完整檔（探索組加驗證組）。只標出相差 5 個百分點以上的格子。數字見 results/distributions/pattern_groups.csv。")
    _save(fig, path)


def pattern_rate_by_era(summary, groups, ids, path: Path) -> None:
    """10: each headline pattern's affair rate in the three eras, against its population."""
    vf.use_cjk_font()
    picked = [r for r in summary.itertuples() if r.rule_id in ids]
    picked.sort(key=lambda r: ids.index(r.rule_id))
    ncols, nrows = 4, int(np.ceil(len(picked) / 4))
    height = 1.6 + 3.1 * nrows
    fig, axes = plt.subplots(nrows, ncols, figsize=(15, height), dpi=200, sharey=True)
    fig.subplots_adjust(left=0.05, right=0.99, top=1 - 1.45 / height, bottom=1.0 / height, hspace=0.8, wspace=0.12)
    for ax, row in zip(axes.flat, picked):
        era = groups[(groups["rule_id"] == row.rule_id) & (groups["group"] == "era")]
        x = np.arange(len(era))
        color = RISK_COLOR if row.direction == "risk" else PROTECTIVE_COLOR
        ax.plot(x, era["base_rate"], color=BASE_COLOR, lw=2, marker="o", ms=5, zorder=2)
        ax.errorbar(x, era["rate"], yerr=[era["rate"] - era["rate_low"], era["rate_high"] - era["rate"]],
                    fmt="o", color=color, ms=8, lw=2, capsize=0, zorder=3,
                    markeredgecolor=vf.SURFACE, markeredgewidth=1.5)
        ax.set_xticks(x, [f"{r.level}\nn {r.n:,}" for r in era.itertuples()])
        ax.set_xlim(-0.5, len(x) - 0.5)
        ax.set_ylim(0, 0.65)
        ax.yaxis.set_major_formatter(PCT)
        _style(ax)
        label = vf.conditions_zh(row.antecedent, "＋")
        if len(label) > 20:
            label = label[:19] + "…"
        ax.set_title(f"{row.rule_id}  {label}", fontsize=9.5, loc="left", color=vf.INK)
    for ax in list(axes.flat)[len(picked):]:
        ax.set_visible(False)
    axes.flat[0].annotate("規則母體", (0, groups[(groups["rule_id"] == picked[0].rule_id) & (groups["group"] == "era")]["base_rate"].iloc[0]),
                          xytext=(6, -12), textcoords="offset points", fontsize=8, color=BASE_COLOR)
    _title(fig, height, "同一條規則在三個年代都成立嗎？",
           "點 = 符合規則的人的外遇比例（95% 信賴區間）；紅色 = 風險規則，藍色 = 保護規則；灰線 = 同一年代規則母體的外遇比例。")
    _note(fig, height, "資料：GSS 1991–2022 完整檔。n = 該年代符合規則的人數；少於 30 人的年代不下結論。")
    _save(fig, path)


def _two_lines(ax, x, a, b, labels, colors=(BLUE, ORANGE)) -> None:
    # End labels: pushed apart vertically when the two lines finish close together.
    close = abs(a[-1] - b[-1]) < 0.03
    nudges = (7, -7) if a[-1] >= b[-1] else (-7, 7)
    for values, label, color, nudge in zip((a, b), labels, colors, nudges):
        ax.plot(x, values, color=color, lw=2, marker="o", ms=6, markeredgecolor=vf.SURFACE,
                markeredgewidth=1.5, zorder=3)
        ax.annotate(label, (x[-1], values[-1]), xytext=(8, nudge if close else 0), textcoords="offset points",
                    va="center", fontsize=9, color=vf.INK)


def era_context(table, cohorts, ages, cohort_order, age_order, path: Path) -> None:
    """11: six small panels, each with its own axis, on how the sample and society changed."""
    vf.use_cjk_font()
    height = 9.2
    fig, axes = plt.subplots(2, 3, figsize=(15, height), dpi=200)
    fig.subplots_adjust(left=0.05, right=0.93, top=1 - 1.45 / height, bottom=0.7 / height, hspace=0.55, wspace=0.38)
    eras = list(table.columns)
    xe = np.arange(len(eras))

    ax = axes[0, 0]
    wide = cohorts.pivot(index="cohort_group", columns="sex", values="rate").reindex(cohort_order)
    xc = np.arange(len(cohort_order))
    _two_lines(ax, xc, wide["男"].to_numpy(), wide["女"].to_numpy(), ["男性", "女性"])
    ax.set_xticks(xc, [c.replace("出生", "") for c in cohort_order], rotation=30, ha="right")
    ax.set_title("出生世代：1940–50 年代出生的人最高，最年輕一代男女幾乎一樣", fontsize=9.5, loc="left")
    ax.axvspan(1.5, 3.5, color=vf.NODE, zorder=0)

    ax = axes[0, 1]
    _two_lines(ax, xe, table.loc["affair_rate_men"].to_numpy(), table.loc["affair_rate_women"].to_numpy(), ["男性", "女性"])
    ax.set_xticks(xe, eras)
    ax.set_title("調查年代：男性下降、女性上升，差距縮小", fontsize=9.5, loc="left")

    ax = axes[0, 2]
    age = ages.pivot(index="era", columns="age_group", values="rate").reindex(eras)
    _two_lines(ax, xe, age["60歲以上"].to_numpy(), age["29歲以下"].to_numpy(), ["60 歲以上", "29 歲以下"],
               colors=(ORANGE, BLUE))
    ax.set_xticks(xe, eras)
    ax.set_title("年齡層：60 歲以上升高（嬰兒潮世代變老）", fontsize=9.5, loc="left")

    ax = axes[1, 0]
    _two_lines(ax, xe, table.loc["share_weekly_attendance"].to_numpy(), table.loc["share_no_religion"].to_numpy(),
               ["每週上教堂", "沒有宗教"])
    ax.set_xticks(xe, eras)
    ax.set_title("宗教：沒有宗教的人從 8% 增加到 19%", fontsize=9.5, loc="left")

    ax = axes[1, 1]
    _two_lines(ax, xe, table.loc["share_women_full_time"].to_numpy(), table.loc["share_women_keeping_house"].to_numpy(),
               ["全職", "持家"])
    ax.set_xticks(xe, eras)
    ax.set_title("女性的工作：持家的人變少", fontsize=9.5, loc="left")

    ax = axes[1, 2]
    values = table.loc["share_always_wrong"].to_numpy()
    ax.plot(xe, values, color=BLUE, lw=2, marker="o", ms=6, markeredgecolor=vf.SURFACE, markeredgewidth=1.5)
    for xi, v in zip(xe, values):
        ax.annotate(f"{v:.0%}", (xi, v), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8.5, color=vf.INK)
    ax.set_xticks(xe, eras)
    ax.set_title("態度：認為外遇「總是錯」的人略減", fontsize=9.5, loc="left")

    for ax in axes.flat:
        ax.yaxis.set_major_formatter(PCT)
        _style(ax)
        lo, hi = ax.get_ylim()
        ax.set_ylim(0, hi * 1.12)
    axes[0, 0].set_ylabel("外遇比例", fontsize=9)
    axes[1, 0].set_ylabel("佔受訪者比例", fontsize=9)
    _title(fig, height, "回到時空背景：外遇比例跟著世代和社會一起變",
           "上排：外遇比例（依出生世代、調查年代、年齡層）。下排：同一時期的宗教、女性工作與態度變化。每張小圖各有自己的刻度。")
    _note(fig, height, "資料：GSS 1991–2022 完整檔，未加權。灰色區塊 = 1940、1950 年代出生（在性解放時期成年）。"
                       "數字見 results/era_context/；解讀見 docs/era_context.md。")
    _save(fig, path)


RELIGIOSITY_ZH = {"高(幾乎每週去)": "幾乎每週上教堂", "中(偶爾去)": "偶爾上教堂", "低(幾乎不去教堂)": "幾乎不上教堂"}
SET_TITLE = {"all": "用全部 9 個欄位", "values": "只用婚姻、生活快樂與價值觀 4 個欄位"}


def _cluster_name(profile, cluster: int) -> str:
    mode = profile[profile["cluster"] == cluster].set_index("feature")["mode"]
    return (f"婚姻{mode['marriage_happiness']}、生活{mode['life_happiness']}、"
            f"{RELIGIOSITY_ZH.get(mode['religiosity_3'], mode['religiosity_3'])}")


def gss_clusters(results: dict, path: Path) -> None:
    """Holdout affair rate per cluster, one panel per feature set, with unhappy marriages for reference."""
    vf.use_cjk_font()
    names = list(results)
    first = results[names[0]]
    holdout = first["frame"][first["frame"]["split"] == "holdout"]
    unhappy = holdout[holdout["marriage_happiness"] == "不太快樂"][rt.TARGET]
    u_rate = unhappy.mean()
    u_low, u_high = rt.wilson_interval(u_rate, len(unhappy))
    base = first["checks"]["base_rate_holdout"]
    rows = max(len(r["rates"]) for r in results.values()) + 1
    height = 1.25 + len(names) * (0.62 * rows + 0.95) + 0.55
    fig = plt.figure(figsize=(10, height))
    _title(fig, height, "用 GSS 已婚者重新分群：只分出「很快樂、常上教堂」和「還算快樂、少上教堂」兩群",
           f"{first['checks']['n']:,} 位已婚者；分群用探索組，外遇比例用驗證組（{len(holdout):,} 人）。"
           "分群時沒有用外遇、性別、年齡、年代。")
    top = height - 1.05
    xmax = max(u_high, *(r["rates"]["rate_high"].max() for r in results.values())) * 1.22
    for i, name in enumerate(names):
        r = results[name]
        c = r["checks"]
        panel = 0.62 * rows
        bottom = top - 0.55 - panel
        ax = fig.add_axes([0.36, bottom / height, 0.56, panel / height])
        rates = r["rates"]
        labels = [f"第{k}群：{_cluster_name(r['profile'], k)}\n驗證組 {n:,} 人（{share:.0%}）"
                  for k, n, share in zip(rates["cluster"], rates["n"], rates["share"])]
        values = list(rates["affair_rate"]) + [u_rate]
        lows = list(rates["rate_low"]) + [u_low]
        highs = list(rates["rate_high"]) + [u_high]
        labels.append(f"參考：婚姻不太快樂（人太少，沒有自成一群）\n驗證組 {len(unhappy):,} 人（{len(unhappy) / len(holdout):.0%}）")
        colors = [RISK_COLOR if v > base else PROTECTIVE_COLOR for v in rates["affair_rate"]] + [BASE_COLOR]
        y = np.arange(len(values))[::-1]
        ax.barh(y, values, color=colors, height=0.55)
        ax.errorbar(values, y, xerr=[np.subtract(values, lows), np.subtract(highs, values)],
                    fmt="none", ecolor=vf.INK, elinewidth=1, capsize=3)
        for yy, v, hi in zip(y, values, highs):
            ax.text(hi + xmax * 0.012, yy, f"{v:.1%}", va="center", fontsize=10, color=vf.INK)
        ax.axvline(base, color=vf.INK_2, linestyle="--", linewidth=1)
        ax.set_ylim(-0.6, len(values) - 0.4)
        ax.text(base, len(values) - 0.45, f" 已婚者整體 {base:.1%}", color=vf.INK_2, fontsize=8.5, va="bottom")
        ax.set_yticks(y, labels, fontsize=9.5, color=vf.INK)
        ax.set_xlim(0, xmax)
        ax.xaxis.set_major_formatter(PCT)
        _style(ax, grid="x")
        fig.text(0.012, (bottom + panel + 0.42) / height,
                 f"{SET_TITLE.get(name, name)}：輪廓係數 {c['silhouette']:.2f}，穩定度 ARI {c['ari_median']:.2f}，"
                 f"預測力 AUC {c['auc_cluster']:.3f}（只看婚姻快樂 {c['auc_marriage_happiness']:.3f}）",
                 fontsize=10.5, weight="bold", color=vf.INK, ha="left", va="top")
        top = bottom - 0.4
    _note(fig, height, "誤差線為 95% 信賴區間。輪廓係數接近 0 代表群和群重疊；ARI 是重抽樣後分群一致的程度（1 = 完全一樣）。")
    _save(fig, path)
