from __future__ import annotations

import argparse
import time

import pandas as pd
import pysubgroup as ps

import overall_pattern_tools as opt
import rule_tools as rt

# Configuration
METHOD = "subgroup_discovery"

BEAM_WIDTH = 500
RESULT_SET_SIZE = 200

OUTPUT_DIR = rt.ROOT / "results" / "overall_patterns"

# Subgroup Discovery
def discover_subgroups(data, target_value):

    mining_data = data[
        opt.FEATURES + [opt.TARGET]
    ].copy()
    selectors = []

    for column in opt.FEATURES:
        labels = sorted(
            mining_data[column].dropna().unique()
        )

        for label in labels:
            selectors.append(
                ps.EqualitySelector(column, label)
            )

    target = ps.BinaryTarget(
        opt.TARGET,
        target_value,
    )

    task = ps.SubgroupDiscoveryTask(
        data=mining_data,
        target=target,
        search_space=selectors,
        qf=ps.WRAccQF(),
        result_set_size=RESULT_SET_SIZE,
        depth=opt.MAX_LENGTH,
        min_quality=0.0,
        constraints=[
            ps.MinSupportConstraint(opt.MIN_COUNT)
        ],
    )

    start_time = time.perf_counter()

    result = ps.BeamSearch(
        beam_width=BEAM_WIDTH,
    ).execute(task)

    elapsed = time.perf_counter() - start_time

    patterns = []

    for quality, subgroup in result.to_descriptions():

        items = [
            f"{selector.attribute_name}="
            f"{selector.attribute_value}"
            for selector in subgroup.selectors
        ]

        if not items:
            continue

        antecedent = " & ".join(sorted(items))

        patterns.append(antecedent)

    return patterns, elapsed

# Pattern evaluation
def evaluate_subgroups(data, patterns):

    rows = []

    for antecedent in sorted(set(patterns)):

        metrics = opt.evaluate_pattern(data, antecedent)

        if metrics is None:
            continue

        if metrics["sample_count"] < opt.MIN_COUNT:
            continue

        if metrics["length"] > opt.MAX_LENGTH:
            continue

        # Signed WRAcc:
        # Positive = risk
        # Negative = protective
        metrics["wracc"] = (
            metrics["coverage"]
            * metrics["rate_difference"]
        )

        metrics["quality"] = abs(
            metrics["wracc"]
        )

        metrics["method"] = METHOD

        rows.append(metrics)

    if not rows:
        raise ValueError("No subgroups discovered.")

    return pd.DataFrame(rows)

# Pattern selection
def select_patterns(results):

    combinations = results[
        results["length"] >= opt.MIN_LENGTH
    ].copy()

    risk = combinations[
        combinations["direction"] == "risk"
    ].sort_values(
        ["quality", "sample_count", "antecedent"],
        ascending=[False, False, True],
    )

    protective = combinations[
        combinations["direction"] == "protective"
    ].sort_values(
        ["quality", "sample_count", "antecedent"],
        ascending=[False, False, True],
    )

    return risk, protective

# Save results
def save_results(dataset, results, risk, protective):

    output_path = OUTPUT_DIR / dataset / METHOD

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

# Display results
def print_results(dataset, data, results, risk, protective, risk_time, protective_time,):

    columns = ["antecedent", "sample_count", "affair_rate", "lift", "wracc",]

    print("\n" + "=" * 60)

    print(f"Method: {METHOD}")
    print(f"Dataset: {dataset}")
    print(f"Discovery samples: {len(data):,}")
    print(f"Baseline affair rate: {data[opt.TARGET].mean():.2%}")

    print(f"Discovered patterns: {len(results):,}")
    print(f"Risk combinations: {len(risk):,}")
    print(f"Protective combinations: {len(protective):,}")

    print(f"Risk mining time: {risk_time:.4f} seconds")
    print(f"Protective mining time: {protective_time:.4f} seconds")

    print(
        f"Mining time: "
        f"{risk_time + protective_time:.4f} seconds"
    )

    print("\nTop 5 Risk Patterns")
    print(risk[columns].head(5).to_string(index=False))

    print("\nTop 5 Protective Patterns")
    print(protective[columns].head(5).to_string(index=False))

# Main execution
def run(dataset):

    start_time = time.perf_counter()

    data = opt.load_discovery(dataset)

    risk_patterns, risk_time = discover_subgroups(data, target_value=1,)

    protective_patterns, protective_time = discover_subgroups(data, target_value=0,)

    patterns = risk_patterns + protective_patterns

    results = evaluate_subgroups(data, patterns,)

    risk, protective = select_patterns(results)

    output_path = save_results(dataset, results, risk, protective,)

    print_results(dataset, data, results, risk, protective, risk_time, protective_time,)

    total_time = time.perf_counter() - start_time

    print(f"\nTotal time: {total_time:.4f} seconds")
    print(f"Results saved to: {output_path}")


def main():

    parser = argparse.ArgumentParser(
        description="Task C: Subgroup Discovery"
    )

    parser.add_argument(
        "--dataset",
        choices=["full", "balanced", "both"],
        default="full",
    )

    args = parser.parse_args()

    if args.dataset == "both":
        for dataset in ("full", "balanced"):
            run(dataset)
    else:
        run(args.dataset)


if __name__ == "__main__":
    main()