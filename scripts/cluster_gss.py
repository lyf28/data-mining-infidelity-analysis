"""Cluster GSS married respondents into marriage types (follow-up to task E).

Task E clustered only the 1969 and 1974 magazine surveys (601 and 6,366
people, five coarse features). Those clusters were weak (silhouette about
0.2) and turned out to be life stages. This script asks the same question
with the GSS, which has more people and richer features: marriage and life
happiness, attitude toward extramarital sex, church attendance, work,
income, occupational prestige, education and children.

Method, kept close to task E so the two can be compared:

- Respondents: currently married (``marital_now`` = 已婚) with an answer on
  every feature. The attitude item was asked of about half the sample, so
  this keeps about 9,000 people.
- K-Modes on the discovery split only; k from 2 to ``--max-k`` by the mean
  silhouette (Hamming distance) among solutions whose smallest cluster holds
  at least ``--min-share``; best of ``--n-init`` random starts.
- The holdout split is assigned to the nearest discovery centre, and the
  affair rates reported are the holdout rates, as for the rules.
- Sex, age, era, cohort, race and divorce history are not features; each
  cluster's mix of them is reported afterwards. ``had_affair`` is joined only
  after fitting.
- Checks: bootstrap stability (adjusted Rand index); a likelihood-ratio test
  of whether the clusters add to marriage happiness, sex and age group; and
  holdout AUC of the cluster against marriage happiness alone.

K-Modes, the silhouette, the Rand index and the logistic fit are written out
with numpy, so the script runs without scikit-learn.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2, chi2_contingency

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402

ROOT = rt.ROOT
OUT_DIR = Path("results/clustering_gss")
FIGURE = Path("reports/figures/final/12_gss_clusters.png")
FEATURE_SETS = {
    # Everything the GSS offers about the person and the marriage.
    "all": ["marriage_happiness", "life_happiness", "attitude", "religiosity_3",
            "work_status", "income_3", "prestige_3", "education_3", "children_3"],
    # Only how the marriage and life feel, and values.
    "values": ["marriage_happiness", "life_happiness", "attitude", "religiosity_3"],
}
FEATURES = FEATURE_SETS["all"]  # respondents must answer all of these
DESCRIBE = ["sex", "age_group", "era", "cohort_group", "race", "religion", "ever_divorced"]
CONTROLS = ["marriage_happiness", "sex", "age_group"]
DEFAULTS = dict(max_k=6, n_init=20, min_share=0.05, n_boot=30, seed=2026)


# ------------------------------------------------------------------ data

def married(root: Path = ROOT) -> pd.DataFrame:
    gss = rt.attach_split(rt.load_gss("full", root), rt.load_split(root))
    frame = gss[gss["marital_now"] == "已婚"].dropna(subset=FEATURES)
    return frame.reset_index(drop=True)


def encode(frame: pd.DataFrame, features=FEATURES) -> tuple[np.ndarray, list[list[str]]]:
    """Integer codes per feature, with categories fixed over the whole frame."""
    codes, labels = [], []
    for column in features:
        cat = pd.Categorical(frame[column].astype(str))
        codes.append(cat.codes.astype(np.int16))
        labels.append(list(cat.categories))
    return np.column_stack(codes), labels


# ------------------------------------------------------------------ K-Modes (as in task E)

def _distance(x: np.ndarray, centres: np.ndarray) -> np.ndarray:
    return (x[:, None, :] != centres[None, :, :]).sum(axis=2)


def kmodes_once(x: np.ndarray, k: int, n_levels: list[int], rng: np.random.Generator, max_iter: int = 100):
    unique = np.unique(x, axis=0)
    centres = unique[rng.choice(len(unique), size=k, replace=False)]
    assign = np.full(len(x), -1)
    for _ in range(max_iter):
        new = _distance(x, centres).argmin(axis=1)
        if np.array_equal(new, assign):
            break
        assign = new
        for c in range(k):
            members = x[assign == c]
            if len(members) == 0:
                members = x[rng.integers(len(x))][None, :]
            for j, levels in enumerate(n_levels):
                centres[c, j] = np.bincount(members[:, j], minlength=levels).argmax()
    distance = _distance(x, centres)
    assign = distance.argmin(axis=1)
    return assign, centres, int(distance[np.arange(len(x)), assign].sum())


def kmodes(x: np.ndarray, k: int, n_init: int, seed: int, n_levels: list[int]):
    """Best of ``n_init`` starts; clusters numbered by size, largest first."""
    best = None
    for start in range(n_init):
        result = kmodes_once(x, k, n_levels, np.random.default_rng([seed, k, start]))
        if best is None or result[2] < best[2]:
            best = result
    assign, centres, cost = best
    order = np.argsort(-np.bincount(assign, minlength=k), kind="mergesort")
    mapping = np.empty_like(order)
    mapping[order] = np.arange(k)
    return mapping[assign], centres[order], cost


# ------------------------------------------------------------------ scores

def one_hot(x: np.ndarray, n_levels: list[int]) -> np.ndarray:
    offsets = np.concatenate([[0], np.cumsum(n_levels)[:-1]])
    out = np.zeros((len(x), sum(n_levels)), dtype=np.float32)
    out[np.arange(len(x))[:, None], x + offsets] = 1
    return out


def silhouette(x: np.ndarray, assign: np.ndarray, n_levels: list[int]) -> float:
    """Exact mean silhouette with Hamming distance (count of differing features).

    distance(i, j) = p - <h_i, h_j> for one-hot rows h, so the summed distance
    from i to cluster c is p * n_c - <h_i, sum of h over c>.
    """
    h = one_hot(x, n_levels)
    p, k = x.shape[1], assign.max() + 1
    sizes = np.bincount(assign, minlength=k)
    sums = np.stack([h[assign == c].sum(axis=0) for c in range(k)])
    total = p * sizes[None, :] - h @ sums.T  # n x k summed distances
    own = sizes[assign]
    a = total[np.arange(len(x)), assign] / np.maximum(own - 1, 1)
    other = total / sizes[None, :]
    other[np.arange(len(x)), assign] = np.inf
    b = other.min(axis=1)
    s = np.where(own > 1, (b - a) / np.maximum(np.maximum(a, b), 1e-12), 0.0)
    return float(s.mean())


def adjusted_rand(a: np.ndarray, b: np.ndarray) -> float:
    table = pd.crosstab(a, b).to_numpy()
    comb = lambda v: v * (v - 1) / 2  # noqa: E731
    index = comb(table).sum()
    rows, cols, n = comb(table.sum(axis=1)).sum(), comb(table.sum(axis=0)).sum(), comb(table.sum())
    expected = rows * cols / n
    maximum = (rows + cols) / 2
    return float((index - expected) / (maximum - expected)) if maximum != expected else 1.0


def auc(score: np.ndarray, y: np.ndarray) -> float:
    """Area under the ROC curve (ties count half), via ranks."""
    ranks = pd.Series(score).rank(method="average").to_numpy()
    pos = y == 1
    n1, n0 = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def logistic_loglik(x: np.ndarray, y: np.ndarray, iters: int = 50) -> float:
    """Maximised log-likelihood of an unpenalised logistic model (Newton steps)."""
    x = np.column_stack([np.ones(len(x)), x])
    beta = np.zeros(x.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-x @ beta))
        hessian = x.T @ (x * (p * (1 - p))[:, None]) + 1e-8 * np.eye(x.shape[1])
        step = np.linalg.solve(hessian, x.T @ (y - p))
        beta += step
        if np.abs(step).max() < 1e-10:
            break
    p = np.clip(1 / (1 + np.exp(-x @ beta)), 1e-12, 1 - 1e-12)
    return float((y * np.log(p) + (1 - y) * np.log(1 - p)).sum())


def lr_test(controls: pd.DataFrame, cluster: pd.Series, y: np.ndarray) -> dict:
    """Do the clusters add to a logistic model that already has ``controls``?"""
    base = pd.get_dummies(controls.astype(str), drop_first=True, dtype=float)
    full = pd.concat([base, pd.get_dummies(cluster.astype(str), prefix="c", drop_first=True, dtype=float)], axis=1)
    stat = 2 * (logistic_loglik(full.to_numpy(), y) - logistic_loglik(base.to_numpy(), y))
    df = full.shape[1] - base.shape[1]
    return dict(lr_stat=float(stat), df=int(df), p_value=float(chi2.sf(stat, df)))


# ------------------------------------------------------------------ analysis

def choose_k(x: np.ndarray, n_levels: list[int], params: dict):
    rows, fits = [], {}
    for k in range(2, params["max_k"] + 1):
        fit = kmodes(x, k, params["n_init"], params["seed"], n_levels)
        fits[k] = fit
        sizes = np.bincount(fit[0], minlength=k)
        rows.append(dict(k=k, cost=fit[2], silhouette=silhouette(x, fit[0], n_levels),
                         smallest_share=sizes.min() / len(x), sizes=" / ".join(map(str, sizes))))
    table = pd.DataFrame(rows)
    eligible = table[table["smallest_share"] >= params["min_share"]]
    pick = eligible if len(eligible) else table
    return table, int(pick.loc[pick["silhouette"].idxmax(), "k"]), fits


def stability(x: np.ndarray, k: int, reference: np.ndarray, n_levels: list[int], params: dict) -> np.ndarray:
    rng = np.random.default_rng([params["seed"], 99])
    scores = []
    for b in range(params["n_boot"]):
        sample = x[rng.integers(len(x), size=len(x))]
        _, centres, _ = kmodes(sample, k, max(5, params["n_init"] // 4), params["seed"] + b + 1, n_levels)
        scores.append(adjusted_rand(reference, _distance(x, centres).argmin(axis=1)))
    return np.array(scores)


def rate_table(frame: pd.DataFrame) -> pd.DataFrame:
    base = frame[rt.TARGET].mean()
    rows = []
    for c, part in frame.groupby("cluster"):
        n, rate = len(part), part[rt.TARGET].mean()
        low, high = rt.wilson_interval(rate, n)
        rows.append(dict(cluster=c, n=n, share=n / len(frame), affair_rate=rate,
                         rate_low=low, rate_high=high, lift=rate / base))
    return pd.DataFrame(rows)


def profile(frame: pd.DataFrame, centres: np.ndarray, labels, features) -> pd.DataFrame:
    rows = []
    for c in range(len(centres)):
        members = frame[frame["cluster"] == c + 1]
        for j, column in enumerate(features):
            label = labels[j][centres[c, j]]
            rows.append(dict(cluster=c + 1, feature=column, mode=label,
                             share_in_cluster=float((members[column] == label).mean()),
                             share_overall=float((frame[column] == label).mean())))
    out = pd.DataFrame(rows)
    out["over_representation"] = out["share_in_cluster"] / out["share_overall"]
    return out


def composition(frame: pd.DataFrame, columns) -> pd.DataFrame:
    """Share of every label of each column, per cluster and overall."""
    rows = []
    for column in columns:
        overall = frame[column].value_counts(normalize=True)
        for c, part in frame.groupby("cluster"):
            shares = part[column].value_counts(normalize=True)
            for label in overall.index:
                rows.append(dict(cluster=c, column=column, label=label,
                                 share_in_cluster=float(shares.get(label, 0.0)),
                                 share_overall=float(overall[label])))
    out = pd.DataFrame(rows)
    out["difference_pp"] = 100 * (out["share_in_cluster"] - out["share_overall"])
    return out


def happiness_auc(discovery: pd.DataFrame, holdout: pd.DataFrame, column: str) -> float:
    """Holdout AUC when each person is scored by their group's discovery rate."""
    rates = discovery.groupby(column)[rt.TARGET].mean()
    score = holdout[column].map(rates).fillna(discovery[rt.TARGET].mean()).to_numpy()
    return auc(score, holdout[rt.TARGET].to_numpy())


def analyse(params: dict, features=FEATURES, root: Path = ROOT, frame: pd.DataFrame | None = None) -> dict:
    frame = (married(root) if frame is None else frame).copy()
    x_all, labels = encode(frame, features)
    n_levels = [len(lab) for lab in labels]
    is_disc = (frame["split"] == "discovery").to_numpy()
    x = x_all[is_disc]
    selection, k, fits = choose_k(x, n_levels, params)
    assign, centres, cost = fits[k]
    frame["cluster"] = _distance(x_all, centres).argmin(axis=1) + 1
    assert (frame.loc[is_disc, "cluster"].to_numpy() == assign + 1).all()
    discovery, holdout = frame[is_disc], frame[~is_disc]
    stab = stability(x, k, assign, n_levels, params)

    rates = rate_table(holdout).merge(
        rate_table(discovery)[["cluster", "n", "affair_rate"]].rename(
            columns={"n": "discovery_n", "affair_rate": "discovery_rate"}), on="cluster")
    y = holdout[rt.TARGET].to_numpy()
    counts = pd.crosstab(holdout["cluster"], holdout[rt.TARGET]).to_numpy()
    chi = chi2_contingency(counts)
    checks = dict(
        n=len(frame), n_discovery=len(discovery), n_holdout=len(holdout),
        base_rate_holdout=float(y.mean()), k=k, cost=cost,
        silhouette=float(selection.loc[selection["k"] == k, "silhouette"].iloc[0]),
        ari_median=float(np.median(stab)), ari_min=float(stab.min()), ari_max=float(stab.max()),
        chi2=float(chi[0]), chi2_df=int(chi[2]), chi2_p=float(chi[1]),
        beyond_controls=lr_test(holdout[CONTROLS], holdout["cluster"], y),
        beyond_happiness=lr_test(holdout[["marriage_happiness"]], holdout["cluster"], y),
        auc_cluster=happiness_auc(discovery, holdout, "cluster"),
        auc_marriage_happiness=happiness_auc(discovery, holdout, "marriage_happiness"),
        controls=CONTROLS, features=list(features),
    )
    return dict(frame=frame, selection=selection, k=k, stability=stab, rates=rates,
                features=list(features), profile=profile(frame, centres, labels, features),
                composition=composition(frame, DESCRIBE), checks=checks)


# ------------------------------------------------------------------ outputs

def describe(prof: pd.DataFrame, cluster: int, top: int = 3) -> str:
    part = prof[(prof["cluster"] == cluster) & (prof["over_representation"] > 1.15)]
    part = part.sort_values("over_representation", ascending=False).head(top)
    return "、".join(f"{r.feature}={r.mode}" for r in part.itertuples()) or "接近整體"


def _pct(v: float) -> str:
    return f"{100 * v:.1f}%"


def _section(name: str, r: dict, out: Path) -> list[str]:
    prefix = f"{name}_"
    r["selection"].to_csv(out / f"{prefix}k_selection.csv", index=False, float_format="%.6g")
    r["rates"].to_csv(out / f"{prefix}cluster_rates.csv", index=False, float_format="%.6g")
    r["profile"].to_csv(out / f"{prefix}cluster_profiles.csv", index=False, float_format="%.6g")
    r["composition"].to_csv(out / f"{prefix}cluster_composition.csv", index=False, float_format="%.6g")
    r["frame"][["year", "id", "split", "cluster"]].to_csv(out / f"{prefix}assignments.csv", index=False)

    c, s = r["checks"], r["stability"]
    lines = [
        f"## Feature set `{name}`",
        "",
        f"Features: {', '.join(r['features'])}.",
        "",
        "| k | Total mismatches | Silhouette | Smallest cluster | Sizes (discovery) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in r["selection"].itertuples():
        mark = " **(chosen)**" if row.k == r["k"] else ""
        lines.append(f"| {row.k}{mark} | {row.cost:,} | {row.silhouette:.3f} | {_pct(row.smallest_share)} | {row.sizes} |")
    lines += [
        "",
        f"Stability over {len(s)} bootstrap refits: adjusted Rand index median {c['ari_median']:.2f} "
        f"(range {c['ari_min']:.2f}-{c['ari_max']:.2f}).",
        "",
        f"Holdout affair rate by cluster (overall {_pct(c['base_rate_holdout'])}; chi-square = {c['chi2']:.1f}, "
        f"df = {c['chi2_df']}, p = {c['chi2_p']:.2g}):",
        "",
        "| Cluster | Holdout n | Most over-represented labels | Holdout rate (95% CI) | Lift | Discovery rate |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in r["rates"].itertuples():
        lines.append(f"| {row.cluster} | {row.n:,} ({_pct(row.share)}) | {describe(r['profile'], row.cluster)} | "
                     f"{_pct(row.affair_rate)} ({_pct(row.rate_low)}-{_pct(row.rate_high)}) | {row.lift:.2f} | "
                     f"{_pct(row.discovery_rate)} |")
    bc, bh = c["beyond_controls"], c["beyond_happiness"]
    lines += [
        "",
        "Checks on the holdout:",
        "",
        f"- Clusters added to marriage happiness alone: likelihood ratio {bh['lr_stat']:.1f}, "
        f"df = {bh['df']}, p = {bh['p_value']:.2g}.",
        f"- Clusters added to {', '.join(CONTROLS)}: likelihood ratio {bc['lr_stat']:.1f}, "
        f"df = {bc['df']}, p = {bc['p_value']:.2g}.",
        f"- AUC when scoring by cluster: {c['auc_cluster']:.3f}; by marriage happiness alone: "
        f"{c['auc_marriage_happiness']:.3f}.",
        "",
        "Cluster centres (modal label, share in cluster / share overall):",
        "",
        "| Feature | " + " | ".join(f"Cluster {k}" for k in r["rates"]["cluster"]) + " |",
        "| --- |" + " --- |" * len(r["rates"]),
    ]
    for feature in r["features"]:
        cells = []
        for k in r["rates"]["cluster"]:
            p = r["profile"][(r["profile"]["cluster"] == k) & (r["profile"]["feature"] == feature)].iloc[0]
            cells.append(f"{p['mode']} ({_pct(p['share_in_cluster'])} / {_pct(p['share_overall'])})")
        lines.append(f"| {feature} | " + " | ".join(cells) + " |")
    comp = r["composition"]
    lines += ["", "Composition (not used for clustering), percentage points above (+) or below (-) all married "
              "respondents; differences of 8 points or more:", ""]
    for k in r["rates"]["cluster"]:
        part = comp[(comp["cluster"] == k) & (comp["difference_pp"].abs() >= 8)]
        text = "; ".join(f"{p.column}={p.label} {p.difference_pp:+.0f}" for p in part.itertuples()) or "none"
        lines.append(f"- Cluster {k}: {text}")
    lines.append("")
    return lines


def write_outputs(results: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    first = next(iter(results.values()))["checks"]
    lines = [
        "# GSS marriage types (K-Modes on married respondents)",
        "",
        "Generated by `python scripts/cluster_gss.py`; do not edit by hand. "
        "Explanation: [docs/clustering_gss.md](../../docs/clustering_gss.md).",
        "",
        f"{first['n']:,} currently married respondents who answered all of {', '.join(FEATURES)} "
        f"({first['n_discovery']:,} discovery, {first['n_holdout']:,} holdout). "
        "Clusters are fitted on discovery only; rates and checks use the holdout.",
        "",
        f"![GSS clusters](../../{FIGURE.as_posix()})",
        "",
    ]
    for name, r in results.items():
        lines += _section(name, r, out)
    checks = {name: r["checks"] for name, r in results.items()}
    (out / "checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def run(root: Path = ROOT, out_dir: Path | None = None, params: dict | None = None, figures: bool = True) -> dict:
    params = {**DEFAULTS, **(params or {})}
    frame = married(root)
    results = {name: analyse(params, features, root, frame) for name, features in FEATURE_SETS.items()}
    write_outputs(results, root / (out_dir or OUT_DIR))
    if figures:
        import context_figures as cf
        cf.gss_clusters(results, root / FIGURE)
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for key in ("max_k", "n_init", "n_boot", "seed"):
        parser.add_argument(f"--{key.replace('_', '-')}", type=int, default=DEFAULTS[key])
    parser.add_argument("--min-share", type=float, default=DEFAULTS["min_share"])
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    params = dict(max_k=args.max_k, n_init=args.n_init, min_share=args.min_share,
                  n_boot=args.n_boot, seed=args.seed)
    for name, r in run(params=params, figures=not args.no_figures).items():
        c = r["checks"]
        print(f"{name}: k={c['k']}, silhouette {c['silhouette']:.3f}, ARI median {c['ari_median']:.2f}, "
              f"holdout rates {', '.join(_pct(v) for v in r['rates']['affair_rate'])}, "
              f"AUC cluster {c['auc_cluster']:.3f} vs happiness {c['auc_marriage_happiness']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
