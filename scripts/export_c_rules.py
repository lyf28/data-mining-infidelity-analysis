from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = (
    ROOT
    / "results"
    / "overall_patterns"
    / "population_review"
    / "retained_rules.csv"
)
OUTPUT_PATH = ROOT / "rules" / "C_overall.csv"

def main():

    results = pd.read_csv(INPUT_PATH)

    if results["antecedent"].duplicated().any():
        raise ValueError("Duplicate antecedents found.")

    risk = results[
        results["direction"] == "risk"
    ].sort_values(
        ["lift_full", "sample_count_full", "antecedent"],
        ascending=[False, False, True],
    )

    protective = results[
        results["direction"] == "protective"
    ].sort_values(
        ["lift_full", "sample_count_full", "antecedent"],
        ascending=[True, False, True],
    )

    results = pd.concat(
        [risk, protective],
        ignore_index=True,
    )

    rules = []

    for i, row in results.iterrows():

        population = (
            "marital_now=已婚"
            if row["population_type"] == "married"
            else ""
        )

        note = (
            "Discovery only; "
            "stable under sex balancing; "
            "BH significant in overall discovery; "
            "population reviewed; "
            f"selection={row['selection_reason']}; "
            f"n={int(row['sample_count_full'])}; "
            f"lift={row['lift_full']:.4f}; "
            f"improvement={row['improvement_full']:.4f}"
        )

        rules.append({
            "rule_id": f"C{i + 1:02d}",
            "source": "C",
            "direction": row["direction"],
            "antecedent": row["antecedent"],
            "population": population,
            "note": note,
        })

    rules = pd.DataFrame(
        rules,
        columns=[
            "rule_id",
            "source",
            "direction",
            "antecedent",
            "population",
            "note",
        ],
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rules.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8",
    )

    print("=" * 60)
    print("Task C rule export completed")

    print(f"Total rules: {len(rules):,}")
    print(f"Risk rules: {len(risk):,}")
    print(f"Protective rules: {len(protective):,}")

    print(
        "Married population rules: "
        f"{(rules['population'] != '').sum():,}"
    )

    print(
        "Overall population rules: "
        f"{(rules['population'] == '').sum():,}"
    )

    print(f"\nResults saved to: {OUTPUT_PATH}")

if __name__ == "__main__":
    main()