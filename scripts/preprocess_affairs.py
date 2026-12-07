"""Preprocess the committed Fair and AER CSVs separately, without network access."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "fair_1974": "data/raw/affairs_women_1974.csv",
    "aer_1969": "data/raw/affairs_both_1969.csv",
}
RENAMES = {
    "fair_1974": {
        "rate_marriage": "marriage_quality_code", "age": "age",
        "yrs_married": "years_married", "children": "children_count_code",
        "religious": "religiousness_code", "educ": "education_code",
        "occupation": "occupation_fair_code",
        "occupation_husb": "husband_occupation_fair_code", "affairs": "affairs",
    },
    "aer_1969": {
        "affairs": "affairs", "gender": "gender", "age": "age",
        "yearsmarried": "years_married", "children": "has_children",
        "religiousness": "religiousness_code", "education": "education_code",
        "occupation": "occupation_hollingshead_code", "rating": "marriage_happiness_code",
    },
}

# Sources and complete code-to-label tables are documented in docs/preprocessing.md.
FAIR_OCCUPATION = {
    1: "student", 2: "farming_semi_or_unskilled_work", 3: "white_collar",
    4: "teaching_care_arts_technical_or_skilled_work",
    5: "management_administration_or_business", 6: "advanced_degree_profession",
}
EDUCATION = {
    9: "grade_school", 12: "high_school", 14: "some_college",
    16: "college_graduate", 17: "some_graduate_school", 20: "advanced_degree",
}
AGE = {17.5: "under_20", 22: "20_24", 27: "25_29", 32: "30_34", 37: "35_39"}
# Each entry maps a numeric source code to a categorical output column.
CODEBOOKS = {
    "fair_1974": {
        "marriage_quality_code": ("marriage_quality", {
            1: "very_poor", 2: "poor", 3: "fair", 4: "good", 5: "very_good",
        }),
        "age": ("age_group", {**AGE, 42: "40_plus"}),
        "years_married": ("years_married_group", {
            0.5: "under_1_year", 2.5: "1_4_years", 6: "5_7_years", 9: "8_10_years",
            13: "over_10_years_oldest_child_under_12",
            16.5: "over_10_years_oldest_child_12_17",
            23: "over_10_years_oldest_child_18_plus",
        }),
        "children_count_code": ("children_count_group", {
            0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5.5: "five_plus",
        }),
        "religiousness_code": ("religiousness", {
            1: "not_religious", 2: "mildly_religious",
            3: "fairly_religious", 4: "strongly_religious",
        }),
        "education_code": ("education_level", EDUCATION),
        "occupation_fair_code": ("occupation_fair", FAIR_OCCUPATION),
        "husband_occupation_fair_code": ("husband_occupation_fair", FAIR_OCCUPATION),
    },
    "aer_1969": {
        "marriage_happiness_code": ("marriage_happiness", {
            1: "very_unhappy", 2: "somewhat_unhappy", 3: "average",
            4: "happier_than_average", 5: "very_happy",
        }),
        "age": ("age_group", {
            **AGE, 42: "40_44", 47: "45_49", 52: "50_54", 57: "55_plus",
        }),
        "years_married": ("years_married_group", {
            0.125: "up_to_3_months", 0.417: "4_6_months", 0.75: "6_12_months",
            1.5: "1_2_years", 4: "3_5_years", 7: "6_8_years",
            10: "9_11_years", 15: "12_plus_years",
        }),
        "religiousness_code": ("religiousness", {
            1: "anti_religious", 2: "not_at_all_religious", 3: "slightly_religious",
            4: "somewhat_religious", 5: "very_religious",
        }),
        "education_code": ("education_level", {**EDUCATION, 18: "masters_degree"}),
        # The AER dictionary gives the coding system, but no detailed job labels.
        "occupation_hollingshead_code": ("occupation_hollingshead", {
            code: f"hollingshead_reverse_{code}" for code in range(1, 8)
        }),
    },
}
NUMERIC_FEATURES = {
    "fair_1974": ["age", "years_married", "children_count_code"],
    "aer_1969": ["age", "years_married"],
}
CATEGORICAL_FEATURES = {
    "fair_1974": [
        "marriage_quality", "religiousness", "education_level",
        "occupation_fair", "husband_occupation_fair",
    ],
    "aer_1969": [
        "gender", "has_children", "marriage_happiness", "religiousness",
        "education_level", "occupation_hollingshead",
    ],
}


def load_csv(path: Path) -> pd.DataFrame:
    """Reject malformed/blank records rather than allowing pandas to skip them."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if not header or len(set(header)) != len(header):
            raise ValueError(f"{path}: missing or duplicate headers")
        for record, row in enumerate(reader, 1):
            if len(row) != len(header):
                raise ValueError(
                    f"{path}: source row {record} has {len(row)} fields; expected {len(header)}"
                )
    return pd.read_csv(path, encoding="utf-8-sig", skip_blank_lines=False)


def clean_dataset(raw: pd.DataFrame, dataset: str) -> pd.DataFrame:
    """Keep every input record and code; reject missing or undocumented values."""
    if dataset not in INPUTS:
        raise ValueError(f"Unknown dataset: {dataset}")
    if list(raw.columns) != list(RENAMES[dataset]):
        raise ValueError(f"{dataset}: expected columns {list(RENAMES[dataset])}")
    if raw.empty:
        raise ValueError(f"{dataset}: input has no records")
    frame = raw.rename(columns=RENAMES[dataset]).reset_index(drop=True).copy()
    if frame.isna().any().any():
        columns = frame.columns[frame.isna().any()].tolist()
        raise ValueError(f"{dataset}: missing values in {columns}")

    text_columns = {"gender", "has_children"} if dataset == "aer_1969" else set()
    for column in frame.columns:
        if column in text_columns:
            allowed = {"male", "female"} if column == "gender" else {"yes", "no"}
            if not frame[column].isin(allowed).all():
                raise ValueError(f"{dataset}: invalid {column} values")
        else:
            frame[column] = pd.to_numeric(frame[column], errors="raise")
            if not np.isfinite(frame[column]).all():
                raise ValueError(f"{dataset}: nonfinite {column} values")

    if frame["affairs"].lt(0).any():
        raise ValueError(f"{dataset}: affairs must be nonnegative")
    if dataset == "aer_1969" and not frame["affairs"].isin([0, 1, 2, 3, 7, 12]).all():
        raise ValueError(f"{dataset}: invalid affairs frequency codes")
    for column, (label_column, mapping) in CODEBOOKS[dataset].items():
        invalid = ~frame[column].isin(mapping)
        if invalid.any():
            values = frame.loc[invalid, column].unique().tolist()
            raise ValueError(f"{dataset}: undocumented {column} codes {values}")
        frame[label_column] = frame[column].map(mapping)
        if column.endswith("_code") and column != "children_count_code":
            frame[column] = frame[column].astype("int64")

    if dataset == "fair_1974":
        frame["has_children"] = frame["children_count_code"].gt(0).map({True: "yes", False: "no"})
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    frame["had_affair"] = frame["affairs"].gt(0).astype("int64")
    return frame


def make_outputs(cleaned: pd.DataFrame, dataset: str) -> dict[str, pd.DataFrame]:
    """Project explicit feature lists so neither target nor affair measure can leak."""
    categories = CATEGORICAL_FEATURES[dataset]
    grouped = ["age_group", "years_married_group"] + categories
    if dataset == "fair_1974":
        grouped += ["children_count_group", "has_children"]
    return {
        "cleaned": cleaned,
        "discretized": cleaned[["source_row"] + grouped + ["had_affair"]].copy(),
        "kprototypes_features": cleaned[
            ["source_row"] + NUMERIC_FEATURES[dataset] + categories
        ].copy(),
        "outcomes": cleaned[["source_row", "affairs", "had_affair"]].copy(),
    }


def run(root: Path = ROOT, output_dir: Path | None = None) -> dict[str, dict]:
    """Validate both inputs before writing the eight CSVs and feature schema."""
    output_dir = output_dir if output_dir is not None else root / "data/processed"
    outputs, schema = {}, {}
    for dataset, relative_path in INPUTS.items():
        path = root / relative_path
        outputs[dataset] = make_outputs(clean_dataset(load_csv(path), dataset), dataset)
        schema[dataset] = {
            "input_file": relative_path,
            "rows": len(outputs[dataset]["cleaned"]),
            "key_column": "source_row",
            "features_file": f"{dataset}_kprototypes_features.csv",
            "outcomes_file": f"{dataset}_outcomes.csv",
            "numeric_features": NUMERIC_FEATURES[dataset],
            "categorical_features": CATEGORICAL_FEATURES[dataset],
        }
    output_dir.mkdir(parents=True, exist_ok=True)
    for dataset, tables in outputs.items():
        for kind, frame in tables.items():
            frame.to_csv(
                output_dir / f"{dataset}_{kind}.csv",
                index=False, encoding="utf-8", lineterminator="\n",
            )
    (output_dir / "affairs_feature_schema.json").write_text(
        json.dumps(schema, indent=2) + "\n", encoding="utf-8", newline="\n",
    )
    return schema


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/processed")
    args = parser.parse_args(argv)
    try:
        schema = run(output_dir=args.output_dir)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Preprocessing failed: {error}\n")
    for dataset, fields in schema.items():
        print(f"{dataset}: preserved {fields['rows']} rows; wrote four CSVs")
    print("Wrote affairs_feature_schema.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
