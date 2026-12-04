from pathlib import Path

import statsmodels.api as sm

# Define project directories.
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Load Dataset A: Fair (1974).
women = sm.datasets.fair.load_pandas().data

# Load Dataset B: AER Affairs (1969).
both = sm.datasets.get_rdataset("Affairs", "AER").data

# Validate dataset dimensions.
assert women.shape == (6366, 9), (
    f"Unexpected Fair dataset shape: {women.shape}"
)
assert both.shape == (601, 9), (
    f"Unexpected AER Affairs dataset shape: {both.shape}"
)

# Save the original datasets without preprocessing.
women.to_csv(
    RAW_DIR / "affairs_women_1974.csv",
    index=False,
)
both.to_csv(
    RAW_DIR / "affairs_both_1969.csv",
    index=False,
)

# Display basic dataset statistics.
for name, df in [
    ("Fair", women),
    ("AER Affairs", both),
]:
    print(f"\n{name}: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    print(f"Missing values: {df.isna().sum().sum()}")
    print(f"Affair = Yes: {(df['affairs'] > 0).sum()}")
    print(f"Affair = No: {(df['affairs'] == 0).sum()}")

print(f"\nDatasets saved to: {RAW_DIR}")
