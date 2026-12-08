"""Task E: two checks on the marriage-type clusters.

1. Years married. The K-Modes clusters split mainly by life stage, and longer
   marriages have had more time for an affair. A likelihood-ratio test asks
   whether cluster membership still predicts ``had_affair`` once
   ``years_married_group`` is in a logistic model, and a Mantel-Haenszel odds
   ratio compares the lowest-rate cluster with the rest within each
   years-married group.
2. Latent class analysis (LCA). A model-based alternative to K-Modes for
   categorical survey items: each class has its own probability for every
   label of every feature, fitted by EM; the number of classes is chosen by
   BIC. The LCA classes are compared with the K-Modes clusters (adjusted Rand
   index) and by affair rate.

The outcome is never used to fit K-Modes or LCA; it is joined afterwards.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cluster_marriage_types as cm  # noqa: E402
import rule_tools as rt  # noqa: E402

ROOT = rt.ROOT
OUT_DIR = Path("results/clustering_checks")
DEFAULTS = dict(max_classes=6, n_starts=20, seed=2026)
YEARS_ORDER = {  # shortest marriage first, for readable tables
    "fair_1974": ["under_1_year", "1_4_years", "5_7_years", "8_10_years",
                  "over_10_years_oldest_child_under_12", "over_10_years_oldest_child_12_17",
                  "over_10_years_oldest_child_18_plus"],
    "aer_1969": ["up_to_3_months", "4_6_months", "6_12_months", "1_2_years", "3_5_years",
                 "6_8_years", "9_11_years", "12_plus_years"],
}


# ------------------------------------------------------------------ years married

def _loglik(x: np.ndarray, y: np.ndarray) -> float:
    model = LogisticRegression(C=np.inf, max_iter=5000)  # unpenalised
    model.fit(x, y)
    p = np.clip(model.predict_proba(x)[:, 1], 1e-12, 1 - 1e-12)
    return float((y * np.log(p) + (1 - y) * np.log(1 - p)).sum())


def lr_test(control: pd.Series, cluster: pd.Series, y: np.ndarray) -> dict:
    """Does ``cluster`` add to a logistic model that already has ``control``?"""
    base = pd.get_dummies(control.astype(str), drop_first=True, dtype=float)
    full = pd.concat([base, pd.get_dummies(cluster.astype(str), prefix="c", drop_first=True, dtype=float)], axis=1)
    ll0, ll1 = _loglik(base.to_numpy(), y), _loglik(full.to_numpy(), y)
    df = full.shape[1] - base.shape[1]
    stat = 2 * (ll1 - ll0)
    return dict(lr_stat=stat, df=df, p_value=float(chi2.sf(stat, df)))


def mantel_haenszel(exposed: np.ndarray, y: np.ndarray, strata: pd.Series) -> dict:
    """MH odds ratio of exposed vs not, and the crude odds ratio."""
    num = den = 0.0
    for _, idx in strata.groupby(strata.astype(str)).groups.items():
        e, o = exposed[idx], y[idx]
        a, b = ((e == 1) & (o == 1)).sum(), ((e == 1) & (o == 0)).sum()
        c, d = ((e == 0) & (o == 1)).sum(), ((e == 0) & (o == 0)).sum()
        n = a + b + c + d
        if n:
            num += a * d / n
            den += b * c / n
    a, b = ((exposed == 1) & (y == 1)).sum(), ((exposed == 1) & (y == 0)).sum()
    c, d = ((exposed == 0) & (y == 1)).sum(), ((exposed == 0) & (y == 0)).sum()
    return dict(crude_or=float(a * d / (b * c)), mh_or=float(num / den) if den else np.nan)


def years_married_check(survey: str, root: Path = ROOT) -> dict:
    assignments = pd.read_csv(root / cm.OUT_DIR / f"{survey}_assignments.csv", index_col="source_row")
    rates = pd.read_csv(root / cm.OUT_DIR / f"{survey}_cluster_rates.csv")
    features = pd.read_csv(root / cm.PROCESSED / f"{survey}_clustering_features.csv", index_col="source_row")
    outcomes = pd.read_csv(root / cm.PROCESSED / f"{survey}_outcomes.csv", index_col="source_row")
    frame = assignments.join(features[["years_married_group"]]).join(outcomes[["had_affair"]]).reset_index(drop=True)
    y = frame["had_affair"].to_numpy()
    lowest = int(rates.loc[rates["affair_rate"].idxmin(), "cluster"])
    test = lr_test(frame["years_married_group"], frame["cluster"], y)
    mh = mantel_haenszel((frame["cluster"] == lowest).to_numpy().astype(int), y, frame["years_married_group"])
    within = (frame.assign(lowest=np.where(frame["cluster"] == lowest, "lowest", "others"))
                   .pivot_table(index="years_married_group", columns="lowest", values="had_affair",
                                aggfunc=["mean", "size"]))
    within.columns = [f"{stat}_{group}" for stat, group in within.columns]
    order = [g for g in YEARS_ORDER.get(survey, []) if g in within.index]
    within = within.loc[order + [g for g in within.index if g not in order]]
    return dict(survey=survey, lowest=lowest, **test, **mh, within=within.reset_index())


# ------------------------------------------------------------------ LCA

def lca_fit(x: np.ndarray, k: int, n_levels: list[int], rng: np.random.Generator,
            max_iter: int = 1000, tol: float = 1e-7, smooth: float = 0.1):
    """EM for a latent class model on integer-coded categorical data."""
    n, j = x.shape
    weights = np.full(k, 1 / k)
    theta = [rng.dirichlet(np.ones(levels), size=k) for levels in n_levels]  # k x levels per feature
    onehot = [np.eye(levels)[x[:, f]] for f, levels in enumerate(n_levels)]  # n x levels
    previous = -np.inf
    for _ in range(max_iter):
        log_r = np.log(weights)[None, :] + sum(o @ np.log(t).T for o, t in zip(onehot, theta))
        top = log_r.max(axis=1, keepdims=True)
        loglik = float((top[:, 0] + np.log(np.exp(log_r - top).sum(axis=1))).sum())
        resp = np.exp(log_r - top)
        resp /= resp.sum(axis=1, keepdims=True)
        weights = resp.mean(axis=0)
        theta = [(resp.T @ o + smooth) / (resp.sum(axis=0)[:, None] + smooth * o.shape[1]) for o in onehot]
        if loglik - previous < tol * abs(loglik):
            break
        previous = loglik
    return dict(loglik=loglik, weights=weights, theta=theta, resp=resp)


def lca(x: np.ndarray, k: int, n_starts: int, seed: int) -> dict:
    n_levels = [int(col.max()) + 1 for col in x.T]
    best = None
    for start in range(n_starts):
        fit = lca_fit(x, k, n_levels, np.random.default_rng([seed, k, start]))
        if best is None or fit["loglik"] > best["loglik"]:
            best = fit
    params = (k - 1) + k * sum(levels - 1 for levels in n_levels)
    best["bic"] = -2 * best["loglik"] + params * np.log(len(x))
    best["n_params"] = params
    assign = best["resp"].argmax(axis=1)
    order = np.argsort(-np.bincount(assign, minlength=k), kind="mergesort")
    mapping = np.empty_like(order)
    mapping[order] = np.arange(k)
    best["assign"] = mapping[assign]
    best["entropy"] = 1 - (-(best["resp"] * np.log(np.clip(best["resp"], 1e-12, 1))).sum()) / (len(x) * np.log(k)) \
        if k > 1 else 1.0
    return best


def lca_check(survey: str, params: dict, root: Path = ROOT) -> dict:
    schema_features = cm.MARRIAGE_FEATURES[survey]
    features = pd.read_csv(root / cm.PROCESSED / f"{survey}_clustering_features.csv", index_col="source_row")
    outcomes = pd.read_csv(root / cm.PROCESSED / f"{survey}_outcomes.csv", index_col="source_row")
    used = features[schema_features]
    x, labels = cm.encode(used)
    fits = {k: lca(x, k, params["n_starts"], params["seed"]) for k in range(1, params["max_classes"] + 1)}
    selection = pd.DataFrame([dict(k=k, loglik=f["loglik"], n_params=f["n_params"], bic=f["bic"],
                                   entropy=f["entropy"], smallest_share=np.bincount(f["assign"]).min() / len(x))
                              for k, f in fits.items()])
    k = int(selection.loc[selection["bic"].idxmin(), "k"])
    best = fits[k]
    kmodes = pd.read_csv(root / cm.OUT_DIR / f"{survey}_assignments.csv", index_col="source_row").loc[used.index, "cluster"]
    y = outcomes.loc[used.index, "had_affair"].to_numpy()
    rows = []
    for c in range(k):
        member = best["assign"] == c
        rate = y[member].mean()
        low, high = rt.wilson_interval(rate, int(member.sum()))
        modes = {f: labels[j][int(best["theta"][j][c].argmax())] for j, f in enumerate(schema_features)}
        rows.append(dict(lca_class=c + 1, n=int(member.sum()), share=member.mean(), affair_rate=rate,
                         rate_low=low, rate_high=high, **{f"mode_{f}": v for f, v in modes.items()}))
    classes = pd.DataFrame(rows)
    crosstab = pd.crosstab(pd.Series(best["assign"] + 1, name="lca_class"), pd.Series(kmodes.to_numpy(), name="kmodes_cluster"))
    return dict(survey=survey, k=k, selection=selection, classes=classes, crosstab=crosstab,
                ari=float(adjusted_rand_score(kmodes.to_numpy(), best["assign"])),
                kmodes_k=int(kmodes.max()))


# ------------------------------------------------------------------ outputs

def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def write_outputs(ym: dict, lc: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Clustering checks (task E)",
        "",
        "Generated by `python scripts/cluster_checks.py`; do not edit by hand. "
        "Method: [docs/clustering.md](../../docs/clustering.md#checks).",
        "",
        "## 1. Is the cluster difference only years married?",
        "",
        "Likelihood-ratio test: does cluster membership improve a logistic model of `had_affair` that already "
        "contains `years_married_group`? Mantel-Haenszel odds ratio: the lowest-rate cluster against all others, "
        "within years-married groups.",
        "",
        "| Survey | Lowest-rate cluster | LR statistic (df) | p | Crude odds ratio | Odds ratio within years-married groups |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for survey, r in ym.items():
        lines.append(f"| {survey} | {r['lowest']} | {r['lr_stat']:.1f} ({r['df']}) | {r['p_value']:.2g} | "
                     f"{r['crude_or']:.2f} | {r['mh_or']:.2f} |")
        r["within"].to_csv(out / f"{survey}_within_years_married.csv", index=False, float_format="%.6g")
    lines += ["", "Affair rate of the lowest-rate cluster and of the others, per years-married group "
              "(blank: no respondents in that cell):", ""]
    for survey, r in ym.items():
        lines += [f"**{survey}**", "", "| Years married | Lowest-rate cluster: n, rate | Others: n, rate |",
                  "| --- | --- | --- |"]
        for row in r["within"].itertuples():
            def cell(group):
                n = getattr(row, f"size_{group}", np.nan)
                rate = getattr(row, f"mean_{group}", np.nan)
                return "" if not n == n or n == 0 else f"{int(n):,}, {_pct(rate)}"
            lines.append(f"| {row.years_married_group} | {cell('lowest')} | {cell('others')} |")
        lines.append("")
    lines += ["## 2. Latent class analysis", "",
              "Classes fitted by EM (20 starts each), number of classes by BIC; entropy near 1 means "
              "respondents are clearly assigned to one class.", ""]
    for survey, r in lc.items():
        r["selection"].to_csv(out / f"{survey}_lca_selection.csv", index=False, float_format="%.6g")
        r["classes"].to_csv(out / f"{survey}_lca_classes.csv", index=False, float_format="%.6g")
        lines += [f"### {survey}", "", "| Classes | Log-likelihood | Parameters | BIC | Entropy | Smallest class |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for row in r["selection"].itertuples():
            mark = " **(chosen)**" if row.k == r["k"] else ""
            lines.append(f"| {row.k}{mark} | {row.loglik:,.1f} | {row.n_params} | {row.bic:,.1f} | "
                         f"{row.entropy:.2f} | {_pct(row.smallest_share)} |")
        mode_cols = [c for c in r["classes"].columns if c.startswith("mode_")]
        lines += ["", "Most likely label of each feature per class:", "",
                  "| Class | Size | " + " | ".join(c[5:] for c in mode_cols) + " | Affair rate (95% CI) |",
                  "| --- | --- |" + " --- |" * len(mode_cols) + " --- |"]
        for row in r["classes"].itertuples():
            modes = " | ".join(str(getattr(row, c)) for c in mode_cols)
            lines.append(f"| {row.lca_class} | {row.n:,} ({_pct(row.share)}) | {modes} | "
                         f"{_pct(row.affair_rate)} ({_pct(row.rate_low)}-{_pct(row.rate_high)}) |")
        lines += ["", f"Agreement with the {r['kmodes_k']} K-Modes clusters: adjusted Rand index {r['ari']:.2f}.", "",
                  "| LCA class \\ K-Modes cluster | " + " | ".join(str(c) for c in r["crosstab"].columns) + " |",
                  "| --- |" + " --- |" * len(r["crosstab"].columns)]
        for cls, row in r["crosstab"].iterrows():
            lines.append(f"| {cls} | " + " | ".join(f"{v:,}" for v in row) + " |")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def run(root: Path = ROOT, out_dir: Path | None = None, params: dict | None = None) -> tuple[dict, dict]:
    params = {**DEFAULTS, **(params or {})}
    ym = {s: years_married_check(s, root) for s in cm.SURVEYS}
    lc = {s: lca_check(s, params, root) for s in cm.SURVEYS}
    write_outputs(ym, lc, root / (out_dir or OUT_DIR))
    return ym, lc


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--max-classes", type=int, default=DEFAULTS["max_classes"])
    parser.add_argument("--n-starts", type=int, default=DEFAULTS["n_starts"])
    parser.add_argument("--seed", type=int, default=DEFAULTS["seed"])
    args = parser.parse_args(argv)
    ym, lc = run(params=dict(max_classes=args.max_classes, n_starts=args.n_starts, seed=args.seed))
    for s in cm.SURVEYS:
        print(f"{s}: LR p={ym[s]['p_value']:.2g}, MH OR={ym[s]['mh_or']:.2f} (crude {ym[s]['crude_or']:.2f}); "
              f"LCA k={lc[s]['k']}, ARI vs K-Modes {lc[s]['ari']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
