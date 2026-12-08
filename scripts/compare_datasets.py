from pathlib import Path

import pandas as pd

import overall_pattern_tools as opt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "overall_patterns"

OUTPUT_DIR = RESULTS / "comparison"

def load_results(dataset):

    path = RESULTS / dataset

    statistics = pd.read_csv(
        path / "statistical_filter" / "all_patterns.csv"
    )

    pruned = pd.read_csv(
        path / "pruned_patterns" / "all_candidates.csv"
    )

    subgroup = pd.read_csv(
        path / "subgroup_discovery" / "all_patterns.csv"
    )

    # Verify Subgroup Discovery patterns exist
    # in exhaustive frequent itemset results.
    missing = set(subgroup["antecedent"]) - set(
        statistics["antecedent"]
    )

    if missing:
        raise ValueError(
            f"{dataset}: {len(missing)} missing subgroup patterns"
        )

    columns = [
        "antecedent",
        "improvement",
        "productive",
    ]

    results = statistics.merge(
        pruned[columns],
        on="antecedent",
        how="left",
        validate="one_to_one",
    )

    results["retained"] = results["productive"].eq(True)

    results["found_by_subgroup"] = (
        results["antecedent"].isin(
            subgroup["antecedent"]
        )
    )

    results["wracc"] = (
        results["coverage"]
        * results["rate_difference"]
    )

    print(
        f"{dataset}: Subgroup membership check PASS"
    )

    print(
        f"{dataset}: Subgroup patterns after pruning: "
        f"{(results['retained'] & results['found_by_subgroup']).sum():,}"
    )

    return results

def compare_datasets(full, balanced):

    full_retained = set(
        full.loc[full["retained"], "antecedent"]
    )

    balanced_retained = set(
        balanced.loc[balanced["retained"], "antecedent"]
    )

    union = full_retained | balanced_retained
    intersection = full_retained & balanced_retained

    print(f"\nFull retained: {len(full_retained):,}")
    print(f"Balanced retained: {len(balanced_retained):,}")
    print(f"Common patterns: {len(intersection):,}")

    print(
        f"Full only: "
        f"{len(full_retained - balanced_retained):,}"
    )

    print(
        f"Balanced only: "
        f"{len(balanced_retained - full_retained):,}"
    )

    if union:
        jaccard = len(intersection) / len(union)
        print(f"Jaccard similarity: {jaccard:.4f}")

    columns = [
        "antecedent",
        "length",
        "direction",
        "sample_count",
        "affair_rate",
        "lift",
        "coverage",
        "wracc",
        "q_value",
        "significant",
        "significant_by",
        "improvement",
        "retained",
        "found_by_subgroup",
    ]

    comparison = full[columns].merge(
        balanced[columns],
        on="antecedent",
        how="outer",
        suffixes=("_full", "_balanced"),
        validate="one_to_one",
    )

    comparison = comparison[
        comparison["antecedent"].isin(union)
    ].copy()

    comparison["retained_full"] = (
        comparison["retained_full"].eq(True)
    )

    comparison["retained_balanced"] = (
        comparison["retained_balanced"].eq(True)
    )

    comparison["stable"] = (
        comparison["retained_full"]
        & comparison["retained_balanced"]
        & (
            comparison["direction_full"]
            == comparison["direction_balanced"]
        )
    )

    comparison["affair_rate_difference"] = (
        comparison["affair_rate_full"]
        - comparison["affair_rate_balanced"]
    ).abs()

    comparison["lift_difference"] = (
        comparison["lift_full"]
        - comparison["lift_balanced"]
    ).abs()

    return comparison

def save_results(comparison):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    stable = comparison[
        comparison["stable"]
    ].copy()

    risk = stable[
        stable["direction_full"] == "risk"
    ].sort_values(
        ["lift_full", "sample_count_full"],
        ascending=[False, False],
    )

    protective = stable[
        stable["direction_full"] == "protective"
    ].sort_values(
        ["lift_full", "sample_count_full"],
        ascending=[True, False],
    )

    tables = {
        "all_comparison.csv": comparison,
        "stable_patterns.csv": stable,
        "stable_risk_patterns.csv": risk,
        "stable_protective_patterns.csv": protective,
    }

    for filename, table in tables.items():

        table.to_csv(
            OUTPUT_DIR / filename,
            index=False,
            encoding="utf-8-sig",
        )

    return risk, protective

def main():

    full = load_results("full")
    balanced = load_results("balanced")

    comparison = compare_datasets(
        full,
        balanced,
    )

    risk, protective = save_results(
        comparison
    )

    print("\n" + "=" * 60)

    print(f"Stable risk patterns: {len(risk):,}")
    print(f"Stable protective patterns: {len(protective):,}")

    columns = [
        "antecedent",
        "sample_count_full",
        "sample_count_balanced",
        "lift_full",
        "lift_balanced",
        "affair_rate_difference",
    ]

    print("\nTop 5 Stable Risk Patterns")
    print(risk[columns].head(5).to_string(index=False))

    print("\nTop 5 Stable Protective Patterns")
    print(protective[columns].head(5).to_string(index=False))

    print(f"\nResults saved to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()