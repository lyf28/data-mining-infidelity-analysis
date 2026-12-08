"""Task E: cluster respondents into marriage types and compare their affair rates.

The 1969 (AER) and 1974 (Fair) surveys are clustered separately with K-Modes,
a k-means analogue for categorical data: distance is the number of features on
which two respondents differ, and each cluster centre is the most common label
of every feature. The outcome is never used for fitting; affair rates are
joined by ``source_row`` only afterwards, as docs/preprocessing.md asks.

Features describe the marriage (``MARRIAGE_FEATURES``): age, years married,
children, marital happiness and religiousness. Education and occupation are
left out by default so the clusters describe marriages rather than social
class; ``--all-features`` uses every default categorical predictor instead.

k is chosen from 2 to ``--max-k`` by the mean silhouette (Hamming distance),
among solutions whose smallest cluster holds at least ``--min-share`` of the
respondents. Each fit keeps the lowest-cost of ``--n-init`` random starts.
Stability is the adjusted Rand index between the chosen solution and fits on
bootstrap resamples (compared on the original respondents).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.metrics import adjusted_rand_score, silhouette_score

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402

ROOT = rt.ROOT
PROCESSED = Path("data/processed")
OUT_DIR = Path("results/clustering")
SURVEYS = ("fair_1974", "aer_1969")
MARRIAGE_FEATURES = {
    "fair_1974": ["age_group", "years_married_group", "children_count_group",
                  "marriage_quality", "religiousness"],
    "aer_1969": ["age_group", "years_married_group", "has_children",
                 "marriage_happiness", "religiousness"],
}
DEFAULTS = dict(max_k=6, n_init=20, min_share=0.05, n_boot=30, seed=2026, all_features=False)


# ------------------------------------------------------------------ K-Modes

def encode(frame: pd.DataFrame) -> tuple[np.ndarray, list[list[str]]]:
    """Integer codes per column and the label list of each column."""
    codes, labels = [], []
    for column in frame.columns:
        cat = pd.Categorical(frame[column].astype(str))
        codes.append(cat.codes.astype(np.int16))
        labels.append(list(cat.categories))
    return np.column_stack(codes), labels


def _modes(x: np.ndarray, assign: np.ndarray, k: int, n_levels: list[int],
           rng: np.random.Generator) -> np.ndarray:
    centres = np.empty((k, x.shape[1]), dtype=x.dtype)
    for c in range(k):
        members = x[assign == c]
        if len(members) == 0:  # re-seed an empty cluster with a random respondent
            members = x[rng.integers(len(x))][None, :]
        for j, levels in enumerate(n_levels):
            centres[c, j] = np.bincount(members[:, j], minlength=levels).argmax()
    return centres


def kmodes_once(x: np.ndarray, k: int, rng: np.random.Generator, max_iter: int = 100):
    n_levels = [int(col.max()) + 1 for col in x.T]
    # Initial centres: k distinct respondent profiles, chosen at random.
    unique = np.unique(x, axis=0)
    centres = unique[rng.choice(len(unique), size=k, replace=False)]
    assign = np.full(len(x), -1)
    for _ in range(max_iter):
        distance = (x[:, None, :] != centres[None, :, :]).sum(axis=2)
        new = distance.argmin(axis=1)
        if np.array_equal(new, assign):
            break
        assign = new
        centres = _modes(x, assign, k, n_levels, rng)
    distance = (x[:, None, :] != centres[None, :, :]).sum(axis=2)
    assign = distance.argmin(axis=1)
    cost = int(distance[np.arange(len(x)), assign].sum())
    return assign, centres, cost


def kmodes(x: np.ndarray, k: int, n_init: int, seed: int):
    """Best of ``n_init`` random starts (lowest total mismatches)."""
    best = None
    for start in range(n_init):
        rng = np.random.default_rng([seed, k, start])
        result = kmodes_once(x, k, rng)
        if best is None or result[2] < best[2]:
            best = result
    return relabel(*best)


def relabel(assign: np.ndarray, centres: np.ndarray, cost: int):
    """Number clusters by size, largest first, so output is stable across runs."""
    order = np.argsort(-np.bincount(assign, minlength=len(centres)), kind="mergesort")
    mapping = np.empty_like(order)
    mapping[order] = np.arange(len(order))
    return mapping[assign], centres[order], cost


# ------------------------------------------------------------------ analysis

def choose_k(x: np.ndarray, params: dict) -> tuple[pd.DataFrame, int, dict]:
    rows, fits = [], {}
    for k in range(2, params["max_k"] + 1):
        assign, centres, cost = kmodes(x, k, params["n_init"], params["seed"])
        fits[k] = (assign, centres, cost)
        sizes = np.bincount(assign, minlength=k)
        sil = silhouette_score(x, assign, metric="hamming") if len(set(assign)) > 1 else np.nan
        rows.append(dict(k=k, cost=cost, silhouette=sil,
                         smallest_share=sizes.min() / len(x), sizes=" / ".join(map(str, sizes))))
    table = pd.DataFrame(rows)
    eligible = table[table["smallest_share"] >= params["min_share"]]
    pick = eligible if len(eligible) else table
    k = int(pick.loc[pick["silhouette"].idxmax(), "k"])
    return table, k, fits


def bootstrap_stability(x: np.ndarray, k: int, reference: np.ndarray, centres_ref, params: dict) -> np.ndarray:
    """ARI between the reference clustering and clusterings fitted on resamples.

    Each resample's centres assign every original respondent, so the two
    partitions cover the same people.
    """
    rng = np.random.default_rng([params["seed"], 99])
    scores = []
    for b in range(params["n_boot"]):
        sample = x[rng.integers(len(x), size=len(x))]
        _, centres, _ = kmodes(sample, k, max(5, params["n_init"] // 4), params["seed"] + b + 1)
        assign = (x[:, None, :] != centres[None, :, :]).sum(axis=2).argmin(axis=1)
        scores.append(adjusted_rand_score(reference, assign))
    return np.array(scores)


def profile(features: pd.DataFrame, assign: np.ndarray, centres: np.ndarray, labels) -> pd.DataFrame:
    """Per cluster and feature: the modal label, its share in the cluster and overall."""
    rows = []
    for c in range(len(centres)):
        members = features[assign == c]
        for j, column in enumerate(features.columns):
            label = labels[j][centres[c, j]]
            rows.append(dict(
                cluster=c + 1, feature=column, mode=label,
                share_in_cluster=float((members[column].astype(str) == label).mean()),
                share_overall=float((features[column].astype(str) == label).mean()),
            ))
    out = pd.DataFrame(rows)
    out["over_representation"] = out["share_in_cluster"] / out["share_overall"]
    return out


def outcome_table(assign: np.ndarray, outcomes: pd.DataFrame, extra: pd.DataFrame | None) -> tuple[pd.DataFrame, dict]:
    y = outcomes["had_affair"].to_numpy()
    base = y.mean()
    rows = []
    for c in range(assign.max() + 1):
        member = assign == c
        n, rate = int(member.sum()), float(y[member].mean())
        low, high = rt.wilson_interval(rate, n)
        row = dict(cluster=c + 1, n=n, share=n / len(y), affairs=int(y[member].sum()),
                   affair_rate=rate, rate_low=low, rate_high=high, lift=rate / base)
        if extra is not None:
            for column in extra.columns:
                for label, share in extra.loc[member, column].value_counts(normalize=True).items():
                    row[f"{column}={label}"] = share
        rows.append(row)
    table = pd.DataFrame(rows)
    contingency = np.array([[int(y[assign == c].sum()), int((assign == c).sum() - y[assign == c].sum())]
                            for c in range(assign.max() + 1)])
    chi2, p, dof, _ = chi2_contingency(contingency)
    return table, dict(base_rate=float(base), chi2=float(chi2), dof=int(dof), p_value=float(p))


def name_cluster(prof: pd.DataFrame, cluster: int, top: int = 3) -> str:
    """A short description: the most over-represented modal labels."""
    part = prof[(prof["cluster"] == cluster) & (prof["over_representation"] > 1.15)]
    part = part.sort_values("over_representation", ascending=False).head(top)
    return ", ".join(f"{r.feature}={r.mode}" for r in part.itertuples()) or "close to the overall profile"


def analyse(survey: str, params: dict, root: Path = ROOT) -> dict:
    schema = json.loads((root / PROCESSED / "affairs_feature_schema.json").read_text(encoding="utf-8"))[survey]
    features = pd.read_csv(root / PROCESSED / schema["features_file"], index_col="source_row")
    outcomes = pd.read_csv(root / PROCESSED / schema["outcomes_file"], index_col="source_row")
    columns = schema["categorical_features"] if params["all_features"] else MARRIAGE_FEATURES[survey]
    if "had_affair" in columns or "affairs" in columns:
        raise ValueError("the outcome must not be a clustering feature")
    used = features[columns]
    x, labels = encode(used)
    selection, k, fits = choose_k(x, params)
    assign, centres, cost = fits[k]
    stability = bootstrap_stability(x, k, assign, centres, params)
    outcomes = outcomes.loc[used.index]  # join after fitting, by source_row
    extra = features[["gender"]] if "gender" in features.columns and "gender" not in columns else None
    rates, test = outcome_table(assign, outcomes, extra)
    prof = profile(used, assign, centres, labels)
    rates.insert(1, "description", [name_cluster(prof, c) for c in rates["cluster"]])
    assignments = pd.DataFrame({"cluster": assign + 1}, index=used.index)
    return dict(survey=survey, features=columns, k=k, cost=cost, selection=selection,
                stability=stability, rates=rates, test=test, profile=prof,
                assignments=assignments, n=len(used))


# ------------------------------------------------------------------ outputs

def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def write_outputs(results: dict, out_dir: Path, params: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Marriage types (task E clustering)",
        "",
        "Generated by `python scripts/cluster_marriage_types.py`; do not edit by hand. "
        "Method: [docs/clustering.md](../../docs/clustering.md).",
        "",
    ]
    for survey, r in results.items():
        r["selection"].to_csv(out_dir / f"{survey}_k_selection.csv", index=False, float_format="%.6g")
        r["rates"].to_csv(out_dir / f"{survey}_cluster_rates.csv", index=False, float_format="%.6g")
        r["profile"].to_csv(out_dir / f"{survey}_cluster_profiles.csv", index=False, float_format="%.6g")
        r["assignments"].to_csv(out_dir / f"{survey}_assignments.csv")
        stab = r["stability"]
        lines += [
            f"## {survey}",
            "",
            f"{r['n']:,} respondents; features: {', '.join(r['features'])}.",
            "",
            "| k | Total mismatches | Silhouette | Smallest cluster | Sizes |",
            "| --- | --- | --- | --- | --- |",
        ]
        for row in r["selection"].itertuples():
            mark = " **(chosen)**" if row.k == r["k"] else ""
            lines.append(f"| {row.k}{mark} | {row.cost:,} | {row.silhouette:.3f} | {_pct(row.smallest_share)} | {row.sizes} |")
        lines += [
            "",
            f"Stability over {len(stab)} bootstrap refits: adjusted Rand index median {np.median(stab):.2f} "
            f"(range {stab.min():.2f}-{stab.max():.2f}).",
            "",
            f"Affair rate by cluster (overall {_pct(r['test']['base_rate'])}; chi-square = {r['test']['chi2']:.1f}, "
            f"df = {r['test']['dof']}, p = {r['test']['p_value']:.2g}):",
            "",
            "| Cluster | Size | Most over-represented labels | Affair rate (95% CI) | Lift |",
            "| --- | --- | --- | --- | --- |",
        ]
        for row in r["rates"].itertuples():
            lines.append(f"| {row.cluster} | {row.n:,} ({_pct(row.share)}) | {row.description} | "
                         f"{_pct(row.affair_rate)} ({_pct(row.rate_low)}-{_pct(row.rate_high)}) | {row.lift:.2f} |")
        gender_cols = [c for c in r["rates"].columns if c.startswith("gender=")]
        if gender_cols:
            lines += ["", "Gender composition (gender was not a clustering feature):", "",
                      "| Cluster | " + " | ".join(gender_cols) + " |",
                      "| --- |" + " --- |" * len(gender_cols)]
            for _, row in r["rates"].iterrows():
                cells = " | ".join(_pct(row[c]) if pd.notna(row[c]) else "0.0%" for c in gender_cols)
                lines.append(f"| {int(row['cluster'])} | {cells} |")
        lines += ["", "Cluster centres (modal label, share in cluster / share overall):", "",
                  "| Feature | " + " | ".join(f"Cluster {c}" for c in r["rates"]["cluster"]) + " |",
                  "| --- |" + " --- |" * len(r["rates"])]
        for feature in r["features"]:
            cells = []
            for c in r["rates"]["cluster"]:
                p = r["profile"][(r["profile"]["cluster"] == c) & (r["profile"]["feature"] == feature)].iloc[0]
                cells.append(f"{p['mode']} ({_pct(p['share_in_cluster'])} / {_pct(p['share_overall'])})")
            lines.append(f"| {feature} | " + " | ".join(cells) + " |")
        lines += ["", f"![Affair rate by cluster]({survey}_clusters.png)", ""]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def run(root: Path = ROOT, out_dir: Path | None = None, params: dict | None = None,
        figures: bool = True, surveys=SURVEYS) -> dict:
    params = {**DEFAULTS, **(params or {})}
    out = root / (out_dir or OUT_DIR)
    results = {survey: analyse(survey, params, root) for survey in surveys}
    write_outputs(results, out, params)
    if figures:
        import clustering_figures as figs
        for survey, r in results.items():
            figs.cluster_figure(r, out / f"{survey}_clusters.png")
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--max-k", type=int, default=DEFAULTS["max_k"])
    parser.add_argument("--n-init", type=int, default=DEFAULTS["n_init"])
    parser.add_argument("--min-share", type=float, default=DEFAULTS["min_share"])
    parser.add_argument("--n-boot", type=int, default=DEFAULTS["n_boot"])
    parser.add_argument("--seed", type=int, default=DEFAULTS["seed"])
    parser.add_argument("--all-features", action="store_true")
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    params = dict(max_k=args.max_k, n_init=args.n_init, min_share=args.min_share,
                  n_boot=args.n_boot, seed=args.seed, all_features=args.all_features)
    results = run(params=params, figures=not args.no_figures)
    for survey, r in results.items():
        rates = ", ".join(f"{_pct(v)}" for v in r["rates"]["affair_rate"])
        print(f"{survey}: k={r['k']}, ARI median {np.median(r['stability']):.2f}, "
              f"affair rate by cluster {rates}, p={r['test']['p_value']:.2g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
