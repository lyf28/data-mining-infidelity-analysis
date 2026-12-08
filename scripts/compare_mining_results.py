import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "overall_patterns"

FILES = [
    "all_patterns.csv",
    "risk_patterns.csv",
    "protective_patterns.csv",
]


def compare(dataset):

    print(f"\nDataset: {dataset}")
    print("-" * 50)

    for filename in FILES:

        apriori = pd.read_csv(
            RESULTS / dataset / "apriori" / filename
        )

        fp_growth = pd.read_csv(
            RESULTS / dataset / "fp_growth" / filename
        )

        apriori = (
            apriori.drop(columns=["method"])
            .sort_values("antecedent")
            .reset_index(drop=True)
        )

        fp_growth = (
            fp_growth.drop(columns=["method"])
            .sort_values("antecedent")
            .reset_index(drop=True)
        )

        pd.testing.assert_frame_equal(
            apriori,
            fp_growth,
            check_exact=False,
            rtol=1e-9,
            atol=1e-12,
        )

        print(f"[PASS] {filename}: {len(apriori):,} patterns")


if __name__ == "__main__":

    compare("full")
    compare("balanced")

    print("\nAll mining results matched.")
