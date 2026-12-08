from pathlib import Path
from itertools import combinations

import pandas as pd

import overall_pattern_tools as opt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "overall_patterns"
OUTPUT_DIR = RESULTS / "population_review"

MARRIAGE_FEATURES = {
    "marriage_happiness",
    "same_religion",
    "spouse_edu_gap",
}

MIN_IMPROVEMENT = 0.02

def get_marriage_features(antecedent):

    features = {
        item.split("=", 1)[0]
        for item in antecedent.split(" & ")
    }

    return sorted(features & MARRIAGE_FEATURES)

def calculate_improvement(data, antecedent, direction):

    items = antecedent.split(" & ")

    metrics = opt.evaluate_pattern(data, antecedent)

    if metrics is None:
        return None

    subset_rates = []

    for length in range(1, len(items)):

        for subset in combinations(items, length):

            subset_rule = " & ".join(sorted(subset))

            result = opt.evaluate_pattern(data, subset_rule)

            if result is not None:
                subset_rates.append(result["affair_rate"])

    if direction == "risk":

        return metrics["affair_rate"] - max(subset_rates)

    return min(subset_rates) - metrics["affair_rate"]

def evaluate_population(data, antecedent, direction):

    metrics = opt.evaluate_pattern(data, antecedent)

    if metrics is None:

        return {
            "population_count": len(data),
            "sample_count": 0,
            "passes": False,
        }

    improvement = calculate_improvement(
        data,
        antecedent,
        direction,
    )

    passes = (
        metrics["sample_count"] >= opt.MIN_COUNT
        and metrics["direction"] == direction
        and improvement + 1e-12 >= MIN_IMPROVEMENT
    )

    return {
        "population_count": len(data),
        "sample_count": metrics["sample_count"],
        "affair_count": metrics["affair_count"],
        "base_rate": metrics["base_rate"],
        "affair_rate": metrics["affair_rate"],
        "coverage": metrics["coverage"],
        "lift": metrics["lift"],
        "wracc": (
            metrics["coverage"] * metrics["rate_difference"]
        ),
        "improvement": improvement,
        "passes": passes,
    }

def review_rule(row, datasets):

    antecedent = row["antecedent"]

    direction = row["direction_full"]

    features = get_marriage_features(antecedent)

    result = {
        "antecedent": antecedent,
        "direction": direction,
        "length": row["length_full"],
        "population_type": (
            "married" if features else "overall"
        ),
        "marriage_features": " | ".join(features),
        "selection_reason": row["selection_reason"],
        "original_lift_full": row["lift_full"],
        "original_lift_balanced": row["lift_balanced"],
    }

    for dataset, data in datasets.items():

        if features:

            population = data.loc[
                data["marital_now"] == "已婚"
            ].copy()

        else:
            population = data

        metrics = evaluate_population(
            population,
            antecedent,
            direction,
        )

        for key, value in metrics.items():

            result[f"{key}_{dataset}"] = value

        # Complete-case sensitivity analysis
        if features:

            complete = population.dropna(
                subset=features
            )

            complete_metrics = evaluate_population(
                complete,
                antecedent,
                direction,
            )

            for key, value in complete_metrics.items():

                result[f"complete_{key}_{dataset}"] = value

    result["population_pass"] = (
        result["passes_full"]
        and result["passes_balanced"]
    )

    return result

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    datasets = {
        dataset: opt.load_discovery(dataset)
        for dataset in ("full", "balanced")
    }

    ranking_path = RESULTS / "final_ranking"

    rules = pd.concat(
        [
            pd.read_csv(
                ranking_path / "shortlist_risk.csv"
            ),
            pd.read_csv(
                ranking_path / "shortlist_protective.csv"
            ),
        ],
        ignore_index=True,
    )

    rows = [
        review_rule(row, datasets)
        for _, row in rules.iterrows()
    ]

    results = pd.DataFrame(rows)

    retained = results[
        results["population_pass"]
    ].copy()

    rejected = results[
        ~results["population_pass"]
    ].copy()

    tables = {
        "all_reviewed_rules.csv": results,
        "retained_rules.csv": retained,
        "rejected_rules.csv": rejected,
    }

    for filename, table in tables.items():

        table.to_csv(
            OUTPUT_DIR / filename,
            index=False,
            encoding="utf-8-sig",
        )

    print(f"Total reviewed: {len(results):,}")

    print("\nPopulation review summary")

    print(
        results.groupby(
            ["population_type", "direction"]
        )["population_pass"].agg(
            total="size",
            retained="sum",
        ).to_string()
    )

    print(f"\nRetained rules: {len(retained):,}")
    print(f"Rejected rules: {len(rejected):,}")

    columns = [
        "antecedent",
        "original_lift_full",
        "lift_full",
        "improvement_full",
        "population_pass",
    ]

    print("\nMarriage-related rule review")

    print(
        results.loc[
            results["population_type"] == "married",
            columns,
        ].to_string(index=False)
    )

    print(f"\nResults saved to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
