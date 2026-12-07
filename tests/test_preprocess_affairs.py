"""Contracts for codebook recoding, record preservation and outcome separation."""

import hashlib
import json
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from scripts import preprocess_affairs as pa


@pytest.fixture(scope="module")
def raw_frames():
    return {name: pa.load_csv(pa.ROOT / path) for name, path in pa.INPUTS.items()}


@pytest.fixture(scope="module")
def outputs(raw_frames):
    return {
        name: pa.make_outputs(pa.clean_dataset(frame, name), name)
        for name, frame in raw_frames.items()
    }


@pytest.mark.parametrize("dataset,rows,positives", [
    ("fair_1974", 6366, 2053), ("aer_1969", 601, 150),
])
def test_labels_and_record_preservation(raw_frames, outputs, dataset, rows, positives):
    raw = raw_frames[dataset]
    original = raw.copy(deep=True)
    cleaned = outputs[dataset]["cleaned"]
    assert cleaned["had_affair"].sum() == positives
    assert set(cleaned["had_affair"]) == {0, 1}
    np.testing.assert_array_equal(cleaned["had_affair"], raw["affairs"].gt(0).astype(int))
    for table in outputs[dataset].values():
        assert len(table) == rows
        assert table["source_row"].tolist() == list(range(1, rows + 1))
        assert not table.isna().any().any()
    # All original values and their order survive, including repeated profiles.
    restored = cleaned[list(pa.RENAMES[dataset].values())].rename(
        columns={new: old for old, new in pa.RENAMES[dataset].items()}
    )
    pd.testing.assert_frame_equal(restored, raw, check_dtype=False)
    assert restored.duplicated().sum() == raw.duplicated().sum()
    pa.clean_dataset(raw, dataset)
    pd.testing.assert_frame_equal(raw, original)


def test_target_uses_positive_measure_not_integer_count(raw_frames):
    raw = pd.concat([raw_frames["fair_1974"].iloc[:1]] * 3, ignore_index=True)
    raw["affairs"] = [0, 1e-12, 0.1111111]
    assert pa.clean_dataset(raw, "fair_1974")["had_affair"].tolist() == [0, 1, 1]
    raw = pd.concat([raw_frames["aer_1969"].iloc[:1]] * 6, ignore_index=True)
    raw["affairs"] = [0, 1, 2, 3, 7, 12]
    assert pa.clean_dataset(raw, "aer_1969")["had_affair"].tolist() == [0, 1, 1, 1, 1, 1]


@pytest.mark.parametrize("dataset,column,code,label_column,expected", [
    ("fair_1974", "rate_marriage", 1, "marriage_quality", "very_poor"),
    ("fair_1974", "rate_marriage", 5, "marriage_quality", "very_good"),
    ("aer_1969", "rating", 1, "marriage_happiness", "very_unhappy"),
    ("aer_1969", "rating", 4, "marriage_happiness", "happier_than_average"),
    ("aer_1969", "rating", 5, "marriage_happiness", "very_happy"),
    ("fair_1974", "religious", 1, "religiousness", "not_religious"),
    ("fair_1974", "religious", 4, "religiousness", "strongly_religious"),
    ("aer_1969", "religiousness", 1, "religiousness", "anti_religious"),
    ("aer_1969", "religiousness", 5, "religiousness", "very_religious"),
    ("fair_1974", "age", 42, "age_group", "40_plus"),
    ("aer_1969", "age", 42, "age_group", "40_44"),
    ("aer_1969", "age", 57, "age_group", "55_plus"),
    ("fair_1974", "yrs_married", 13, "years_married_group", "over_10_years_oldest_child_under_12"),
    ("fair_1974", "yrs_married", 16.5, "years_married_group", "over_10_years_oldest_child_12_17"),
    ("fair_1974", "yrs_married", 23, "years_married_group", "over_10_years_oldest_child_18_plus"),
    ("aer_1969", "yearsmarried", 0.125, "years_married_group", "up_to_3_months"),
    ("aer_1969", "yearsmarried", 0.417, "years_married_group", "4_6_months"),
    ("aer_1969", "yearsmarried", 10, "years_married_group", "9_11_years"),
    ("aer_1969", "yearsmarried", 15, "years_married_group", "12_plus_years"),
    ("fair_1974", "children", 5.5, "children_count_group", "five_plus"),
    ("fair_1974", "children", 0, "has_children", "no"),
    ("fair_1974", "educ", 17, "education_level", "some_graduate_school"),
    ("aer_1969", "education", 18, "education_level", "masters_degree"),
    ("fair_1974", "occupation", 1, "occupation_fair", "student"),
    ("fair_1974", "occupation_husb", 6, "husband_occupation_fair", "advanced_degree_profession"),
    ("aer_1969", "occupation", 1, "occupation_hollingshead", "hollingshead_reverse_1"),
    ("aer_1969", "occupation", 7, "occupation_hollingshead", "hollingshead_reverse_7"),
])
def test_codebook_meanings(raw_frames, dataset, column, code, label_column, expected):
    raw = raw_frames[dataset].iloc[:1].copy()
    raw[column] = code
    assert pa.clean_dataset(raw, dataset).iloc[0][label_column] == expected


@pytest.mark.parametrize("dataset", pa.INPUTS)
def test_all_documented_codes_are_accepted(raw_frames, dataset):
    for column, (label_column, mapping) in pa.CODEBOOKS[dataset].items():
        source_column = {new: old for old, new in pa.RENAMES[dataset].items()}[column]
        raw = pd.concat([raw_frames[dataset].iloc[:1]] * len(mapping), ignore_index=True)
        raw[source_column] = list(mapping)
        cleaned = pa.clean_dataset(raw, dataset)
        assert cleaned[label_column].tolist() == list(mapping.values())
        assert cleaned[column].tolist() == list(mapping)


@pytest.mark.parametrize("dataset", pa.INPUTS)
def test_unknown_codes_and_missing_values_fail(raw_frames, dataset):
    # Test each field, including predictors, so map() can never create silent NaNs.
    for column in raw_frames[dataset].columns:
        for invalid in (None, "unknown", float("inf"), -1):
            raw = raw_frames[dataset].iloc[:1].astype(object).copy()
            raw.loc[0, column] = invalid
            with pytest.raises(ValueError):
                pa.clean_dataset(raw, dataset)
    raw = raw_frames[dataset].iloc[:1].copy()
    with pytest.raises(ValueError, match="expected columns"):
        pa.clean_dataset(raw.drop(columns="affairs"), dataset)
    with pytest.raises(ValueError, match="no records"):
        pa.clean_dataset(raw.iloc[:0], dataset)


@pytest.mark.parametrize("column,value", [
    ("affairs", 4), ("age", 42.5), ("yearsmarried", 0.5),
    ("religiousness", 6), ("education", 19), ("occupation", 8), ("rating", 0),
])
def test_numeric_undocumented_aer_codes_fail(raw_frames, column, value):
    raw = raw_frames["aer_1969"].iloc[:1].copy()
    raw[column] = value
    with pytest.raises(ValueError):
        pa.clean_dataset(raw, "aer_1969")


@pytest.mark.parametrize("dataset", pa.INPUTS)
def test_features_exclude_outcomes_keys_and_redundant_encodings(outputs, dataset):
    features = outputs[dataset]["clustering_features"].set_index("source_row")
    assert list(features) == pa.NUMERIC_FEATURES[dataset] + pa.CATEGORICAL_FEATURES[dataset]
    assert not {"affairs", "had_affair", "source_row"}.intersection(features.columns)
    assert all(pd.api.types.is_numeric_dtype(features[c]) for c in pa.NUMERIC_FEATURES[dataset])
    assert all(features[c].map(type).eq(str).all() for c in pa.CATEGORICAL_FEATURES[dataset])
    outcomes = outputs[dataset]["outcomes"].set_index("source_row")
    assert list(outcomes) == ["affairs", "had_affair"]
    assert features.index.equals(outcomes.index)
    grouped = outputs[dataset]["discretized"].drop(columns=["source_row", "had_affair"])
    assert all(grouped[c].map(type).eq(str).all() for c in grouped)
    pd.testing.assert_frame_equal(grouped, features.reset_index(drop=True))


@pytest.mark.parametrize("dataset", pa.INPUTS)
def test_grouped_codes_are_categorical_predictors(outputs, dataset):
    features = outputs[dataset]["clustering_features"]
    assert pa.NUMERIC_FEATURES[dataset] == []
    assert {"age_group", "years_married_group"}.issubset(features.columns)
    assert not {"age", "years_married", "children_count_code"}.intersection(features.columns)
    # The default must not introduce an artificial continuous feature for K-Prototypes.
    assert all(features[c].map(type).eq(str).all() for c in features if c != "source_row")
    if dataset == "fair_1974":
        assert "children_count_group" in features
        cleaned = outputs[dataset]["cleaned"]
        for code, label in {
            13: "over_10_years_oldest_child_under_12",
            16.5: "over_10_years_oldest_child_12_17",
            23: "over_10_years_oldest_child_18_plus",
        }.items():
            rows = cleaned["years_married"].eq(code)
            assert rows.any()
            assert features.loc[rows, "years_married_group"].eq(label).all()


def test_child_presence_is_available_without_duplicate_evidence(outputs):
    cleaned = outputs["fair_1974"]["cleaned"]
    expected = cleaned["children_count_group"].ne("none").map({True: "yes", False: "no"})
    pd.testing.assert_series_equal(cleaned["has_children"], expected, check_names=False)
    for dataset, tables in outputs.items():
        for kind in ("discretized", "clustering_features"):
            columns = tables[kind].columns
            assert columns.is_unique
            if dataset == "fair_1974":
                assert "children_count_group" in columns
                assert "has_children" not in columns
            else:
                assert "has_children" in columns
                assert "children_count_group" not in columns


def test_non_equivalent_measurements_remain_distinct(outputs):
    fair = outputs["fair_1974"]["cleaned"]
    aer = outputs["aer_1969"]["cleaned"]
    assert "children_count_code" in fair and "children_count_code" not in aer
    assert "marriage_quality" in fair and "marriage_quality" not in aer
    assert "marriage_happiness" in aer and "marriage_happiness" not in fair
    assert "husband_occupation_fair" in fair and "husband_occupation_fair" not in aer
    assert "gender" in aer and "gender" not in fair


@pytest.mark.parametrize("content", [
    "", "a,a\n1,2\n", "a,b\n1,2,3\n", "a,b\n1\n", "a,b\n1,2\n\n3,4\n",
])
def test_malformed_csv_is_rejected(tmp_path, content):
    path = tmp_path / "broken.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        pa.load_csv(path)


def test_invalid_second_input_writes_nothing(tmp_path, raw_frames):
    for dataset, path in pa.INPUTS.items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = raw_frames[dataset].copy()
        if dataset == "aer_1969":
            raw.loc[0, "rating"] = 99
        raw.to_csv(target, index=False)
    with pytest.raises(ValueError, match="marriage_happiness_code"):
        pa.run(root=tmp_path)
    assert not (tmp_path / "data/processed").exists()


def test_reproducible_files_schemas_and_protected_inputs(tmp_path):
    protected = list((pa.ROOT / "data/raw").glob("*.csv")) + [
        pa.ROOT / "data/processed/gss_clean_balanced.csv",
    ]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
    first, second = tmp_path / "first", tmp_path / "second"
    pa.run(output_dir=first)
    pa.run(output_dir=second)
    assert len(list(first.iterdir())) == 9
    for path in first.iterdir():
        assert path.read_bytes() == (second / path.name).read_bytes()
        assert path.read_bytes() == (pa.ROOT / "data/processed" / path.name).read_bytes()
        assert b"\r\n" not in path.read_bytes()
    schema = json.loads((first / "affairs_feature_schema.json").read_text())
    for dataset, fields in schema.items():
        assert fields["input_file"] == pa.INPUTS[dataset]
        assert fields["features_file"] == f"{dataset}_clustering_features.csv"
        assert not (pa.ROOT / "data/processed" / f"{dataset}_kprototypes_features.csv").exists()
        features = pd.read_csv(first / fields["features_file"], index_col=fields["key_column"])
        outcomes = pd.read_csv(first / fields["outcomes_file"], index_col=fields["key_column"])
        assert len(features) == len(outcomes) == fields["rows"]
        assert features.index.equals(outcomes.index)
        assert list(features) == fields["numeric_features"] + fields["categorical_features"]
        assert fields["numeric_features"] == []
        assert all(features[c].map(type).eq(str).all() for c in fields["categorical_features"])
    assert before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}


def test_input_line_endings_do_not_change_outputs(tmp_path):
    for path in pa.INPUTS.values():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((pa.ROOT / path).read_text(encoding="utf-8").encode("utf-8"))
    first, second = tmp_path / "lf", tmp_path / "crlf"
    pa.run(root=tmp_path, output_dir=first)
    for path in pa.INPUTS.values():
        target = tmp_path / path
        target.write_bytes(target.read_bytes().replace(b"\n", b"\r\n"))
    pa.run(root=tmp_path, output_dir=second)
    for path in first.iterdir():
        assert path.read_bytes() == (second / path.name).read_bytes()


def test_cli_runs_outside_repository(tmp_path):
    result = subprocess.run(
        [sys.executable, str(pa.ROOT / "scripts/preprocess_affairs.py"),
         "--output-dir", str(tmp_path / "generated")],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "preserved 6366 rows" in result.stdout
    assert "preserved 601 rows" in result.stdout
    assert len(list((tmp_path / "generated").iterdir())) == 9
