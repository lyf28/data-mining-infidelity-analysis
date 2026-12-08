from __future__ import annotations

import numpy as np
import pandas as pd

import rule_tools as rt

# Configuration
FEATURES = [
    "sex",
    "age_group",
    "race",
    "education_3",
    "religion",
    "marriage_happiness",
    "life_happiness",
    "children_3",
    "religiosity_3",
    "work_status",
    "income_3",
    "prestige_3",
    "same_religion",
    "spouse_edu_gap",
]

TARGET = rt.TARGET

MIN_COUNT = 100
MIN_LENGTH = 2
MAX_LENGTH = 6

MIN_RISK_LIFT = 1.5
MAX_PROTECTIVE_LIFT = 0.7

# Dataset loading
def load_discovery(dataset="full"):
    """Load only discovery rows for pattern mining."""

    data = rt.load_gss(dataset)
    split = rt.load_split()

    data = rt.attach_split(data, split)

    discovery = data.loc[
        data["split"] == "discovery"
    ].reset_index(drop=True)

    if discovery.empty:
        raise ValueError("Discovery dataset is empty.")

    if not discovery[TARGET].isin([0, 1]).all():
        raise ValueError("Invalid target values.")

    return discovery

# Feature preprocessing
def encode_transactions(data):
    """Convert categorical features into Boolean transactions."""

    encoded = pd.get_dummies(
        data[FEATURES],
        prefix_sep="=",
        dummy_na=False,
        dtype=bool,
    )

    return encoded

# Pattern evaluation
def evaluate_pattern(data, antecedent):
    """Calculate discovery metrics for a given pattern."""

    conditions = rt.parse_conditions(antecedent)
    mask = rt.condition_mask(data, conditions)

    total = len(data)
    count = int(mask.sum())

    if total == 0 or count == 0:
        return None

    affairs = int(data.loc[mask, TARGET].sum())

    base_rate = float(data[TARGET].mean())
    affair_rate = affairs / count
    coverage = count / total

    if base_rate <= 0:
        raise ValueError("Baseline affair rate must be positive.")

    lift = affair_rate / base_rate

    low, high = rt.wilson_interval(
        affair_rate, count
    )

    if lift >= MIN_RISK_LIFT:
        direction = "risk"
    elif lift <= MAX_PROTECTIVE_LIFT:
        direction = "protective"
    else:
        direction = "neutral"

    return {
        "antecedent": antecedent,
        "length": len(conditions),
        "sample_count": count,
        "affair_count": affairs,
        "affair_rate": affair_rate,
        "base_rate": base_rate,
        "coverage": coverage,
        "support_affair": affairs / total,
        "support_no_affair": (count - affairs) / total,
        "lift": lift,
        "rate_difference": affair_rate - base_rate,
        "ci_low": low,
        "ci_high": high,
        "direction": direction,
    }

# Dataset summary
def print_summary(dataset, data, encoded):
    """Print essential dataset information."""

    print(f"\nDataset: {dataset}")
    print("-" * 40)
    print(f"Discovery samples: {len(data):,}")
    print(f"Affair samples: {data[TARGET].sum():,}")
    print(f"Baseline affair rate: {data[TARGET].mean():.2%}")
    print(f"Original features: {len(FEATURES)}")
    print(f"Encoded items: {encoded.shape[1]}")
    print(f"Transaction shape: {encoded.shape}")

# Quick verification
def main():
    for dataset in ("full", "balanced"):
        data = load_discovery(dataset)
        encoded = encode_transactions(data)

        print_summary(dataset, data, encoded)

        assert len(data) == len(encoded)
        assert not encoded.isna().any().any()
        assert TARGET not in encoded.columns
        assert (data["split"] == "discovery").all()

    print("\nAll preprocessing checks passed.")

# Optimized pattern evaluation
class PatternEvaluator:

    def __init__(self, data):

        if data.empty:
            raise ValueError("Dataset is empty.")

        self.data = data
        self.total = len(data)

        self.target = (
            data[TARGET].to_numpy() == 1
        )

        self.base_rate = float(data[TARGET].mean())

        if self.base_rate <= 0:
            raise ValueError("Invalid baseline rate.")

        # Precompute Boolean masks once.
        transactions = encode_transactions(data)

        self.masks = {
            column: transactions[column].to_numpy(
                dtype=bool
            )
            for column in transactions.columns
        }

    def evaluate(self, antecedent):

        conditions = rt.parse_conditions(antecedent)

        mask = np.ones(self.total, dtype=bool)

        for condition in conditions:

            condition_mask = np.zeros(
                self.total,
                dtype=bool,
            )

            for value in condition.values:

                key = f"{condition.column}={value}"

                if value == rt.MISSING:
                    condition_mask |= (
                        self.data[condition.column]
                        .isna()
                        .to_numpy()
                    )

                elif key in self.masks:
                    condition_mask |= self.masks[key]

                else:
                    raise ValueError(
                        f"Unknown item: {key}"
                    )

            mask &= condition_mask

        count = int(np.count_nonzero(mask))

        if count == 0:
            return None

        affairs = int(
            np.count_nonzero(mask & self.target)
        )

        affair_rate = affairs / count
        coverage = count / self.total

        lift = affair_rate / self.base_rate

        low, high = rt.wilson_interval(
            affair_rate,
            count,
        )

        if lift >= MIN_RISK_LIFT:
            direction = "risk"

        elif lift <= MAX_PROTECTIVE_LIFT:
            direction = "protective"

        else:
            direction = "neutral"

        return {
            "antecedent": antecedent,
            "length": len(conditions),
            "sample_count": count,
            "affair_count": affairs,
            "affair_rate": affair_rate,
            "base_rate": self.base_rate,
            "coverage": coverage,
            "support_affair": affairs / self.total,
            "support_no_affair": (
                count - affairs
            ) / self.total,
            "lift": lift,
            "rate_difference": (
                affair_rate - self.base_rate
            ),
            "ci_low": low,
            "ci_high": high,
            "direction": direction,
        }

if __name__ == "__main__":
    main()