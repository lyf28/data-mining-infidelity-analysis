from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from mlxtend.frequent_patterns import apriori

import overall_pattern_tools as opt
import rule_tools as rt

# Configuration
METHOD = "apriori"

OUTPUT_DIR = (
    rt.ROOT / "results" / "overall_patterns"
)

# Apriori mining
def mine_patterns(data):
    """Discover frequent feature combinations."""

    transactions = opt.encode_transactions(data)

    min_support = opt.MIN_COUNT / len(data)

    start_time = time.perf_counter()

    frequent_itemsets = apriori(
        transactions,
        min_support=np.nextafter(min_support, 0),
        use_colnames=True,
        max_len=opt.MAX_LENGTH,
    )

    elapsed = time.perf_counter() - start_time

    frequent_itemsets["length"] = (
        frequent_itemsets["itemsets"].apply(len)
    )

    return frequent_itemsets, elapsed


# Pattern evaluation
def evaluate_itemsets(data, frequent_itemsets):

    results = []

    for itemset in frequent_itemsets["itemsets"]:

        antecedent = " & ".join(sorted(itemset))

        metrics = opt.evaluate_pattern(data, antecedent)

        if metrics is None:
            continue

        if metrics["sample_count"] < opt.MIN_COUNT:
            continue

        metrics["method"] = METHOD

        results.append(metrics)

    if not results:
        raise ValueError("No frequent patterns found.")

    return pd.DataFrame(results)

# Pattern selection
def select_patterns(results):
    """Select candidate risk and protective patterns."""

    combinations = results[
        results["length"] >= opt.MIN_LENGTH
    ].copy()

    risk = combinations[
        combinations["direction"] == "risk"
    ].sort_values(
        ["lift", "sample_count", "antecedent"],
        ascending=[False, False, True],
    )

    protective = combinations[
        combinations["direction"] == "protective"
    ].sort_values(
        ["lift", "sample_count", "antecedent"],
        ascending=[True, False, True],
    )

    return risk, protective

# Save Results
def save_results(dataset, results, risk, protective):
    
    output_path = OUTPUT_DIR / dataset / METHOD
    
    output_path.mkdir(parents = True, exist_ok = True)
    
    results.to_csv(output_path / "all_patterns.csv", index = False, encoding = 'utf-8-sig')
    risk.to_csv(output_path / "risk_patterns.csv", index = False, encoding = 'utf-8-sig')
    protective.to_csv(output_path / "protective_patterns.csv", index = False, encoding = 'utf-8-sig')
    
    return output_path

# Display results
def print_results(dataset, data, results, risk, protective, elapsed):
    columns = [
        "antecedent",
        "sample_count",
        "affair_rate",
        "lift",
    ]
    
    print("\n" + "=" * 60)

    print(f"Method: {METHOD}")
    print(f"Dataset: {dataset}")
    print(f"Discovery samples: {len(data):,}")
    print(f"Baseline affair rate: {data[rt.TARGET].mean():.2%}")

    print(f"Frequent patterns: {len(results):,}")
    print(f"Risk combinations: {len(risk):,}")
    print(f"Protective combinations: {len(protective):,}")

    print(f"Mining time: {elapsed:.4f} seconds")

    print("\nTop 5 Risk Patterns")
    print(risk[columns].head(5).to_string(index=False))

    print("\nTop 5 Protective Patterns")
    print(protective[columns].head(5).to_string(index=False))
    
# Main execution
def run(dataset):

    start_time = time.perf_counter()

    data = opt.load_discovery(dataset)

    frequent_itemsets, elapsed = mine_patterns(data)

    results = evaluate_itemsets(
        data,
        frequent_itemsets,
    )

    risk, protective = select_patterns(results)

    output_path = save_results(
        dataset,
        results,
        risk,
        protective,
    )

    print_results(
        dataset,
        data,
        results,
        risk,
        protective,
        elapsed,
    )

    total_time = time.perf_counter() - start_time

    print(f"\nTotal time: {total_time:.4f} seconds")
    print(f"Results saved to: {output_path}")


def main():

    parser = argparse.ArgumentParser(description="Task C: Apriori pattern discovery")

    parser.add_argument("--dataset",choices=["full", "balanced", "both"],default="full", )

    args = parser.parse_args()

    if args.dataset == "both":
        for dataset in ("full", "balanced"):
            run(dataset)
    else:
        run(args.dataset)

if __name__ == "__main__":
    main()