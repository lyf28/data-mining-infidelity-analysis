"""Read-only integrity checks and reproducible reports for the four project CSVs."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FAIR_COLUMNS = (
    "rate_marriage age yrs_married children religious educ occupation "
    "occupation_husb affairs"
).split()
AER_COLUMNS = (
    "affairs gender age yearsmarried children religiousness education occupation rating"
).split()
GSS_COLUMNS = (
    "id year weight had_affair era sex age age_group cohort_group race education_3 "
    "religion ever_divorced marital_now marriage_happiness life_happiness "
    "has_children children_3 religiosity_3 work_status income_3 prestige_3 "
    "attitude same_religion spouse_edu_gap"
).split()
GSS_REFERENCE_YEARS = [
    1991, 1993, 1994, 1996, 1998, 2000, 2002, 2004, 2006,
    2008, 2010, 2012, 2014, 2016, 2018, 2021, 2022,
]
SPECS = {
    "fair": ("Fair (1974)", "data/raw/affairs_women_1974.csv", FAIR_COLUMNS, 6366),
    "aer": ("AER Affairs (1969)", "data/raw/affairs_both_1969.csv", AER_COLUMNS, 601),
    "gss_full": ("GSS full", "data/raw/gss_clean_full.csv", GSS_COLUMNS, 25225),
    "gss_balanced": (
        "GSS balanced", "data/processed/gss_clean_balanced.csv", GSS_COLUMNS, 21337
    ),
}
FAIR_DOMAINS = {
    "rate_marriage": [1, 2, 3, 4, 5],
    "age": [17.5, 22, 27, 32, 37, 42],
    "yrs_married": [0.5, 2.5, 6, 9, 13, 16.5, 23],
    "children": [0, 1, 2, 3, 4, 5.5],
    "religious": [1, 2, 3, 4],
    "educ": [9, 12, 14, 16, 17, 20],
    "occupation": [1, 2, 3, 4, 5, 6],
    "occupation_husb": [1, 2, 3, 4, 5, 6],
}
AER_DOMAINS = {
    "affairs": [0, 1, 2, 3, 7, 12],
    "gender": ["female", "male"],
    "age": [17.5, 22, 27, 32, 37, 42, 47, 52, 57],
    "yearsmarried": [0.125, 0.417, 0.75, 1.5, 4, 7, 10, 15],
    "children": ["no", "yes"],
    "religiousness": [1, 2, 3, 4, 5],
    "education": [9, 12, 14, 16, 17, 18, 20],
    "occupation": [1, 2, 3, 4, 5, 6, 7],
    "rating": [1, 2, 3, 4, 5],
}
# Project-specific category vocabulary, not an official GSS codebook.
# Unicode escapes preserve exact source labels while reports use English glosses.
GSS_CATEGORIES = {
    'era': {
        '1990\u5e74\u4ee3': '1990s',
        '2000\u5e74\u4ee3': '2000s',
        '2010\u5e74\u5f8c': '2010 onward',
    },
    'sex': {
        '\u5973': 'female',
        '\u7537': 'male',
    },
    'age_group': {
        '29\u6b72\u4ee5\u4e0b': '29 or younger',
        '30-39\u6b72': '30-39',
        '40-49\u6b72': '40-49',
        '50-59\u6b72': '50-59',
        '60\u6b72\u4ee5\u4e0a': '60 or older',
    },
    'cohort_group': {
        '1930\u524d\u51fa\u751f': 'before 1930',
        '1930\u5e74\u4ee3\u51fa\u751f': '1930s',
        '1940\u5e74\u4ee3\u51fa\u751f': '1940s',
        '1950\u5e74\u4ee3\u51fa\u751f': '1950s',
        '1960\u5e74\u4ee3\u51fa\u751f': '1960s',
        '1970\u5e74\u4ee3\u51fa\u751f': '1970s',
        '1980\u5f8c\u51fa\u751f': '1980 onward',
    },
    'race': {
        '\u5176\u4ed6': 'other',
        '\u767d\u4eba': 'white',
        '\u9ed1\u4eba': 'black',
    },
    'education_3': {
        '\u5927\u5b78': 'college',
        '\u7814\u7a76\u6240': 'graduate school',
        '\u9ad8\u4e2d\u4ee5\u4e0b': 'high school or below',
    },
    'religion': {
        '\u5176\u4ed6\u5b97\u6559': 'other religion',
        '\u57fa\u7763\u65b0\u6559': 'Protestant',
        '\u5929\u4e3b\u6559': 'Catholic',
        '\u7121\u5b97\u6559': 'none',
    },
    'ever_divorced': {
        '\u5426': 'no',
        '\u662f': 'yes',
    },
    'marital_now': {
        '\u5206\u5c45': 'separated',
        '\u55aa\u5076': 'widowed',
        '\u5df2\u5a5a': 'married',
        '\u96e2\u5a5a': 'divorced',
    },
    'marriage_happiness': {
        '\u4e0d\u592a\u5feb\u6a02': 'not too happy',
        '\u5f88\u5feb\u6a02': 'very happy',
        '\u9084\u7b97\u5feb\u6a02': 'pretty happy',
    },
    'life_happiness': {
        '\u4e0d\u592a\u5feb\u6a02': 'not too happy',
        '\u5f88\u5feb\u6a02': 'very happy',
        '\u9084\u7b97\u5feb\u6a02': 'pretty happy',
    },
    'has_children': {
        '\u6709': 'yes',
        '\u6c92\u6709': 'no',
    },
    'children_3': {
        '1\u52302\u500b': '1-2',
        '3\u500b\u4ee5\u4e0a': '3 or more',
        '\u6c92\u6709': 'none',
    },
    'religiosity_3': {
        '\u4e2d(\u5076\u723e\u53bb)': 'medium (occasional attendance)',
        '\u4f4e(\u5e7e\u4e4e\u4e0d\u53bb\u6559\u5802)': 'low (almost never attends)',
        '\u9ad8(\u5e7e\u4e4e\u6bcf\u9031\u53bb)': 'high (almost weekly attendance)',
    },
    'work_status': {
        '\u5168\u8077': 'full time',
        '\u5176\u4ed6': 'other',
        '\u517c\u8077': 'part time',
        '\u5931\u696d': 'unemployed',
        '\u6301\u5bb6': 'keeping house',
        '\u9000\u4f11': 'retired',
    },
    'income_3': {
        '\u4e2d': 'medium',
        '\u4f4e': 'low',
        '\u7121\u6536\u5165\u6216\u672a\u56de\u7b54': 'no income or unanswered',
        '\u9ad8': 'high',
    },
    'prestige_3': {
        '\u4e2d': 'medium',
        '\u4f4e': 'low',
        '\u9ad8': 'high',
    },
    'attitude': {
        '\u5b8c\u5168\u6c92\u932f': 'not wrong at all',
        '\u5e7e\u4e4e\u7e3d\u662f\u932f': 'almost always wrong',
        '\u6709\u6642\u932f': 'sometimes wrong',
        '\u7e3d\u662f\u932f': 'always wrong',
    },
    'same_religion': {
        '\u4e0d\u540c': 'different',
        '\u76f8\u540c': 'same',
    },
    'spouse_edu_gap': {
        '\u76f8\u540c': 'same',
        '\u914d\u5076\u8f03\u4f4e': 'spouse lower',
        '\u914d\u5076\u8f03\u9ad8': 'spouse higher',
    },
}


def distribution(series, labels=None):
    """Return deterministic counts, including missing values, with English labels."""
    counts = {}
    for value, count in series.value_counts(dropna=False).items():
        if pd.isna(value):
            label = "<missing>"
        elif labels and value in labels:
            label = labels[value]
        elif isinstance(value, str):
            label = value.encode("unicode_escape").decode("ascii")
        else:
            label = str(value)
        counts[label] = int(count)
    return dict(sorted(counts.items()))


def read_csv(path):
    """Reject ambiguous headers and ragged records before pandas type inference."""
    content = path.read_bytes()
    text = content.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text), strict=True)
    header = next(reader, [])
    if not header or any(not name.strip() for name in header):
        raise ValueError("CSV has an empty or missing header")
    if len(header) != len(set(header)):
        raise ValueError("CSV has duplicate column names")
    for line, row in enumerate(reader, start=2):
        if len(row) != len(header):
            raise ValueError(f"CSV record {line} has {len(row)} fields; expected {len(header)}")
    return pd.read_csv(io.StringIO(text)), hashlib.sha256(content).hexdigest()


def validate_dataset(key, frame, sha256=None):
    """Validate one loaded dataset without changing it or deriving a saved label."""
    name, path, columns, expected_rows = SPECS[key]
    result = {
        "name": name, "file": path, "sha256": sha256,
        "rows": len(frame), "columns": len(frame.columns),
        "dtypes": {c: str(t) for c, t in frame.dtypes.items()},
        "missing": {c: int(n) for c, n in frame.isna().sum().items()},
        "duplicate_rows": int(frame.duplicated().sum()),
        "duplicate_groups": int(frame.loc[frame.duplicated(keep=False)].drop_duplicates().shape[0]),
        "categories": {}, "numeric": {}, "errors": [], "warnings": [],
    }
    errors, warnings = result["errors"], result["warnings"]
    if list(frame.columns) != columns:
        errors.append(f"Expected ordered columns {columns}; observed {list(frame.columns)}")
    if frame.empty:
        errors.append("Dataset has no records")
    if len(frame) != expected_rows:
        message = f"Observed {len(frame)} rows; reference count is {expected_rows}"
        (warnings if key.startswith("gss") else errors).append(message)
    if result["duplicate_rows"]:
        warnings.append(
            f"{result['duplicate_rows']} repeated rows beyond first occurrences "
            f"in {result['duplicate_groups']} identical-value groups; no respondent IDs "
            "are available in Fair/AER to determine whether these repeat people."
            if key in ("fair", "aer") else "Identical GSS rows exist"
        )
    if not set(columns).issubset(frame.columns):
        return result

    is_gss = key.startswith("gss")
    numeric_columns = ["id", "year", "weight", "had_affair", "age"] if is_gss else [
        c for c in columns if key == "fair" or c not in ("gender", "children")
    ]
    numeric = {}
    for column in numeric_columns:
        series = pd.to_numeric(frame[column], errors="coerce")
        numeric[column] = series
        invalid = frame[column].notna() & (series.isna() | ~np.isfinite(series))
        if invalid.any():
            errors.append(f"{column}: {int(invalid.sum())} nonnumeric or nonfinite values")
        finite = series[np.isfinite(series)]
        result["numeric"][column] = {
            "min": float(finite.min()) if len(finite) else None,
            "max": float(finite.max()) if len(finite) else None,
            "mean": float(finite.mean()) if len(finite) else None,
        }
    required = ["id", "year", "weight", "had_affair", "sex"] if is_gss else columns
    for column in required:
        if result["missing"][column]:
            errors.append(f"{column}: {result['missing'][column]} missing required values")
    if is_gss and any(result["missing"].values()):
        warnings.append("GSS covariate missingness exists; blank cells do not identify missingness reasons.")

    domains = GSS_CATEGORIES if is_gss else FAIR_DOMAINS if key == "fair" else AER_DOMAINS
    for column, allowed in domains.items():
        result["categories"][column] = distribution(
            frame[column], allowed if isinstance(allowed, dict) else None
        )
        unexpected = frame[column].notna() & ~frame[column].isin(allowed)
        if unexpected.any():
            values = distribution(frame.loc[unexpected, column])
            message = f"{column}: values outside documented/project vocabulary: {values}"
            (warnings if is_gss and column != "sex" else errors).append(message)

    target = numeric["had_affair" if is_gss else "affairs"]
    valid_target = target.isin([0, 1]) if is_gss else target.notna() & np.isfinite(target) & target.ge(0)
    if not valid_target.all():
        errors.append(f"Target has {int((~valid_target).sum())} invalid or missing values")
    positive = int((target[valid_target] > 0).sum())
    negative = int((target[valid_target] == 0).sum())
    result["target"] = {
        "definition": "had_affair (stored 0/1)" if is_gss else "affairs > 0 (in memory only)",
        "negative": negative, "positive": positive,
        "invalid": int((~valid_target).sum()), "valid": int(valid_target.sum()),
        "prevalence": positive / int(valid_target.sum()) if valid_target.any() else None,
    }
    if not is_gss:
        result["categories"]["affair_label"] = {"0": negative, "1": positive}
        if key == "aer":
            result["categories"]["affairs"] = distribution(frame.affairs)
        result["gender"] = distribution(frame.gender) if key == "aer" else None
        return result

    result["gender"] = result["categories"]["sex"]
    result["years"] = distribution(frame.year)
    if not numeric["year"].isin(GSS_REFERENCE_YEARS).all():
        warnings.append("year: values outside the committed extract's reference years require review")
    result["identifiers"] = {
        "duplicate_id_rows": int(frame.duplicated("id").sum()),
        "duplicate_year_id_rows": int(frame.duplicated(["year", "id"]).sum()),
    }
    if result["identifiers"]["duplicate_id_rows"]:
        warnings.append("id repeats across years; use (year, id), not id alone. Person linkage is undocumented.")
    if result["identifiers"]["duplicate_year_id_rows"]:
        errors.append("Duplicate (year, id) identifiers")
    for column in ("id", "year"):
        series = numeric[column]
        if (series.notna() & ((series % 1 != 0) | (series <= 0))).any():
            errors.append(f"{column}: identifiers must be positive integers")
    if (numeric["weight"] <= 0).any():
        errors.append("weight: weights must be positive and finite")
    age = numeric["age"]
    if (age.notna() & ~age.between(18, 89)).any():
        warnings.append("age: values outside observed project range 18-89 require review")
    expected_age_group = pd.cut(age, [0, 29, 39, 49, 59, np.inf], labels=list(GSS_CATEGORIES["age_group"]))
    age_bad = age.notna() & (frame.age_group.isna() | frame.age_group.ne(expected_age_group.astype(object)))
    age_extra = age.isna() & frame.age_group.notna()
    expected_era = numeric["year"].map(
        lambda year: "1990\u5e74\u4ee3" if year < 2000 else "2000\u5e74\u4ee3" if year < 2010 else "2010\u5e74\u5f8c"
    )
    children_known = frame.has_children.notna() & frame.children_3.notna()
    child_bad = children_known & frame.has_children.eq("\u6c92\u6709").ne(frame.children_3.eq("\u6c92\u6709"))
    result["consistency"] = {
        "age_group_mismatches": int(age_bad.sum()),
        "age_group_present_without_age": int(age_extra.sum()),
        "era_mismatches": int(frame.era.ne(expected_era).sum()),
        "children_mismatches": int(child_bad.sum()),
        "children_missingness_mismatches": int(frame.has_children.isna().ne(frame.children_3.isna()).sum()),
        "cohort_present_without_age": int((age.isna() & frame.cohort_group.notna()).sum()),
    }
    for check, count in result["consistency"].items():
        if count:
            warnings.append(f"{check}: {count} rows require transformation provenance review")
    warnings.append("had_affair recoding, weight source, category cutoffs, and GSS selection rules are undocumented.")
    return result


def compare_gss(full, balanced):
    """Check membership and all fields using unique survey-year respondent keys."""
    result = {"errors": [], "warnings": [], "by_year": [], "category_changes": {}}
    keys = ["year", "id"]
    if list(full.columns) != GSS_COLUMNS or list(balanced.columns) != GSS_COLUMNS:
        result["errors"].append("GSS comparison requires the expected schemas")
        return result
    if any(d[keys].isna().any().any() or d.duplicated(keys).any() for d in (full, balanced)):
        result["errors"].append("GSS membership comparison requires unique, nonmissing (year, id)")
        return result
    left = balanced.set_index(keys)
    right = full.set_index(keys)
    absent = ~left.index.isin(right.index)
    result["absent_keys"] = int(absent.sum())
    common = left.loc[~absent]
    original = right.reindex(common.index)
    equal = common.eq(original) | (common.isna() & original.isna())
    result["changed_fields"] = {c: int((~equal[c]).sum()) for c in common.columns}
    result["changed_rows"] = int((~equal.all(axis=1)).sum())
    result["matching_rows"] = int(equal.all(axis=1).sum())
    if result["absent_keys"] or result["changed_rows"]:
        result["errors"].append(
            f"Balanced subset: {result['absent_keys']} absent keys, {result['changed_rows']} changed rows"
        )
    for year in sorted(set(full.year) | set(balanced.year)):
        f, b = full.loc[full.year == year], balanced.loc[balanced.year == year]
        fc, bc = distribution(f.sex, GSS_CATEGORIES["sex"]), distribution(b.sex, GSS_CATEGORIES["sex"])
        male, female = bc.get("male", 0), bc.get("female", 0)
        others = len(b) - male - female
        result["by_year"].append({
            "year": int(year), "full_rows": len(f), "balanced_rows": len(b),
            "full_male": fc.get("male", 0), "full_female": fc.get("female", 0),
            "balanced_male": male, "balanced_female": female, "other_or_missing": others,
            "exact_balance": bool(len(b) > 0 and male == female and others == 0),
            "full_share": len(f) / len(full) if len(full) else None,
            "balanced_share": len(b) / len(balanced) if len(balanced) else None,
            "full_positive": int(f.had_affair.eq(1).sum()),
            "balanced_positive": int(b.had_affair.eq(1).sum()),
        })
    unequal = [r["year"] for r in result["by_year"] if not r["exact_balance"]]
    if unequal:
        result["warnings"].append(f"Gender counts are not exactly equal in years: {unequal}")
    for column, labels in GSS_CATEGORIES.items():
        f, b = distribution(full[column], labels), distribution(balanced[column], labels)
        result["category_changes"][column] = {
            value: {
                "full_count": f.get(value, 0), "balanced_count": b.get(value, 0),
                "share_change_pp": 100 * (b.get(value, 0) / len(balanced) - f.get(value, 0) / len(full))
                if len(full) and len(balanced) else None,
            } for value in sorted(set(f) | set(b))
        }
    result["warnings"].append(
        "Balancing changes the sample composition. Equal sex counts do not establish "
        "population representativeness; retained original weights do not document an adjustment for selection."
    )
    return result


def validate_repository(root=ROOT):
    report = {"datasets": {}, "gss_comparison": {}, "errors": [], "warnings": []}
    frames = {}
    for key, (name, path, _, _) in SPECS.items():
        try:
            frame, digest = read_csv(root / path)
        except (OSError, ValueError, UnicodeError, csv.Error, pd.errors.ParserError) as exc:
            report["errors"].append(f"{name}: cannot read {path}: {exc}")
            continue
        frames[key] = frame
        report["datasets"][key] = validate_dataset(key, frame, digest)
    if {"gss_full", "gss_balanced"}.issubset(frames) and not any(
        report["datasets"][key]["errors"] for key in ("gss_full", "gss_balanced")
    ):
        report["gss_comparison"] = compare_gss(frames["gss_full"], frames["gss_balanced"])
    else:
        report["warnings"].append("GSS comparison was not run: an input is unreadable or failed integrity checks.")
    for section in [*report["datasets"].values(), report["gss_comparison"]]:
        name = section.get("name", "GSS comparison")
        for level in ("errors", "warnings"):
            report[level].extend(f"{name}: {message}" for message in section.get(level, []))
    return report


def table(headers, rows):
    def escape(value):
        return str(value).replace("|", "\\|").replace("\n", " ")
    return [
        "| " + " | ".join(map(escape, headers)) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *("| " + " | ".join(map(escape, row)) + " |" for row in rows),
        "",
    ]


def percent(value):
    return "undefined" if value is None else f"{100 * value:.3f}%"


def render_report(report):
    """Render only calculated findings plus explicitly qualified interpretation."""
    datasets = report["datasets"]
    lines = [
        "# Data quality report", "",
        "Generated by `python scripts/validate_datasets.py --write-report`. "
        "For all category changes and numeric ranges, run with `--json`.", "",
        "All counts and prevalence estimates are unweighted. Prevalence uses valid target "
        "rows only; invalid targets are reported separately. Duplicate counts exclude the first "
        "occurrence. Missingness means pandas CSV missing tokens, including blank cells; "
        "a category such as 'no income or unanswered' is not a blank.", "",
        "## Summary", "",
        f"Critical failures: **{len(report['errors'])}**. Informational warnings: **{len(report['warnings'])}**. "
        "Zero failures means the implemented integrity checks passed; it does not verify provenance or representativeness.", "",
    ]
    lines += table(
        ["Dataset", "Rows", "Columns", "Missing cells", "Repeated rows", "Outcome 0", "Outcome 1", "Invalid target", "Prevalence"],
        [[d["name"], d["rows"], d["columns"], sum(d["missing"].values()), d["duplicate_rows"],
          d.get("target", {}).get("negative", "not checked"), d.get("target", {}).get("positive", "not checked"),
          d.get("target", {}).get("invalid", "not checked"), percent(d.get("target", {}).get("prevalence"))]
         for d in datasets.values()],
    )
    for key, d in datasets.items():
        lines += [f"## {d['name']}", "", f"Source file: `{d['file']}`.", "",
                  f"SHA-256: `{d['sha256']}`.", "",
                  f"Repeated rows: {d['duplicate_rows']} in {d['duplicate_groups']} identical-value groups.", ""]
        if "target" in d:
            lines += [f"Target: `{d['target']['definition']}`.", ""]
        if "identifiers" in d:
            ids = d["identifiers"]
            lines += [f"Repeated `id` rows: {ids['duplicate_id_rows']}; repeated `(year, id)` rows: "
                      f"{ids['duplicate_year_id_rows']}. Cross-year reuse is consistent with survey-local "
                      "numbering; original ID provenance and person linkage remain unverified.", ""]
        lines += table(["Column", "Inferred pandas dtype", "Missing", "Missing %"], [
            [c, dtype, d["missing"][c], percent(d["missing"][c] / d["rows"] if d["rows"] else None)]
            for c, dtype in d["dtypes"].items()
        ])
        lines += ["### Category distributions", ""]
        if key.startswith("gss"):
            lines += ["English glosses for GSS labels describe observed project categories, not verified original recodes. "
                      "Raw label spellings are retained as Unicode escapes in the script vocabulary.", ""]
        lines += table(["Column", "Value: count"], [
            [c, "; ".join(f"{v}: {n}" for v, n in counts.items())]
            for c, counts in d["categories"].items()
        ])
        if key == "fair":
            lines += ["No gender or year column is stored. The women-only population and 1974 survey "
                      "date come from source documentation; these cannot be checked row by row.", ""]
        elif key == "aer":
            lines += ["No survey year column is stored; 1969 comes from source documentation.", ""]
        if "consistency" in d:
            lines += table(["Internal consistency check", "Flagged rows"], d["consistency"].items())
            weight = d["numeric"]["weight"]
            lines += [f"Stored weights: min {weight['min']}, max {weight['max']}, mean {weight['mean']}. "
                      "Weight variable provenance and applicability to the selected sample are undocumented.", ""]
    comparison = report["gss_comparison"]
    if "matching_rows" in comparison:
        lines += ["## GSS subset and survey-year comparison", "",
                  f"Matched unchanged rows: {comparison['matching_rows']}; absent `(year, id)` keys: "
                  f"{comparison['absent_keys']}; changed rows: {comparison['changed_rows']}. "
                  "All shared fields were compared, treating paired missing cells as equal.", "",
                  "The table includes every year observed in either file. Extra or missing sex categories "
                  "are counted separately and prevent an exact-balance result.", ""]
        years = comparison["by_year"]
        exact = sum(row["exact_balance"] for row in years)
        removed_male = sum(row["full_male"] - row["balanced_male"] for row in years)
        removed_female = sum(row["full_female"] - row["balanced_female"] for row in years)
        lines += [f"Exact balance holds in {exact} of {len(years)} years. "
                  f"Selection removes {removed_male} male and {removed_female} female rows. "
                  "The year table locates each imbalance; the selection algorithm and its reason remain undocumented.", ""]
        full_target = datasets["gss_full"]["target"]["prevalence"]
        balanced_target = datasets["gss_balanced"]["target"]["prevalence"]
        lines += [f"Unweighted target prevalence changes from {percent(full_target)} to {percent(balanced_target)}, "
                  f"a change of {100 * (balanced_target - full_target):+.3f} percentage points. "
                  "Year-specific positive counts and denominators appear below.", ""]
        lines += table(
            ["Year", "Full male", "Full female", "Balanced male", "Balanced female", "Other/missing (balanced)",
             "Exact balance", "Full year share", "Balanced year share", "Full positive / total", "Balanced positive / total"],
            [[r["year"], r["full_male"], r["full_female"], r["balanced_male"], r["balanced_female"], r["other_or_missing"],
              r["exact_balance"], percent(r["full_share"]), percent(r["balanced_share"]),
              f"{r['full_positive']} / {r['full_rows']}", f"{r['balanced_positive']} / {r['balanced_rows']}"]
             for r in comparison["by_year"]],
        )
        lines += ["### Composition changes", "",
                  "Changes are balanced share minus full share, in percentage points (pp), within each "
                  "column and including missing rows in the denominator. These are descriptive changes, "
                  "not significance tests. All categorical columns are included in JSON output.", ""]
        lines += table(["Column", "Category", "Full count", "Balanced count", "Share change (pp)"], [
            [column, value, change["full_count"], change["balanced_count"], f"{change['share_change_pp']:+.3f}"]
            for column in ("sex", "marital_now", "education_3", "race")
            for value, change in comparison["category_changes"][column].items()
        ])
    lines += ["## Findings and unresolved questions", "",
              "Fair/AER repeated profiles cannot establish duplicated respondents: coarse category coding "
              "can produce identical profiles. No records have been removed. The original magazine samples "
              "are not a basis for population prevalence estimates; see [dataset documentation](datasets.md).", "",
              "GSS files are transformed project data. Confirm the original release, inclusion rules, "
              "`had_affair` mapping (including reserved codes), weight identity, all bin boundaries, "
              "missingness handling, and the balancing method/seed with the provider. "
              "Observed selection alone cannot establish the algorithm or explain a one-row imbalance. "
              "The cohort label without age needs source-record review; birth cohort consistency cannot "
              "be fully tested without the original birth-year field.", "",
              "## Critical failures", ""]
    lines += [f"- {message}" for message in report["errors"]] or ["None."]
    lines += ["", "## Informational warnings", ""]
    lines += [f"- {message}" for message in report["warnings"]] or ["None."]
    lines += ["", "## Check policy", "",
              "Exit 1: unreadable/malformed CSV, schema mismatch, empty data, Fair/AER shape or "
              "missingness failure, invalid numeric/target values, unexpected Fair/AER categories, "
              "invalid GSS sex/keys/weights, duplicate composite keys, or absent/changed subset rows. "
              "Exit 0 permits informational warnings: reported GSS count differences, repeated survey "
              "profiles, covariate missingness, project vocabulary/consistency flags, imperfect gender "
              "balance, or unverified provenance. No data are imputed, recoded on disk, or regenerated.", ""]
    return "\n".join(lines)


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print deterministic machine-readable details")
    parser.add_argument("--write-report", action="store_true", help="Refresh docs/data_quality.md only")
    args = parser.parse_args(argv)
    report = validate_repository(root)
    markdown = render_report(report)
    if args.write_report:
        destination = root / "docs" / "data_quality.md"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(markdown, encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) if args.json else markdown)
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
