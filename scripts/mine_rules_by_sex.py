"""Task E: mine affair rules for men and women separately and compare them.

Rules are mined on the GSS discovery split only, one population at a time
(currently married men, ``sex=男 & marital_now=已婚``, and currently married
women), so that task D's holdout check stays an independent test. Each rule's
lift is measured against its own population's affair rate.

Why currently married: marital happiness, the spouse's religion and the
spouse's education are recorded only for respondents with a spouse. Mined on
everyone, any condition on them also selects "currently married", and so
mostly re-discovers that married respondents report fewer affairs than
divorced ones. Restricting the population removes that artefact; ``--all-marital``
mines on all respondents of each sex instead.

Steps
1. Items are ``column=label`` pairs from the condition columns in ``ITEM_COLUMNS``.
   Blank cells are not items.
2. Apriori, level by level up to ``--max-len`` items, keeps every itemset that at
   least ``--min-count`` discovery respondents of that sex meet.
3. Each itemset is a candidate rule ``itemset -> had_affair``. A one-sided
   Fisher exact test compares covered with uncovered respondents of the same sex
   (higher rate for risk, lower for protective). P-values are adjusted with the
   Benjamini-Hochberg false discovery rate over all candidates of both sexes.
4. A rule is kept when q < ``--alpha``, its lift is at least ``--min-lift`` (risk)
   or at most 1 / ``--min-lift`` (protective), and it is *productive*: its rate
   is further from the base rate than the rate of every shorter rule it extends,
   by at least ``--min-gain`` percentage points.
5. Contrast (contrast-set mining): for every itemset common enough in both
   sexes, the log rate ratio (covered vs uncovered) of men and women is compared
   with a z-test. The primary family is the single conditions (one test per
   condition, Benjamini-Hochberg within that family); all combinations are
   reported as an exploratory family with their own adjustment.
6. Hand-over rules of three kinds, with at most two readable conditions, are
   written to ``rules/E_by_sex.csv`` for task D (see ``select_rules``):
   the strongest per sex and direction, "synergy" rules whose combination is
   much stronger than either part alone, and sex-specific rules that hold in
   one sex but not the other.

Holdout rows are never read for mining. Run
``python scripts/validate_rules.py --check-only --rules rules/E_by_sex.csv``
to check the hand-over file without seeing holdout results.
"""

from __future__ import annotations

import argparse
import math
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, norm

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402

ROOT = rt.ROOT
OUT_DIR = Path("results/rules_by_sex")
RULE_FILE = Path("rules/E_by_sex.csv")
SEXES = ("男", "女")
SEX_PREFIX = {"男": "M", "女": "F"}
SEX_NAME = {"男": "men", "女": "women"}
MARRIED = rt.Condition("marital_now", ("已婚",))

# Conditions describing the respondent and the marriage. Left out on purpose:
# identifiers, weight, raw age and the outcome (not allowed by rule_tools);
# sex (it defines the population); era and cohort_group (survey timing and a
# second coding of age_group); has_children (determined by children_3);
# ever_divorced, marital_now and attitude (they may follow an affair rather
# than precede it, see docs/rule_validation.md).
ITEM_COLUMNS = (
    "age_group",
    "race",
    "education_3",
    "religion",
    "marriage_happiness",
    "life_happiness",
    "children_3",
    "religiosity_3",
    "work_status",
    "income_3",
    "prestige_3",
    "same_religion",
    "spouse_edu_gap",
)

DEFAULTS = dict(
    min_count=100,  # ~43 expected in the 30% holdout, above task D's 30 minimum
    max_len=3,
    alpha=0.05,
    min_lift=1.2,
    min_gain=2.0,  # percentage points
    per_kind=2,
    handover_max_len=2,
    min_synergy=1.25,
    contrast_p=0.01,
    married_only=True,
)


# ------------------------------------------------------------------ data

def load_discovery(root: Path = ROOT, dataset: str = "full") -> pd.DataFrame:
    frame = rt.attach_split(rt.load_gss(dataset, root), rt.load_split(root))
    return frame[frame["split"] == "discovery"].reset_index(drop=True)


def item_matrix(frame: pd.DataFrame, columns=ITEM_COLUMNS) -> tuple[np.ndarray, list[tuple[str, str]]]:
    """Boolean respondents x items matrix; blank cells give no item."""
    items, blocks = [], []
    for column in columns:
        for label in sorted(frame[column].dropna().astype(str).unique()):
            items.append((column, label))
            blocks.append((frame[column].astype(str) == label).to_numpy() & frame[column].notna().to_numpy())
    matrix = np.column_stack(blocks) if blocks else np.zeros((len(frame), 0), bool)
    return matrix, items


# ------------------------------------------------------------------ mining

def apriori(matrix: np.ndarray, items: list[tuple[str, str]], min_count: int, max_len: int):
    """Frequent itemsets as tuples of item indices, with their row masks.

    Items from the same column are never combined. A k-itemset is only formed
    when all its (k-1)-subsets are frequent (Apriori pruning).
    """
    counts = matrix.sum(axis=0)
    level = {(i,): matrix[:, i] for i in range(len(items)) if counts[i] >= min_count}
    frequent = dict(level)
    for size in range(2, max_len + 1):
        keys = sorted(level)
        nxt = {}
        for a_pos, a in enumerate(keys):
            for b in keys[a_pos + 1:]:
                if a[:-1] != b[:-1]:
                    break
                cand = a + (b[-1],)
                if len({items[i][0] for i in cand}) < len(cand):
                    continue
                if any(sub not in level for sub in combinations(cand, size - 1)):
                    continue
                mask = level[a] & matrix[:, b[-1]]
                if mask.sum() >= min_count:
                    nxt[cand] = mask
        if not nxt:
            break
        frequent.update(nxt)
        level = nxt
    return frequent


def bh_adjust(p: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg q-values."""
    p = np.asarray(p, dtype=float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out


def itemset_text(itemset, items) -> str:
    return " & ".join(f"{items[i][0]}={items[i][1]}" for i in itemset)


def score_itemsets(frequent: dict, items, y: np.ndarray) -> pd.DataFrame:
    n_all, pos_all = len(y), int(y.sum())
    base = pos_all / n_all
    rows = []
    for itemset, mask in frequent.items():
        n = int(mask.sum())
        pos = int(y[mask].sum())
        rest_n, rest_pos = n_all - n, pos_all - pos
        rate = pos / n
        table = [[pos, n - pos], [rest_pos, rest_n - rest_pos]]
        direction = "risk" if rate >= base else "protective"
        alternative = "greater" if direction == "risk" else "less"
        p = fisher_exact(table, alternative=alternative)[1]
        low, high = rt.wilson_interval(rate, n)
        rows.append(dict(
            key=itemset, length=len(itemset), antecedent=itemset_text(itemset, items),
            n=n, affairs=pos, support=n / n_all, confidence=rate,
            rate_low=low, rate_high=high, base_rate=base, lift=rate / base,
            direction=direction, p_value=p,
        ))
    return pd.DataFrame(rows)


def mark_productive(table: pd.DataFrame, frequent: dict, y: np.ndarray,
                    min_gain: float, alpha: float) -> pd.Series:
    """True if every condition in the rule earns its place.

    For a rule with k conditions, each shorter rule it extends must have a rate
    at least ``min_gain`` points closer to the base rate, and for each of its
    (k-1)-condition parents a one-sided Fisher test must show that the
    respondents the extra condition adds (parent but not rule) differ in the
    claimed direction (p < alpha). This is the "productive rule" filter of
    Webb (2007), which removes combinations that only borrow the strength of
    one of their parts.
    """
    rate = dict(zip(table["key"], table["confidence"]))
    gain = min_gain / 100
    flags = []
    for key, r, direction in zip(table["key"], table["confidence"], table["direction"]):
        ok = True
        for size in range(1, len(key)):
            for sub in combinations(key, size):
                parent = rate.get(sub)
                if parent is None:
                    continue
                if direction == "risk" and not (r >= parent + gain):
                    ok = False
                if direction == "protective" and not (r <= parent - gain):
                    ok = False
        if ok and len(key) > 1:
            mask = frequent[key]
            pos, n = int(y[mask].sum()), int(mask.sum())
            alternative = "greater" if direction == "risk" else "less"
            for sub in combinations(key, len(key) - 1):
                rest = frequent[sub] & ~mask
                rest_pos, rest_n = int(y[rest].sum()), int(rest.sum())
                table2 = [[pos, n - pos], [rest_pos, rest_n - rest_pos]]
                if fisher_exact(table2, alternative=alternative)[1] >= alpha:
                    ok = False
                    break
        flags.append(ok)
    return pd.Series(flags, index=table.index)


def mine_sex(frame: pd.DataFrame, sex: str, params: dict) -> pd.DataFrame:
    part = frame[frame["sex"] == sex].reset_index(drop=True)
    matrix, items = item_matrix(part)
    frequent = apriori(matrix, items, params["min_count"], params["max_len"])
    y = part[rt.TARGET].to_numpy()
    table = score_itemsets(frequent, items, y)
    table.insert(0, "sex", sex)
    table["productive"] = mark_productive(table, frequent, y, params["min_gain"], params["alpha"])
    return table


# Labels that mix different situations and cannot be read as one condition.
AMBIGUOUS_LABELS = (
    ("income_3", "無收入或未回答"),  # no income OR did not answer
    ("work_status", "其他"),
    ("race", "其他"),
    ("religion", "其他宗教"),
)
KINDS = {
    "strongest": "S",   # strongest evidence in each sex and direction
    "synergy": "X",     # the combination is much stronger than either part alone
    "sex_specific": "G",  # holds in one sex but not in the other
}


def _readable(antecedent: str) -> bool:
    return not any(f"{column}={label}" in antecedent.split(" & ") for column, label in AMBIGUOUS_LABELS)


def _strong(table: pd.DataFrame, params: dict) -> pd.Series:
    return (
        ((table["direction"] == "risk") & (table["lift"] >= params["min_lift"]))
        | ((table["direction"] == "protective") & (table["lift"] <= 1 / params["min_lift"]))
    )


def add_synergy(table: pd.DataFrame) -> pd.DataFrame:
    """Rate of the rule divided by the rate of its strongest single condition.

    Risk: > 1 means the combination is riskier than any of its parts alone;
    protective: < 1 means it is safer than any part alone.
    """
    single = {(sex, a): r for sex, a, r in
              zip(table["sex"], table["antecedent"], table["confidence"]) if " & " not in a}
    best = []
    for sex, antecedent, direction in zip(table["sex"], table["antecedent"], table["direction"]):
        rates = [single.get((sex, part), np.nan) for part in antecedent.split(" & ")]
        best.append(np.nanmax(rates) if direction == "risk" else np.nanmin(rates))
    out = table.copy()
    out["best_part_rate"] = best
    out["synergy"] = out["confidence"] / out["best_part_rate"]
    return out


def select_rules(table: pd.DataFrame, contrasts: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Pick hand-over rules of three kinds, all from the discovery split.

    Every rule must be FDR-significant (q < alpha), productive, strong enough
    (lift >= min_lift or <= 1/min_lift), have at most ``handover_max_len``
    conditions, and use no ambiguous label. Then, per sex:

    - ``strongest``: per direction, the ``per_kind`` rules with the best
      conservative lift (Wilson lower bound for risk, upper bound for
      protective, relative to the base rate), so a strong rule on few
      respondents does not outrank a slightly weaker rule on many.
    - ``synergy`` (two conditions only): per direction, the ``per_kind`` rules
      whose rate is furthest beyond their strongest single condition
      (synergy >= ``min_synergy`` for risk, <= 1/``min_synergy`` for protective).
    - ``sex_specific``: rules whose rate ratio differs between men and women in
      the contrast (p < ``contrast_p``) and that are strong in this sex while
      the other sex shows no such effect: for a risk rule the other sex's lift
      is below 1.1, for a protective rule above 1/1.1 (no effect or the
      opposite one). Up to ``per_kind`` per sex.

    The same conditions are never handed over twice for one sex.
    """
    table = add_synergy(table)
    ok = passes_filters(table, params)
    pool = table[ok].copy()
    pool["strength"] = np.where(pool["direction"] == "risk",
                                pool["rate_low"] / pool["base_rate"],
                                pool["base_rate"] / pool["rate_high"])
    pool["kind"] = ""
    chosen: list[int] = []
    taken: set[tuple[str, str]] = set()

    def take(rows: pd.DataFrame, kind: str, limit: int) -> None:
        picked = 0
        for index, row in rows.iterrows():
            if picked == limit:
                break
            if (row["sex"], row["antecedent"]) in taken:
                continue
            taken.add((row["sex"], row["antecedent"]))
            pool.at[index, "kind"] = kind
            chosen.append(index)
            picked += 1

    k = params["per_kind"]
    for sex in SEXES:
        for direction in ("risk", "protective"):
            part = pool[(pool["sex"] == sex) & (pool["direction"] == direction)]
            take(part.sort_values(["strength", "n"], ascending=False), "strongest", k)
            syn = part[part["length"] == 2]
            syn = syn[syn["synergy"] >= params["min_synergy"]] if direction == "risk" \
                else syn[syn["synergy"] <= 1 / params["min_synergy"]]
            with np.errstate(divide="ignore"):
                syn = syn.assign(_s=np.abs(np.log(syn["synergy"])))
            take(syn.sort_values(["_s", "n"], ascending=False), "synergy", k)

    if len(contrasts):
        other = {"男": "women", "女": "men"}
        flagged = contrasts[(contrasts["p_value"] < params["contrast_p"])
                            & (contrasts["length"] <= params["handover_max_len"])]
        for sex in SEXES:
            this, that = ("men", "women") if sex == "男" else ("women", "men")
            risk_ok = flagged.loc[flagged[f"lift_{that}"] < 1.1, "antecedent"]
            prot_ok = flagged.loc[flagged[f"lift_{that}"] > 1 / 1.1, "antecedent"]
            quiet = flagged
            rows = pool[(pool["sex"] == sex) & (
                ((pool["direction"] == "risk") & pool["antecedent"].isin(risk_ok))
                | ((pool["direction"] == "protective") & pool["antecedent"].isin(prot_ok)))]
            order = quiet.set_index("antecedent")["p_value"]
            rows = rows.assign(_p=rows["antecedent"].map(order)).sort_values(["_p", "n"], ascending=[True, False])
            take(rows, "sex_specific", k)

    out = pool.loc[chosen]
    kind_order = {kind: i for i, kind in enumerate(KINDS)}
    sex_order = {sex: i for i, sex in enumerate(SEXES)}
    out = out.assign(_k=out["kind"].map(kind_order), _sx=out["sex"].map(sex_order),
                     _d=(out["direction"] != "risk").astype(int))
    return out.sort_values(["_sx", "_k", "_d"], kind="mergesort").drop(columns=["_k", "_sx", "_d"])


def contrast(tables: dict[str, pd.DataFrame], frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Compare each shared itemset's rate ratio between men and women."""
    men, women = tables["男"].set_index("antecedent"), tables["女"].set_index("antecedent")
    shared = men.index.intersection(women.index)
    totals = {s: (len(f), int(f[rt.TARGET].sum())) for s, f in frames.items()}
    rows = []
    for antecedent in shared:
        stats = {}
        for sex, t in (("男", men), ("女", women)):
            n, pos = int(t.at[antecedent, "n"]), int(t.at[antecedent, "affairs"])
            n_all, pos_all = totals[sex]
            rest_n, rest_pos = n_all - n, pos_all - pos
            if min(pos, rest_pos) == 0:
                stats = None
                break
            rr = (pos / n) / (rest_pos / rest_n)
            se2 = 1 / pos - 1 / n + 1 / rest_pos - 1 / rest_n
            stats[sex] = (t.at[antecedent, "confidence"], t.at[antecedent, "lift"], math.log(rr), se2, n)
        if stats is None:
            continue
        diff = stats["男"][2] - stats["女"][2]
        z = diff / math.sqrt(stats["男"][3] + stats["女"][3])
        rows.append(dict(
            antecedent=antecedent, length=antecedent.count(" & ") + 1,
            n_men=stats["男"][4], rate_men=stats["男"][0], lift_men=stats["男"][1],
            n_women=stats["女"][4], rate_women=stats["女"][0], lift_women=stats["女"][1],
            rate_ratio_men=math.exp(stats["男"][2]), rate_ratio_women=math.exp(stats["女"][2]),
            ratio_of_ratios=math.exp(diff), z=z, p_value=2 * norm.sf(abs(z)),
        ))
    out = pd.DataFrame(rows)
    if len(out):
        out["q_value"] = bh_adjust(out["p_value"].to_numpy())
        single = out["length"] == 1
        out["q_single"] = np.nan
        out.loc[single, "q_single"] = bh_adjust(out.loc[single, "p_value"].to_numpy())
        out = out.sort_values(["length", "p_value"], kind="mergesort").reset_index(drop=True)
    return out


# ------------------------------------------------------------------ outputs

def population_text(sex: str, married_only: bool) -> str:
    text = f"sex={sex}"
    return f"{text} & {MARRIED.text()}" if married_only else text


def rule_file(selected: pd.DataFrame, contrasts: pd.DataFrame, married_only: bool = True) -> pd.DataFrame:
    contrast_by = contrasts.set_index("antecedent") if len(contrasts) else pd.DataFrame()
    rows, counters = [], {}
    for row in selected.itertuples():
        tag = f"{SEX_PREFIX[row.sex]}{KINDS[row.kind]}"
        counters[tag] = counters.get(tag, 0) + 1
        note = (f"[{row.kind}] mined on {'currently married ' if married_only else ''}{SEX_NAME[row.sex]} "
                f"in the discovery split: n={row.n}, rate={row.confidence:.3f}, lift={row.lift:.2f}, "
                f"FDR q={row.q_value:.1e}")
        if row.kind == "synergy":
            note += f"; best single condition rate={row.best_part_rate:.3f} (synergy {row.synergy:.2f})"
        if row.kind == "sex_specific" and row.antecedent in contrast_by.index:
            c = contrast_by.loc[row.antecedent]
            note += (f"; other sex lift={c['lift_women'] if row.sex == '男' else c['lift_men']:.2f}, "
                     f"contrast p={c['p_value']:.1e}")
        rows.append(dict(rule_id=f"E-{tag}{counters[tag]:02d}", source="E", direction=row.direction,
                         antecedent=row.antecedent, population=population_text(row.sex, married_only),
                         note=note))
    return pd.DataFrame(rows, columns=list(rt.RULE_FILE_COLUMNS))


def mine_all(discovery: pd.DataFrame, params: dict) -> dict:
    """Mine, adjust, contrast and select on one (already filtered) discovery frame."""
    frames = {sex: discovery[discovery["sex"] == sex] for sex in SEXES}
    tables = {sex: mine_sex(discovery, sex, params) for sex in SEXES}
    candidates = pd.concat(tables.values(), ignore_index=True)
    candidates["q_value"] = bh_adjust(candidates["p_value"].to_numpy())
    for sex in SEXES:
        tables[sex] = candidates[candidates["sex"] == sex].reset_index(drop=True)
    contrasts = contrast(tables, frames)
    selected = select_rules(candidates, contrasts, params)
    return dict(frames=frames, tables=tables, candidates=candidates,
                contrasts=contrasts, selected=selected)


def passes_filters(candidates: pd.DataFrame, params: dict) -> pd.Series:
    """The per-rule criteria of ``select_rules`` (before ranking and picking)."""
    return (
        (candidates["q_value"] < params["alpha"]) & _strong(candidates, params) & candidates["productive"]
        & (candidates["length"] <= params["handover_max_len"]) & candidates["antecedent"].map(_readable)
    )


def run(root: Path = ROOT, out_dir: Path | None = None, rule_path: Path | None = None,
        params: dict | None = None, figures: bool = True) -> dict:
    params = {**DEFAULTS, **(params or {})}
    out_dir = root / (out_dir or OUT_DIR)
    rule_path = root / (rule_path or RULE_FILE)
    out_dir.mkdir(parents=True, exist_ok=True)

    discovery = load_discovery(root)
    if params["married_only"]:
        discovery = discovery[rt.condition_mask(discovery, (MARRIED,))].reset_index(drop=True)
    mined = mine_all(discovery, params)
    frames, tables, candidates = mined["frames"], mined["tables"], mined["candidates"]
    contrasts, selected = mined["contrasts"], mined["selected"]
    handover = rule_file(selected, contrasts, params["married_only"])

    columns = ["sex", "antecedent", "length", "direction", "n", "affairs", "support",
               "confidence", "rate_low", "rate_high", "base_rate", "lift",
               "p_value", "q_value", "productive"]
    candidates.sort_values(["sex", "p_value"], kind="mergesort")[columns].to_csv(
        out_dir / "candidate_rules.csv", index=False, float_format="%.6g")
    selected[["kind"] + columns + ["best_part_rate", "synergy"]].to_csv(
        out_dir / "selected_rules.csv", index=False, float_format="%.6g")
    contrasts.to_csv(out_dir / "sex_contrast.csv", index=False, float_format="%.6g")
    handover.to_csv(rule_path, index=False, encoding="utf-8", lineterminator="\n")

    summary = dict(
        params=params,
        n={sex: len(f) for sex, f in frames.items()},
        base_rate={sex: float(f[rt.TARGET].mean()) for sex, f in frames.items()},
        candidates={sex: len(t) for sex, t in tables.items()},
        significant={sex: int((t["q_value"] < params["alpha"]).sum()) for sex, t in tables.items()},
        selected=len(selected),
        contrasts=len(contrasts),
        contrasts_single=int((contrasts["length"] == 1).sum()) if len(contrasts) else 0,
        contrasts_single_significant=int((contrasts["q_single"] < params["alpha"]).sum()) if len(contrasts) else 0,
        contrasts_significant=int((contrasts["q_value"] < params["alpha"]).sum()) if len(contrasts) else 0,
    )
    write_report(out_dir / "report.md", summary, selected, contrasts, handover, params)
    if figures:
        import rules_by_sex_figures as figs
        figs.make_figures(selected, contrasts, out_dir, summary)
    return dict(summary=summary, candidates=candidates, selected=selected,
                contrasts=contrasts, handover=handover)


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def write_report(path: Path, summary, selected, contrasts, handover, params) -> None:
    lines = [
        "# Rules by sex (task E)",
        "",
        "Generated by `python scripts/mine_rules_by_sex.py`; do not edit by hand. "
        "Method: [docs/rules_by_sex.md](../../docs/rules_by_sex.md). "
        "All numbers are from the GSS **discovery split** only; holdout results come from task D.",
        "",
        "## Populations",
        "",
        ("Populations are **currently married** respondents (`marital_now=已婚`) of each sex."
         if params["married_only"] else "Populations are all respondents of each sex."),
        "",
        "| Population | Discovery respondents | Affair rate | Candidate itemsets | FDR-significant |",
        "| --- | --- | --- | --- | --- |",
    ]
    for sex in SEXES:
        lines.append(
            f"| {sex} ({SEX_NAME[sex]}) | {summary['n'][sex]:,} | {_pct(summary['base_rate'][sex])} | "
            f"{summary['candidates'][sex]:,} | {summary['significant'][sex]:,} |")
    lines += [
        "",
        f"Settings: at least {params['min_count']} respondents per itemset, up to {params['max_len']} conditions, "
        f"FDR q < {params['alpha']}, lift >= {params['min_lift']} (risk) or <= {1 / params['min_lift']:.2f} "
        f"(protective), each added condition must move the rate by at least {params['min_gain']:g} points.",
        "",
        "## Hand-over rules (`rules/E_by_sex.csv`)",
        "",
        f"At most {params['handover_max_len']} conditions, no ambiguous labels "
        "(`income_3=無收入或未回答`, `work_status=其他`, `race=其他`, `religion=其他宗教`). Kinds: "
        "**strongest** (best conservative lift per sex and direction), "
        f"**synergy** (two conditions, rate at least {params['min_synergy']:g}x beyond the stronger single condition), "
        f"**sex-specific** (men and women differ in the contrast at p < {params['contrast_p']:g}, "
        "and the other sex shows no such effect: lift below 1.1 for a risk rule, above 0.91 for a protective one).",
        "",
        "| ID | Kind | Direction | Conditions | n | Affair rate (95% CI) | Lift | Best single condition | q |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    sel = selected.reset_index(drop=True)
    for rule, row in zip(handover.itertuples(), sel.itertuples()):
        assert rule.antecedent == row.antecedent
        part = "" if row.length == 1 else _pct(row.best_part_rate)
        lines.append(
            f"| {rule.rule_id} | {row.kind} | {rule.direction} | {row.antecedent} | {row.n:,} | "
            f"{_pct(row.confidence)} ({_pct(row.rate_low)}-{_pct(row.rate_high)}) | {row.lift:.2f} | {part} | {row.q_value:.1e} |")
    lines += [
        "",
        "![Selected rules](selected_rules.png)",
        "",
        "## Men versus women (contrast)",
        "",
        "For each condition, the rate ratio (affair rate of those who meet it / of those who do not, "
        "within one sex) is compared between men and women with a z-test on the log ratios. "
        "Ratio of ratios > 1: the condition goes with a larger difference for men; < 1: for women.",
        "",
        f"- Primary family, single conditions: {summary['contrasts_single']} tests, "
        f"{summary['contrasts_single_significant']} differ at FDR q < {params['alpha']}.",
        f"- Exploratory family, every itemset frequent in both sexes (up to {params['max_len']} conditions): "
        f"{summary['contrasts']:,} tests, {summary['contrasts_significant']} differ at FDR q < {params['alpha']}.",
        "",
        "Single conditions, smallest p-value first:",
        "",
        "| Condition | Men: n, rate | Women: n, rate | Rate ratio men | Rate ratio women | Ratio of ratios | p | q |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    top = contrasts[contrasts["length"] == 1].head(10) if len(contrasts) else contrasts
    for row in top.itertuples():
        lines.append(
            f"| {row.antecedent} | {row.n_men:,}, {_pct(row.rate_men)} | {row.n_women:,}, {_pct(row.rate_women)} | "
            f"{row.rate_ratio_men:.2f} | {row.rate_ratio_women:.2f} | {row.ratio_of_ratios:.2f} | "
            f"{row.p_value:.4f} | {row.q_single:.3f} |")
    lines += ["", "![Men versus women](sex_contrast.png)", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--min-count", type=int, default=DEFAULTS["min_count"])
    parser.add_argument("--max-len", type=int, default=DEFAULTS["max_len"])
    parser.add_argument("--alpha", type=float, default=DEFAULTS["alpha"])
    parser.add_argument("--min-lift", type=float, default=DEFAULTS["min_lift"])
    parser.add_argument("--min-gain", type=float, default=DEFAULTS["min_gain"])
    parser.add_argument("--per-kind", type=int, default=DEFAULTS["per_kind"])
    parser.add_argument("--handover-max-len", type=int, default=DEFAULTS["handover_max_len"])
    parser.add_argument("--min-synergy", type=float, default=DEFAULTS["min_synergy"])
    parser.add_argument("--contrast-p", type=float, default=DEFAULTS["contrast_p"])
    parser.add_argument("--all-marital", action="store_true",
                        help="mine on all respondents of each sex, not only the currently married")
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    params = dict(min_count=args.min_count, max_len=args.max_len, alpha=args.alpha,
                  min_lift=args.min_lift, min_gain=args.min_gain, per_kind=args.per_kind,
                  handover_max_len=args.handover_max_len, min_synergy=args.min_synergy,
                  contrast_p=args.contrast_p,
                  married_only=not args.all_marital)
    result = run(params=params, figures=not args.no_figures)
    s = result["summary"]
    print(f"men: {s['n']['男']} discovery respondents, {s['candidates']['男']} itemsets, "
          f"{s['significant']['男']} significant")
    print(f"women: {s['n']['女']} discovery respondents, {s['candidates']['女']} itemsets, "
          f"{s['significant']['女']} significant")
    print(f"hand-over rules: {len(result['handover'])} -> {RULE_FILE}")
    print(f"sex contrasts: {s['contrasts_single_significant']} of {s['contrasts_single']} single conditions, "
          f"{s['contrasts_significant']} of {s['contrasts']} itemsets significant")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
