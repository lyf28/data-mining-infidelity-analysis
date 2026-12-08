import pandas as pd
import overall_pattern_tools as opt

FEATURES = [
    "marriage_happiness",
    "same_religion",
    "spouse_edu_gap",
]

def inspect(dataset):
    data = opt.load_discovery(dataset)

    print("\n" + "=" * 60)
    print(f"Dataset: {dataset}")

    print("\nMarital status distribution")

    summary = data.groupby(
        "marital_now", dropna=False
    )[opt.TARGET].agg(
        sample_count="size",
        affair_count="sum",
        affair_rate="mean",
    )

    print(summary.to_string())

    for feature in FEATURES:

        print(f"\nFeature: {feature}")

        table = pd.crosstab(
            data["marital_now"].fillna("MISSING"),
            data[feature].fillna("MISSING"),
        )

        print(table.to_string())

        print("\nNon-missing rate by marital status")

        available = (
            data[feature].notna()
            .groupby(data["marital_now"])
            .mean()
        )

        print(available.to_string())

if __name__ == "__main__":

    for dataset in ("full", "balanced"):
        inspect(dataset)