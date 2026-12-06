"""Dataset contracts and failures that could invalidate the survey summaries."""

import pandas as pd
import pytest

from scripts import validate_datasets as vd


@pytest.fixture(scope="module")
def frames():
    return {name: vd.load_csv(vd.ROOT / path) for name, (path, _, _) in vd.DATASETS.items()}


def test_committed_datasets(frames):
    expected_counts = {"Fair": (4313, 2053), "AER": (451, 150),
                       "GSS full": (20795, 4430), "GSS balanced": (17423, 3914)}
    for name, frame in frames.items():
        result = vd.validate_dataset(name, frame)
        assert not result["errors"], result["errors"]
        assert (result["target"]["zero"], result["target"]["positive"]) == expected_counts[name]
        assert result["target"]["prevalence"] == pytest.approx(expected_counts[name][1] / len(frame))


@pytest.mark.parametrize("name,column,value", [
    ("Fair", "affairs", -1), ("Fair", "affairs", float("inf")),
    ("AER", "affairs", 4), ("AER", "affairs", None),
    ("GSS full", "had_affair", 2), ("GSS full", "had_affair", "unknown"),
])
def test_invalid_targets_fail(frames, name, column, value):
    frame = frames[name].copy()
    if isinstance(value, str):
        frame[column] = frame[column].astype(object)
    frame.loc[0, column] = value
    assert vd.validate_dataset(name, frame)["errors"]


def test_structure_and_required_values(frames):
    assert vd.validate_dataset("Fair", frames["Fair"].drop(columns="affairs"))["errors"]
    assert vd.validate_dataset("AER", frames["AER"].iloc[:-1])["errors"]
    frame = frames["GSS full"].copy()
    frame.loc[0, "weight"] = None
    frame.loc[1, "weight"] = -1
    frame.loc[2, "sex"] = "unexpected"
    assert len(vd.validate_dataset("GSS full", frame)["errors"]) >= 3


@pytest.mark.parametrize("content", ["", "id,id\n1,2\n", "id,year\n1,1991,extra\n", "id,year\n1\n"])
def test_malformed_files(tmp_path, content):
    path = tmp_path / "broken.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        vd.load_csv(path)


def test_missing_files_return_nonzero(tmp_path, capsys):
    assert vd.main([], root=tmp_path) == 1
    assert "cannot read" in capsys.readouterr().out


def test_gss_subset_and_balance(frames):
    result = vd.compare_gss(frames["GSS full"], frames["GSS balanced"])
    assert not result["errors"]
    assert result["absent_keys"] == result["changed_rows"] == 0
    unequal = [r for r in result["sex_by_year"] if r["balanced_male"] != r["balanced_female"]]
    assert [(r["year"], r["balanced_male"], r["balanced_female"]) for r in unequal] == [(1991, 382, 383)]
    assert result["warnings"]


def test_gss_subset_rejects_changed_or_unmatched_rows(frames):
    subset = frames["GSS balanced"].copy()
    subset.loc[0, "weight"] += 0.01
    subset.loc[1, "id"] = 999999
    result = vd.compare_gss(frames["GSS full"], subset)
    assert result["absent_keys"] == result["changed_rows"] == 1
    assert result["errors"]
    subset.loc[1, ["year", "id"]] = subset.loc[0, ["year", "id"]].to_numpy()
    assert vd.compare_gss(frames["GSS full"], subset)["errors"]
    assert any("duplicate (year, id)" in error for error in vd.validate_dataset("GSS balanced", subset)["errors"])


def test_warnings_do_not_fail_validation(frames, capsys):
    fair = vd.validate_dataset("Fair", frames["Fair"])
    assert fair["duplicates"] == 1039 and fair["warnings"] and not fair["errors"]
    assert vd.main([]) == 0
    assert "0 errors" in capsys.readouterr().out
