"""Check EDA denominators, survey definitions, reproducibility and figure files."""

import hashlib
import shutil

import numpy as np
import pandas as pd
from PIL import Image
import pytest

from scripts import eda_affairs as eda


@pytest.fixture(scope="module")
def inputs():
    return eda.load_inputs()


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    directory = tmp_path_factory.mktemp("eda")
    protected = [path for path in (eda.ROOT / "data").rglob("*") if path.is_file()]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
    tables = eda.run(results_dir=directory / "tables", figures_dir=directory / "figures")
    assert before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
    return directory, tables


@pytest.mark.parametrize("dataset,total,positives", [
    ("fair_1974", 6366, 2053), ("aer_1969", 601, 150),
])
def test_overall_counts_and_category_denominators(inputs, generated, dataset, total, positives):
    frames, schema = inputs
    tables = generated[1][dataset]
    overview = tables["overview"].iloc[0]
    assert overview["total_observations"] == total
    assert overview["positive_count"] == positives
    assert overview["positive_proportion"] == pytest.approx(positives / total)
    assert set(tables["categories"]["feature"]) == set(schema[dataset]["categorical_features"])
    for feature, rows in tables["categories"].groupby("feature"):
        assert rows["n"].sum() == total
        assert rows["positive_count"].sum() == positives
        assert rows["sample_proportion"].sum() == pytest.approx(1)
        for row in rows.itertuples():
            matching = frames[dataset][frames[dataset][feature] == row.category]
            assert row.n == len(matching)
            assert row.positive_count == matching["had_affair"].sum()
            assert row.positive_proportion == pytest.approx(row.positive_count / row.n)
            assert row.small_group == (row.n < 30)


def test_hand_calculated_counts_include_repeated_profiles_and_empty_categories():
    frame = pd.DataFrame({"group": ["a", "a", "a", "b"], "had_affair": [1, 1, 0, 0]})
    result = eda.summarize(frame, {"group": ["a", "b", "unused"]})
    rows = result["categories"].set_index("category")
    assert rows["n"].to_dict() == {"a": 3, "b": 1, "unused": 0}
    assert rows.loc["a", "positive_count"] == 2
    assert rows.loc["a", "positive_proportion"] == pytest.approx(2 / 3)
    assert rows.loc["a", "sample_proportion"] == 0.75
    assert rows.loc["b", "positive_proportion"] == 0
    assert np.isnan(rows.loc["unused", "positive_proportion"])
    assert rows.loc["unused", "small_group"]
    assert result["descriptive"].iloc[0]["observed_categories"] == 2


def test_small_group_threshold_and_mode_ties():
    frame = pd.DataFrame({"group": ["b"] * 30 + ["a"] * 30 + ["small"] * 29,
                          "had_affair": [0] * 89})
    result = eda.summarize(frame, {"group": ["a", "b", "small"]})
    rows = result["categories"].set_index("category")
    assert not rows.loc["a", "small_group"]
    assert rows.loc["small", "small_group"]
    description = result["descriptive"].iloc[0]
    assert description["most_common_category"] == "a"
    assert description["most_common_n"] == 30
    assert description["most_common_proportion"] == pytest.approx(30 / 89)


def test_dataset_specific_labels_and_numerical_code_order(inputs):
    frames, schema = inputs
    fair = eda.category_orders("fair_1974", schema["fair_1974"]["categorical_features"])
    aer = eda.category_orders("aer_1969", schema["aer_1969"]["categorical_features"])
    assert fair["age_group"][-1] == "40_plus"
    assert aer["age_group"][-1] == "55_plus" and "40_44" in aer["age_group"]
    assert fair["years_married_group"][-3:] == [
        "over_10_years_oldest_child_under_12", "over_10_years_oldest_child_12_17",
        "over_10_years_oldest_child_18_plus",
    ]
    assert "children_count_group" in fair and "has_children" not in fair
    assert "has_children" in aer and "children_count_group" not in aer
    assert fair["marriage_quality"][0] == "very_poor"
    assert aer["marriage_happiness"][0] == "very_unhappy"
    assert fair["religiousness"][0] == "not_religious"
    assert aer["religiousness"][0] == "anti_religious"
    assert "masters_degree" not in fair["education_level"]
    assert aer["education_level"][-2:] == ["masters_degree", "advanced_degree"]
    for dataset, orders in (("fair_1974", fair), ("aer_1969", aer)):
        result = eda.summarize(frames[dataset], orders)
        for feature, labels in orders.items():
            assert result["categories"].query("feature == @feature")["category"].tolist() == labels
        # These are categorical summaries, with no numerical-code means or quartiles.
        assert result["descriptive"]["nonmissing_count"].eq(len(frames[dataset])).all()
        assert result["descriptive"]["missing_count"].eq(0).all()


@pytest.mark.parametrize("dataset,feature,category,n,positive", [
    ("fair_1974", "marriage_quality", "very_poor", 99, 74),
    ("fair_1974", "marriage_quality", "very_good", 2684, 487),
    ("fair_1974", "years_married_group", "under_1_year", 370, 16),
    ("fair_1974", "religiousness", "strongly_religious", 656, 119),
    ("aer_1969", "marriage_happiness", "very_unhappy", 16, 8),
    ("aer_1969", "marriage_happiness", "very_happy", 232, 34),
    ("aer_1969", "has_children", "yes", 430, 123),
    ("aer_1969", "education_level", "grade_school", 7, 2),
])
def test_reported_findings(generated, dataset, feature, category, n, positive):
    rows = generated[1][dataset]["categories"].set_index(["feature", "category"])
    row = rows.loc[(feature, category)]
    assert row["n"] == n and row["positive_count"] == positive
    assert row["positive_proportion"] == pytest.approx(positive / n)


def test_deterministic_outputs_and_committed_summaries(generated, tmp_path, inputs):
    first, _ = generated
    eda.run(results_dir=tmp_path / "tables", figures_dir=tmp_path / "figures")
    for folder, count in (("tables", 6), ("figures", 5)):
        files = list((first / folder).iterdir())
        assert len(files) == count
        for path in files:
            assert path.read_bytes() == (tmp_path / folder / path.name).read_bytes()
            if folder == "tables":
                assert path.read_bytes() == (eda.ROOT / "results/eda" / path.name).read_bytes()
                assert b"\r\n" not in path.read_bytes()
    frames, schema = inputs
    for dataset, frame in frames.items():
        orders = eda.category_orders(dataset, schema[dataset]["categorical_features"])
        original = eda.summarize(frame, orders)
        shuffled = eda.summarize(frame.sample(frac=1, random_state=42), orders)
        for kind in original:
            pd.testing.assert_frame_equal(original[kind], shuffled[kind])


@pytest.mark.parametrize("name", eda.FIGURES)
def test_figure_files_are_valid_and_slide_sized(generated, name):
    for directory in (generated[0] / "figures", eda.ROOT / "reports/figures/eda"):
        path = directory / f"{name}.png"
        with Image.open(path) as figure:
            assert figure.format == "PNG" and figure.size == (3200, 1800)
            figure.verify()
        with Image.open(path) as figure:
            assert np.asarray(figure.convert("RGB")).std() > 15


@pytest.mark.parametrize("problem", ["duplicate_key", "missing_row", "bad_target", "inconsistent_target", "unknown_label"])
def test_invalid_processed_inputs_fail(tmp_path, problem):
    processed = tmp_path / "data/processed"
    processed.mkdir(parents=True)
    schema_path = eda.ROOT / "data/processed/affairs_feature_schema.json"
    shutil.copyfile(schema_path, processed / schema_path.name)
    for dataset in eda.SURVEYS:
        for kind in ("clustering_features", "outcomes"):
            name = f"{dataset}_{kind}.csv"
            shutil.copyfile(eda.ROOT / "data/processed" / name, processed / name)
    if problem in ("duplicate_key", "unknown_label"):
        path = processed / "aer_1969_clustering_features.csv"
        frame = pd.read_csv(path)
        if problem == "duplicate_key":
            frame.loc[1, "source_row"] = frame.loc[0, "source_row"]
        else:
            frame.loc[0, "age_group"] = "unknown"
    else:
        path = processed / "aer_1969_outcomes.csv"
        frame = pd.read_csv(path)
        if problem == "missing_row":
            frame = frame.iloc[:-1]
        else:
            frame.loc[0, "had_affair"] = 2 if problem == "bad_target" else 1
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        eda.load_inputs(tmp_path)


def test_display_labels_retain_child_age_distinctions():
    assert eda.display_label("over_10_years_oldest_child_under_12") == "Over 10 years\noldest child under 12"
    assert eda.display_label("over_10_years_oldest_child_12_17") == "Over 10 years\noldest child 12-17"
    assert eda.display_label("over_10_years_oldest_child_18_plus") == "Over 10 years\noldest child 18+"
    assert eda.display_label("20_24") == "20-24"
