"""Exercise integrity failures, subset matching, and the checked-in data findings."""

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from scripts import validate_datasets as validator

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def frames():
    return {key: pd.read_csv(ROOT / spec[1]) for key, spec in validator.SPECS.items()}


def test_checked_in_datasets_and_deterministic_report():
    first = validator.validate_repository(ROOT)
    second = validator.validate_repository(ROOT)
    assert not first["errors"]
    assert first == second
    assert validator.render_report(first) == (ROOT / "docs/data_quality.md").read_text(encoding="utf-8")
    expected = {
        "fair": (6366, 9, 0, 1039, 4313, 2053),
        "aer": (601, 9, 0, 24, 451, 150),
        "gss_full": (25225, 25, 0, 0, 20795, 4430),
        "gss_balanced": (21337, 25, 0, 0, 17423, 3914),
    }
    for key, (rows, columns, invalid, duplicates, negative, positive) in expected.items():
        actual = first["datasets"][key]
        assert (actual["rows"], actual["columns"], actual["target"]["invalid"],
                actual["duplicate_rows"], actual["target"]["negative"],
                actual["target"]["positive"]) == (rows, columns, invalid, duplicates, negative, positive)
        assert actual["target"]["prevalence"] == pytest.approx(positive / rows)
    comparison = first["gss_comparison"]
    assert comparison["matching_rows"] == 21337
    assert comparison["absent_keys"] == comparison["changed_rows"] == 0
    assert [r["year"] for r in comparison["by_year"] if not r["exact_balance"]] == [1991]
    assert comparison["by_year"][0]["balanced_male"] == 382
    assert comparison["by_year"][0]["balanced_female"] == 383


@pytest.mark.parametrize("key,column,value,fragment", [
    ("fair", "affairs", -1, "Target"),
    ("fair", "affairs", float("inf"), "nonfinite"),
    ("fair", "children", 99, "vocabulary"),
    ("fair", "age", None, "missing required"),
    ("aer", "gender", "unknown", "vocabulary"),
    ("aer", "affairs", 4, "vocabulary"),
    ("gss_full", "had_affair", 2, "Target"),
    ("gss_full", "had_affair", None, "Target"),
    ("gss_full", "weight", 0, "weights must"),
    ("gss_full", "weight", float("inf"), "nonfinite"),
    ("gss_full", "weight", None, "missing required"),
    ("gss_full", "sex", "unknown", "vocabulary"),
    ("gss_full", "id", 1.5, "positive integers"),
])
def test_invalid_values_are_critical(frames, key, column, value, fragment):
    frame = frames[key].copy()
    if value == 1.5:
        frame[column] = frame[column].astype(float)
    frame.loc[0, column] = value
    result = validator.validate_dataset(key, frame)
    assert any(fragment in error for error in result["errors"])


def test_nonnumeric_target_does_not_become_negative(frames):
    frame = frames["fair"].copy()
    frame["affairs"] = frame.affairs.astype(object)
    frame.loc[0, "affairs"] = "unanswered"
    result = validator.validate_dataset("fair", frame)
    assert result["errors"]
    assert result["target"]["invalid"] == 1
    assert result["target"]["valid"] == len(frame) - 1


def test_schema_shape_and_missing_file_failures(frames, tmp_path):
    assert validator.validate_dataset("fair", frames["fair"].drop(columns="affairs"))["errors"]
    assert validator.validate_dataset("aer", frames["aer"].iloc[:-1])["errors"]
    report = validator.validate_repository(tmp_path)
    assert len(report["errors"]) == 4
    assert validator.main(["--json"], root=tmp_path) == 1


@pytest.mark.parametrize("content", [
    "id,id\n1,2\n", "id,year\n1,1991,extra\n", "id,year\n1\n", "", "id,\n1,2\n",
])
def test_malformed_csv_is_rejected(tmp_path, content):
    path = tmp_path / "broken.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        validator.read_csv(path)


def test_gss_duplicate_keys_are_critical_but_cross_year_ids_are_not(frames):
    frame = frames["gss_full"].copy()
    original = validator.validate_dataset("gss_full", frame)
    assert original["identifiers"]["duplicate_id_rows"] == 21224
    assert not original["errors"]
    frame.loc[1, ["year", "id"]] = frame.loc[0, ["year", "id"]].to_numpy()
    assert any("Duplicate (year, id)" in e for e in validator.validate_dataset("gss_full", frame)["errors"])
    assert validator.compare_gss(frame, frames["gss_balanced"])["errors"]


def test_subset_detects_absent_key_and_changed_field(frames):
    balanced = frames["gss_balanced"].copy()
    balanced.loc[0, "weight"] += 0.01
    balanced.loc[1, "id"] = -1
    result = validator.compare_gss(frames["gss_full"], balanced)
    assert result["absent_keys"] == 1
    assert result["changed_rows"] == 1
    assert result["changed_fields"]["weight"] == 1
    assert result["errors"]


def test_approximate_balance_is_a_warning_and_paired_missing_cells_match(frames):
    result = validator.compare_gss(frames["gss_full"], frames["gss_balanced"])
    assert not result["errors"]
    assert result["warnings"]
    assert not any(result["changed_fields"].values())
    changed = result["category_changes"]["sex"]
    assert changed["female"]["share_change_pp"] == pytest.approx(
        100 * (10669 / 21337 - 14557 / 25225)
    )


def test_unknown_covariate_and_inconsistent_groups_are_warnings(frames):
    frame = frames["gss_full"].copy()
    frame.loc[0, "income_3"] = "undocumented"
    frame.loc[0, "age_group"] = next(iter(validator.GSS_CATEGORIES["age_group"]))
    frame.loc[0, "children_3"] = "\u6c92\u6709"
    result = validator.validate_dataset("gss_full", frame)
    assert not result["errors"]
    assert any("income_3" in w for w in result["warnings"])
    assert result["consistency"]["age_group_mismatches"] == 1
    assert result["consistency"]["children_mismatches"] == 1


def test_bad_gss_input_skips_comparison_and_returns_failure(frames, tmp_path, capsys):
    for key, (_, relative, _, _) in validator.SPECS.items():
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        frame = frames[key].copy()
        if key == "gss_full":
            frame["year"] = frame.year.astype(object)
            frame.loc[0, "year"] = "invalid"
        frame.to_csv(destination, index=False)
    assert validator.main(["--json"], root=tmp_path) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["errors"]
    assert not report["gss_comparison"]


def test_cli_is_offline_and_independent_of_working_directory(tmp_path):
    completed = subprocess.run(
        [sys.executable, str(ROOT / "scripts/validate_datasets.py"), "--json"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert not json.loads(completed.stdout)["errors"]
