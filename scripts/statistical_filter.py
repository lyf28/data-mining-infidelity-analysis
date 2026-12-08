
"""Task C: Statistical significance and FDR correction."""

from __future__ import annotations

import time
from functools import lru_cache

import pandas as pd

from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests

import overall_pattern_tools as opt
import rule_tools as rt

ALPHA = 0.05

OUTPUT_DIR = rt.ROOT / "results" / "overall_patterns"

# Fisher's Exact Test
@lru_cache(maxsize=None)
def calculate_pvalue(count, affairs, total, total_affairs):

    a = affairs
    b = count - affairs

    c = total_affairs - affairs
    d = total - count - c

    table = [
        [a, b],
        [c, d],
    ]

    _, p_value = fisher_exact(
        table,
        alternative="two-sided",
    )

    return float(p_value)

# Statistical evaluation
def evaluate_statistics(results, total, total_affairs):

    results = results.copy()

    results["p_value"] = [
        calculate_pvalue(
            int(count),
            int(affairs),
            total,
            total_affairs,
        )
        for count, affairs in zip(
            results["sample_count"],
            results["affair_count"],
        )
    ]

    # Benjamini-Hochberg FDR
    rejected, adjusted, _, _ = multipletests(
        results["p_value"],
        alpha=ALPHA,
        method="fdr_bh",
    )

    results["q_value"] = adjusted
    results["significant"] = rejected

    # Conservative sensitivity analysis
    rejected_by, adjusted_by, _, _ = multipletests(
        results["p_value"],
        alpha=ALPHA,
        method="fdr_by",
    )

    results["q_value_by"] = adjusted_by
    results["significant_by"] = rejected_by

    return results

# Select statistically significant patterns
def select_patterns(results):

    candidates = results[
        (results["length"] >= opt.MIN_LENGTH)
        & (results["significant"])
    ].copy()

    risk = candidates[
        candidates["direction"] == "risk"
    ].sort_values(
        ["lift", "sample_count"],
        ascending=[False, False],
    )

    protective = candidates[
        candidates["direction"] == "protective"
    ].sort_values(
        ["lift", "sample_count"],
        ascending=[True, False],
    )

    return risk, protective

# Save results
def save_results(dataset, results, risk, protective):

    output_path = (
        OUTPUT_DIR / dataset / "statistical_filter"
    )

    output_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    tables = {
        "all_patterns.csv": results,
        "risk_patterns.csv": risk,
        "protective_patterns.csv": protective,
    }

    for filename, table in tables.items():

        table.to_csv(
            output_path / filename,
            index=False,
            encoding="utf-8-sig",
        )

    return output_path

# Main execution
def run(dataset):

    start_time = time.perf_counter()

    data = opt.load_discovery(dataset)

    total = len(data)
    total_affairs = int(data[opt.TARGET].sum())

    results = pd.read_csv(
        OUTPUT_DIR
        / dataset
        / "apriori"
        / "all_patterns.csv"
    )

    original_risk = (
        (results["length"] >= opt.MIN_LENGTH)
        & (results["direction"] == "risk")
    ).sum()

    original_protective = (
        (results["length"] >= opt.MIN_LENGTH)
        & (results["direction"] == "protective")
    ).sum()

    print("\n" + "=" * 60)
    print(f"Dataset: {dataset}")
    print(f"Testing {len(results):,} patterns", flush=True)

    results = evaluate_statistics(
        results,
        total,
        total_affairs,
    )

    risk, protective = select_patterns(results)

    output_path = save_results(
        dataset,
        results,
        risk,
        protective,
    )

    print(f"Total patterns: {len(results):,}")
    print(f"Raw significant: {(results['p_value'] <= ALPHA).sum():,}")
    print(f"BH significant: {results['significant'].sum():,}")
    print(f"BY significant: {results['significant_by'].sum():,}")

    print(f"\nRisk before FDR: {original_risk:,}")
    print(f"Risk after FDR: {len(risk):,}")

    print(f"\nProtective before FDR: {original_protective:,}")
    print(f"Protective after FDR: {len(protective):,}")

    print(f"\nTotal time: {time.perf_counter() - start_time:.4f} seconds")
    print(f"Results saved to: {output_path}")

if __name__ == "__main__":

    for dataset in ("full", "balanced"):
        run(dataset)