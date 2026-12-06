"""Check the four survey CSVs without changing them. Use --details for diagnostics."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GSS_COLUMNS = (
    "id year weight had_affair era sex age age_group cohort_group race education_3 "
    "religion ever_divorced marital_now marriage_happiness life_happiness has_children "
    "children_3 religiosity_3 work_status income_3 prestige_3 attitude same_religion spouse_edu_gap"
).split()
DATASETS = {
    "Fair": ("data/raw/affairs_women_1974.csv", 6366, (
        "rate_marriage age yrs_married children religious educ occupation occupation_husb affairs"
    ).split()),
    "AER": ("data/raw/affairs_both_1969.csv", 601, (
        "affairs gender age yearsmarried children religiousness education occupation rating"
    ).split()),
    "GSS full": ("data/raw/gss_clean_full.csv", 25225, GSS_COLUMNS),
    "GSS balanced": ("data/processed/gss_clean_balanced.csv", 21337, GSS_COLUMNS),
}
FAIR_CODES = {
    "rate_marriage": range(1, 6), "religious": range(1, 5),
    "occupation": range(1, 7), "occupation_husb": range(1, 7),
    "age": [17.5, 22, 27, 32, 37, 42], "yrs_married": [0.5, 2.5, 6, 9, 13, 16.5, 23],
    "children": [0, 1, 2, 3, 4, 5.5], "educ": [9, 12, 14, 16, 17, 20],
}
AER_CODES = {
    "affairs": [0, 1, 2, 3, 7, 12], "gender": ["male", "female"],
    "children": ["yes", "no"], "religiousness": range(1, 6), "rating": range(1, 6),
    "occupation": range(1, 8), "education": [9, 12, 14, 16, 17, 18, 20],
    "age": [17.5, 22, 27, 32, 37, 42, 47, 52, 57],
    "yearsmarried": [0.125, 0.417, 0.75, 1.5, 4, 7, 10, 15],
}
SEX = {"\u7537": "male", "\u5973": "female"}
GSS_YEARS = [1991, 1993, 1994, 1996, 1998, 2000, 2002, 2004, 2006,
             2008, 2010, 2012, 2014, 2016, 2018, 2021, 2022]


def load_csv(path):
    """Check record widths and headers so malformed rows are not silently accepted."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if not header or any(not column.strip() for column in header) or len(set(header)) != len(header):
            raise ValueError("missing or duplicate CSV headers")
        for line, row in enumerate(reader, 2):
            if len(row) != len(header):
                raise ValueError(f"record {line}: expected {len(header)} fields, found {len(row)}")
    return pd.read_csv(path, encoding="utf-8-sig")


def validate_dataset(name, frame):
    """Return measured counts and separate integrity errors from descriptive warnings."""
    path, rows, columns = DATASETS[name]
    result = {
        "file": path, "rows": len(frame), "columns": len(frame.columns),
        "missing": frame.isna().sum().astype(int).to_dict(),
        "duplicates": int(frame.duplicated().sum()), "errors": [], "warnings": [],
        "dtypes": frame.dtypes.astype(str).to_dict(),
    }
    errors, warnings = result["errors"], result["warnings"]
    if frame.shape != (rows, len(columns)):
        errors.append(f"expected {rows} rows x {len(columns)} columns; found {frame.shape}")
    if list(frame.columns) != columns:
        errors.append(f"expected columns: {', '.join(columns)}")
        return result
    gss = name.startswith("GSS")
    required = ["id", "year", "weight", "had_affair", "sex"] if gss else columns
    for column in required:
        if result["missing"][column]:
            errors.append(f"{column}: {result['missing'][column]} missing required values")
    numeric_columns = ["id", "year", "weight", "had_affair", "age"] if gss else [
        c for c in columns if name == "Fair" or c not in ("gender", "children")
    ]
    numeric = frame[numeric_columns].apply(pd.to_numeric, errors="coerce")
    for column in numeric_columns:
        bad = frame[column].notna() & ~np.isfinite(numeric[column])
        if bad.any():
            errors.append(f"{column}: {int(bad.sum())} nonnumeric or nonfinite values")
    outcome = numeric["had_affair" if gss else "affairs"]
    valid = outcome.isin([0, 1]) if gss else np.isfinite(outcome) & outcome.ge(0)
    if not valid.all():
        errors.append(f"outcome: {int((~valid).sum())} invalid or missing values")
    result["target"] = {
        "zero": int(outcome[valid].eq(0).sum()), "positive": int(outcome[valid].gt(0).sum()),
        "invalid": int((~valid).sum()),
        "prevalence": float(outcome[valid].gt(0).mean()) if valid.any() else None,
    }
    domains = {"sex": SEX, "year": GSS_YEARS} if gss else FAIR_CODES if name == "Fair" else AER_CODES
    for column, allowed in domains.items():
        bad = frame[column].notna() & ~frame[column].isin(allowed)
        if bad.any():
            errors.append(f"{column}: {int(bad.sum())} values outside expected codes")
    if result["duplicates"]:
        warnings.append(f"{result['duplicates']} repeated rows beyond first occurrences; retain for review")
    if gss:
        for column in ("id", "year"):
            if ((numeric[column] <= 0) | (numeric[column] % 1 != 0)).any():
                errors.append(f"{column}: expected positive integers")
        if (numeric.weight <= 0).any():
            errors.append("weight: expected positive values")
        if (numeric.age.notna() & ~numeric.age.between(18, 120)).any():
            errors.append("age: outside the adult plausibility range 18-120")
        result["duplicate_ids"] = int(frame.duplicated("id").sum())
        if frame.duplicated(["year", "id"]).any():
            errors.append("duplicate (year, id) keys")
        result["cohort_without_age"] = int((frame.age.isna() & frame.cohort_group.notna()).sum())
        if result["cohort_without_age"]:
            warnings.append(f"{result['cohort_without_age']} rows have a cohort label without age")
        if sum(result["missing"].values()):
            warnings.append("covariate missingness exists; reasons are not recorded")
    result["categories"] = {
        c: {str(value): int(count) for value, count in sorted(
            frame[c].value_counts().items(), key=lambda item: str(item[0])
        )}
        for c in columns if c not in ("id", "weight") and frame[c].nunique() <= 20
    }
    return result


def compare_gss(full, balanced):
    """Compare every subset field using survey-year respondent keys, allowing paired blanks."""
    keys = ["year", "id"]
    result = {"errors": [], "warnings": []}
    if any(d[keys].isna().any().any() or d.duplicated(keys).any() for d in (full, balanced)):
        result["errors"].append("subset comparison requires unique, nonmissing (year, id) keys")
        return result
    source, subset = full.set_index(keys), balanced.set_index(keys)
    present = subset.index.isin(source.index)
    selected = subset.loc[present]
    original = source.reindex(selected.index)
    equal = selected.eq(original) | (selected.isna() & original.isna())
    result["absent_keys"] = int((~present).sum())
    result["changed_rows"] = int((~equal.all(axis=1)).sum())
    if result["absent_keys"] or result["changed_rows"]:
        result["errors"].append(
            f"subset has {result['absent_keys']} absent keys and {result['changed_rows']} changed rows"
        )
    counts = []
    for label, frame in (("full", full), ("balanced", balanced)):
        counts.append(pd.crosstab(frame.year, frame.sex).reindex(columns=SEX, fill_value=0)
                      .rename(columns=SEX).add_prefix(f"{label}_"))
    by_year = pd.concat(counts, axis=1).fillna(0).astype(int).sort_index()
    result["sex_by_year"] = by_year.reset_index().to_dict("records")
    unequal = by_year.index[by_year.balanced_male != by_year.balanced_female].tolist()
    if unequal:
        result["warnings"].append(f"unequal male/female counts in balanced years: {unequal}")
    return result


def validate_all(root=ROOT):
    """Read each file independently; continue reporting if one input fails."""
    results, frames = {}, {}
    for name, (relative_path, _, _) in DATASETS.items():
        try:
            frames[name] = load_csv(root / relative_path)
            results[name] = validate_dataset(name, frames[name])
        except (OSError, ValueError, csv.Error) as error:
            results[name] = {"errors": [f"cannot read {relative_path}: {error}"], "warnings": []}
    comparison = {"errors": [], "warnings": ["GSS comparison skipped because an input failed validation"]}
    if all(name in frames and not results[name]["errors"] for name in ("GSS full", "GSS balanced")):
        comparison = compare_gss(frames["GSS full"], frames["GSS balanced"])
    return {"datasets": results, "gss": comparison}


def print_summary(report):
    print("Dataset          Rows  Cols  Missing  Duplicates  Target 0  Target 1  Positive %")
    for name, result in report["datasets"].items():
        if "target" not in result:
            continue
        target = result["target"]
        prevalence = f"{100 * target['prevalence']:.3f}" if target["prevalence"] is not None else "n/a"
        print(f"{name:<14} {result['rows']:>6} {result['columns']:>5} "
              f"{sum(result['missing'].values()):>8} {result['duplicates']:>11} "
              f"{target['zero']:>9} {target['positive']:>9} {prevalence:>11}")
    if "sex_by_year" in report["gss"]:
        print("\nGSS sex counts by year (unweighted):")
        print(pd.DataFrame(report["gss"]["sex_by_year"]).to_string(index=False))
        print(f"Subset: {report['gss']['absent_keys']} absent keys; {report['gss']['changed_rows']} changed rows")
    errors = warnings = 0
    for name, result in [*report["datasets"].items(), ("GSS comparison", report["gss"])]:
        for level in ("errors", "warnings"):
            for message in result[level]:
                print(f"{level.upper()}: {name}: {message}")
        errors += len(result["errors"])
        warnings += len(result["warnings"])
    print(f"\n{errors} errors; {warnings} warnings. All rates are unweighted; no files were changed.")


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="print per-column diagnostics as JSON")
    args = parser.parse_args(argv)
    report = validate_all(root)
    if args.details:
        print(json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False))
    else:
        print_summary(report)
    return int(any(result["errors"] for result in [*report["datasets"].values(), report["gss"]]))


if __name__ == "__main__":
    raise SystemExit(main())
