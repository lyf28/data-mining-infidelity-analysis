from __future__ import annotations

import time
from itertools import combinations

import pandas as pd

import overall_pattern_tools as opt
import rule_tools as rt

# Configuration
MIN_IMPROVEMENT = 0.02

OUTPUT_DIR = rt.ROOT / "results" / "overall_patterns"

# Generate all nonempty proper subsets
def generate_subsets(antecedent):

    items = antecedent.split(" & ")

    for length in range(1, len(items)):

        for subset in combinations(items, length):

            yield " & ".join(sorted(subset))

# Evaluate improvement over proper subsets
def evaluate_redundancy(row, rate_lookup):

    subsets = []

    for subset in generate_subsets(row.antecedent):

        if subset not in rate_lookup:
            raise ValueError(f"Missing subset: {subset}")

        subsets.append(
            (subset, rate_lookup[subset])
        )

    if row.direction == "risk":

        best_subset, subset_rate = max(
            subsets,
            key=lambda item: item[1],
        )

        improvement = row.affair_rate - subset_rate

    else:

        best_subset, subset_rate = min(
            subsets,
            key=lambda item: item[1],
        )

        improvement = subset_rate - row.affair_rate

    return {
        "best_subset": best_subset,
        "subset_affair_rate": subset_rate,
        "improvement": improvement,
        "productive": (
            improvement + 1e-12 >= MIN_IMPROVEMENT
        ),
    }

# Redundant pattern pruning
def prune_patterns(results):

    rate_lookup = dict(
        zip(
            results["antecedent"],
            results["affair_rate"],
        )
    )

    candidates = results[
        (results["length"] >= opt.MIN_LENGTH)
        & (results["significant"])
        & (results["direction"].isin(
            ["risk", "protective"]
        ))
    ].copy().reset_index(drop=True)

    if candidates.empty:
        raise ValueError("No candidate patterns found.")

    redundancy_metrics = []

    for row in candidates.itertuples(index=False):

        metrics = evaluate_redundancy(
            row,
            rate_lookup,
        )

        redundancy_metrics.append(metrics)

    redundancy_df = pd.DataFrame(
        redundancy_metrics
    )

    candidates = pd.concat(
        [candidates, redundancy_df],
        axis=1,
    )

    retained = candidates[
        candidates["productive"]
    ].copy()

    risk = retained[
        retained["direction"] == "risk"
    ].sort_values(
        ["lift", "sample_count", "antecedent"],
        ascending=[False, False, True],
    )

    protective = retained[
        retained["direction"] == "protective"
    ].sort_values(
        ["lift", "sample_count", "antecedent"],
        ascending=[True, False, True],
    )

    return candidates, risk, protective

# Save results
def save_results(dataset, candidates, risk, protective):

    output_path = (
        OUTPUT_DIR / dataset / "pruned_patterns"
    )

    output_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    tables = {
        "all_candidates.csv": candidates,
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

# Display results
def print_results(dataset, candidates, risk, protective):

    original_risk = (
        candidates["direction"] == "risk"
    ).sum()

    original_protective = (
        candidates["direction"] == "protective"
    ).sum()

    print("\n" + "=" * 60)
    print(f"Dataset: {dataset}")

    print(
        f"Minimum improvement: "
        f"{MIN_IMPROVEMENT:.2%}"
    )

    print(f"\nRisk before pruning: {original_risk:,}")
    print(f"Risk after pruning: {len(risk):,}")

    print(
        f"\nProtective before pruning: "
        f"{original_protective:,}"
    )

    print(
        f"Protective after pruning: "
        f"{len(protective):,}"
    )

    columns = [
        "antecedent",
        "sample_count",
        "affair_rate",
        "lift",
        "improvement",
    ]

    print("\nTop 5 Risk Patterns")
    print(
        risk[columns].head(5).to_string(index=False)
    )

    print("\nTop 5 Protective Patterns")
    print(
        protective[columns].head(5).to_string(index=False)
    )

    print("\nRisk pattern length distribution")
    print(risk["length"].value_counts().sort_index())

    print("\nProtective pattern length distribution")
    print(protective["length"].value_counts().sort_index())

# Main execution
def run(dataset):

    start_time = time.perf_counter()

    results = pd.read_csv(
        OUTPUT_DIR
        / dataset
        / "statistical_filter"
        / "all_patterns.csv"
    )

    candidates, risk, protective = prune_patterns(
        results
    )

    output_path = save_results(
        dataset,
        candidates,
        risk,
        protective,
    )

    print_results(
        dataset,
        candidates,
        risk,
        protective,
    )

    print(
        f"\nTotal time: "
        f"{time.perf_counter() - start_time:.4f} seconds"
    )

    print(f"Results saved to: {output_path}")


if __name__ == "__main__":

    for dataset in ("full", "balanced"):
        run(dataset)
