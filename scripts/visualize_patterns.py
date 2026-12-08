from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "overall_patterns"
OUTPUT = RESULTS / "figures"
RISK_COLOR = "#D65A5A"
PROTECTIVE_COLOR = "#429B83"
FULL_COLOR = "#4472C4"
BALANCED_COLOR = "#ED9D45"

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 150,
})

def save_figure(fig, filename):

    fig.tight_layout()

    fig.savefig(
        OUTPUT / filename,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)

    print(f"[Saved] {filename}")

# Mining time comparison
def plot_mining_time():

    methods = [
        "Apriori",
        "FP-Growth",
        "Subgroup Discovery",
    ]

    # Recorded experimental results
    full = [29.4079, 7.1278, 78.9870]
    balanced = [12.5593, 5.4130, 66.6351]

    x = np.arange(len(methods))

    fig, ax = plt.subplots(figsize=(9, 5))

    bars1 = ax.bar(
        x - 0.18, full, 0.36,
        label="Full",
        color=FULL_COLOR,
    )

    bars2 = ax.bar(
        x + 0.18, balanced, 0.36,
        label="Balanced",
        color=BALANCED_COLOR,
    )

    ax.bar_label(bars1, fmt="%.2f", padding=3)
    ax.bar_label(bars2, fmt="%.2f", padding=3)

    ax.set_xticks(x, methods)
    ax.set_ylabel("Mining Time (seconds)")
    ax.set_title("Mining Time Comparison")
    ax.set_ylim(0, max(full + balanced) * 1.18)
    ax.legend()

    save_figure(fig, "01_mining_time.png")

# Rule selection pipeline
def plot_pipeline():

    labels = [
        "Frequent Itemsets",
        "Lift Filtering",
        "FDR Filtering",
        "Redundancy Pruning",
        "Stable Patterns",
        "Ambiguity Filtering",
        "Final Shortlist",
        "Population Review",
    ]

    counts = [
        136167,
        57993,
        44376,
        1431,
        867,
        733,
        57,
        47,
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.barh(
        labels,
        counts,
        color=FULL_COLOR,
    )

    bars[-1].set_color(PROTECTIVE_COLOR)

    ax.bar_label(
        bars,
        labels=[f"{n:,}" for n in counts],
        padding=5,
    )

    ax.set_xscale("log")
    ax.set_xlim(1, 400000)
    ax.invert_yaxis()

    ax.set_xlabel("Number of Patterns (Log Scale)")
    ax.set_title("Task C Rule Selection Pipeline")

    save_figure(fig, "02_rule_pipeline.png")

# Pattern length distribution
def plot_length_distribution():

    fig, axes = plt.subplots(
        1, 2,
        figsize=(12, 5),
    )

    lengths = [2, 3, 4, 5, 6]
    x = np.arange(len(lengths))

    for ax, direction in zip(
        axes, ["risk", "protective"]
    ):

        for dataset, offset, color in [
            ("full", -0.18, FULL_COLOR),
            ("balanced", 0.18, BALANCED_COLOR),
        ]:

            data = pd.read_csv(
                RESULTS
                / dataset
                / "pruned_patterns"
                / f"{direction}_patterns.csv"
            )

            counts = (
                data["length"]
                .value_counts()
                .reindex(lengths, fill_value=0)
            )

            ax.bar(
                x + offset,
                counts.values,
                0.36,
                label=dataset.capitalize(),
                color=color,
            )

        ax.set_xticks(x, lengths)
        ax.set_xlabel("Number of Conditions")
        ax.set_ylabel("Number of Patterns")
        ax.set_title(f"{direction.capitalize()} Patterns")
        ax.legend()

    fig.suptitle("Pattern Length after Redundancy Pruning")

    save_figure(fig, "03_pattern_length.png")

# Full vs Balanced comparison
def plot_dataset_comparison():

    data = pd.read_csv(
        RESULTS
        / "comparison"
        / "all_comparison.csv"
    )

    full = data["retained_full"].eq(True)
    balanced = data["retained_balanced"].eq(True)

    counts = [
        int((full & ~balanced).sum()),
        int((full & balanced).sum()),
        int((~full & balanced).sum()),
    ]

    labels = [
        "Full Only",
        "Common",
        "Balanced Only",
    ]

    fig, ax = plt.subplots(figsize=(8, 5))

    bars = ax.bar(
        labels,
        counts,
        color=[
            FULL_COLOR,
            PROTECTIVE_COLOR,
            BALANCED_COLOR,
        ],
    )

    ax.bar_label(bars, padding=5)

    ax.set_ylim(0, max(counts) * 1.2)
    ax.set_ylabel("Number of Patterns")
    ax.set_title("Full vs. Balanced Pattern Overlap")

    save_figure(fig, "04_dataset_comparison.png")

# Final risk and protective rules
def plot_final_patterns():

    metrics = pd.read_csv(
        RESULTS
        / "population_review"
        / "retained_rules.csv"
    )

    rules = pd.read_csv(
        ROOT / "rules" / "C_overall.csv"
    )

    data = metrics.merge(
        rules[["rule_id", "antecedent"]],
        on="antecedent",
        validate="one_to_one",
    )

    for direction, color in [
        ("risk", RISK_COLOR),
        ("protective", PROTECTIVE_COLOR),
    ]:

        patterns = data[
            data["direction"] == direction
        ].sort_values(
            "lift_full",
            ascending=(direction == "protective"),
        ).head(10)

        labels = [
            f"{row.rule_id} ({row.population_type})"
            for row in patterns.itertuples()
        ]

        fig, ax = plt.subplots(figsize=(9, 6))

        bars = ax.barh(
            labels,
            patterns["lift_full"],
            color=color,
        )

        ax.bar_label(
            bars,
            fmt="%.3f",
            padding=4,
        )

        ax.axvline(
            1.0,
            color="gray",
            linestyle="--",
            label="Population Baseline",
        )

        ax.set_xlim(
            0,
            max(1.0, patterns["lift_full"].max()) * 1.2,
        )

        ax.invert_yaxis()
        ax.set_xlabel("Lift")
        ax.set_title(
            f"Top 10 {direction.capitalize()} Rules"
        )

        ax.legend()

        filename = (
            "05_top_risk.png"
            if direction == "risk"
            else "06_top_protective.png"
        )

        save_figure(fig, filename)

    data.to_csv(
        OUTPUT / "rule_reference.csv",
        index=False,
        encoding="utf-8-sig",
    )

def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    plot_mining_time()
    plot_pipeline()
    plot_length_distribution()
    plot_dataset_comparison()
    plot_final_patterns()

    print("\nAll figures generated successfully.")
    print(f"Results saved to: {OUTPUT}")

if __name__ == "__main__":
    main()