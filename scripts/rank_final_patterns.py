from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "overall_patterns"
OUTPUT_DIR = RESULTS / "final_ranking"

TOP_K = 10
SUBGROUP_TOP_K = 5

AMBIGUOUS_ITEMS = {
    "income_3=無收入或未回答",
    "work_status=其他",
    "race=其他",
    "religion=其他宗教",
}

MARRIAGE_FEATURES = {
    "marriage_happiness",
    "same_religion",
    "spouse_edu_gap",
}

def prepare_patterns():

    results = pd.read_csv(
        RESULTS / "comparison" / "all_comparison.csv"
    )

    # Full is the primary discovery dataset.
    results = results[
        results["retained_full"].eq(True)
    ].copy()

    results["ambiguous"] = results[
        "antecedent"
    ].apply(
        lambda x: bool(
            set(x.split(" & ")) & AMBIGUOUS_ITEMS
        )
    )

    results["marriage_review"] = results[
        "antecedent"
    ].apply(
        lambda x: any(
            item.split("=", 1)[0] in MARRIAGE_FEATURES
            for item in x.split(" & ")
        )
    )

    results["wracc_abs"] = results[
        "wracc_full"
    ].abs()

    return results

def rank_patterns(results, direction):

    patterns = results[
        results["direction_full"] == direction
    ].copy()

    # High lift for risk, low lift for protective.
    patterns["lift_rank"] = patterns[
        "lift_full"
    ].rank(
        ascending=(direction == "protective"),
        method="min",
    )

    patterns["wracc_rank"] = patterns[
        "wracc_abs"
    ].rank(
        ascending=False,
        method="min",
    )

    patterns["improvement_rank"] = patterns[
        "improvement_full"
    ].rank(
        ascending=False,
        method="min",
    )

    return patterns

def shortlist(patterns):

    selected = {}

    ranking_columns = [
        "lift_rank",
        "wracc_rank",
        "improvement_rank",
    ]

    for column in ranking_columns:

        top = patterns.sort_values(
            [column, "sample_count_full", "antecedent"],
            ascending=[True, False, True],
        ).head(TOP_K)

        for antecedent in top["antecedent"]:

            selected.setdefault(
                antecedent, []
            ).append(column)

    subgroup = patterns[
        patterns["found_by_subgroup_full"].eq(True)
    ].sort_values(
        ["wracc_abs", "sample_count_full", "antecedent"],
        ascending=[False, False, True],
    ).head(SUBGROUP_TOP_K)

    for antecedent in subgroup["antecedent"]:

        selected.setdefault(
            antecedent, []
        ).append("subgroup_wracc")

    shortlisted = patterns[
        patterns["antecedent"].isin(selected)
    ].copy()

    shortlisted["selection_reason"] = shortlisted[
        "antecedent"
    ].map(
        lambda x: " | ".join(selected[x])
    )

    return shortlisted

def save_table(table, filename):

    table.to_csv(
        OUTPUT_DIR / filename,
        index=False,
        encoding="utf-8-sig",
    )

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    results = prepare_patterns()

    save_table(results, "all_rankable_patterns.csv")

    print(f"Full retained: {len(results):,}")

    print(
        f"Ambiguous patterns: "
        f"{results['ambiguous'].sum():,}"
    )

    eligible = results[
        ~results["ambiguous"]
    ].copy()

    for direction in ("risk", "protective"):

        print("\n" + "=" * 60)
        print(f"Direction: {direction}")

        # Stable patterns are the primary shortlist.
        primary = eligible[
            eligible["stable"].eq(True)
        ]

        # Full-only patterns are supplementary.
        supplementary = eligible[
            ~eligible["stable"].eq(True)
        ]

        primary = rank_patterns(primary, direction)

        supplementary = rank_patterns(
            supplementary, direction
        )

        final = shortlist(primary)

        extra = shortlist(supplementary)

        save_table(
            primary,
            f"ranked_stable_{direction}.csv",
        )

        save_table(
            final,
            f"shortlist_{direction}.csv",
        )

        save_table(
            extra,
            f"supplementary_{direction}.csv",
        )

        print(f"Eligible stable: {len(primary):,}")
        print(f"Shortlisted: {len(final):,}")
        print(f"Supplementary: {len(extra):,}")

        print(
            f"BY significant: "
            f"{final['significant_by_full'].sum():,}"
        )

        print(
            f"Marriage review required: "
            f"{final['marriage_review'].sum():,}"
        )

        columns = [
            "antecedent",
            "sample_count_full",
            "lift_full",
            "wracc_full",
            "improvement_full",
            "selection_reason",
        ]

        print(
            final[columns].to_string(index=False)
        )

    print(f"\nResults saved to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()