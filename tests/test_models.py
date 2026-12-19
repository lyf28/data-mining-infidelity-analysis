"""Tests for the multivariable models (scripts/model_comparison.py)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import model_comparison as mc  # noqa: E402
import rule_tools as rt  # noqa: E402

COMMITTED = ROOT / "results" / "models"


@pytest.fixture(scope="module")
def fresh(tmp_path_factory):
    return mc.run(out_dir=tmp_path_factory.mktemp("models"))


@pytest.mark.parametrize("name", ["summary", "odds_ratios", "model_auc", "permutation_importance"])
def test_committed_tables_are_up_to_date(fresh, name):
    """Rerun `python scripts/model_comparison.py` after the data or the code change."""
    committed = pd.read_csv(COMMITTED / f"{name}.csv")
    rerun = pd.read_csv(fresh["out"] / f"{name}.csv")
    # Forests and boosting can differ in the last digits across platforms.
    pd.testing.assert_frame_equal(rerun, committed, check_exact=False, atol=2e-3)


def test_sample_is_complete_currently_married_respondents(fresh):
    sample = fresh["sample"]
    assert (sample["marital_now"] == "已婚").all()
    assert not sample[mc.BACKGROUND + ["ever_divorced"]].isna().any().any()
    assert set(sample["attitude"]) <= set(mc.levels("attitude"))
    assert fresh["adjusted"].nobs == len(sample)


def test_crude_odds_ratio_matches_the_two_by_two_table(fresh):
    sample = fresh["sample"]
    table = pd.crosstab(sample["sex"], sample[rt.TARGET])
    by_hand = (table.loc["男", 1] / table.loc["男", 0]) / (table.loc["女", 1] / table.loc["女", 0])
    row = fresh["odds_ratios"].set_index(["column", "level"]).loc[("sex", "男")]
    assert row["crude_or"] == pytest.approx(by_hand, rel=1e-6)
    assert row["crude_low"] < row["crude_or"] < row["crude_high"]


def test_every_non_reference_level_has_a_row(fresh):
    ratios = fresh["odds_ratios"]
    expected = sum(len(mc.levels(c)) - 1 for c in mc.BACKGROUND)
    assert len(ratios) == expected
    assert (ratios["adjusted_low"] < ratios["adjusted_or"]).all()
    assert (ratios["adjusted_or"] < ratios["adjusted_high"]).all()


def test_auc_matches_scikit_learn_with_ties():
    rng = np.random.default_rng(0)
    outcome = rng.integers(0, 2, 500)
    score = rng.integers(0, 5, 500)  # many ties
    assert mc.auc(outcome, score) == pytest.approx(roc_auc_score(outcome, score))


def test_models_are_fitted_on_discovery_and_scored_on_holdout(fresh):
    sample, aucs = fresh["sample"], fresh["model_auc"]
    assert (aucs["n_train"] == (sample["split"] == "discovery").sum()).all()
    assert (aucs["n_test"] == (sample["split"] == "holdout").sum()).all()
    assert ((aucs["auc_low"] <= aucs["auc"]) & (aucs["auc"] <= aucs["auc_high"])).all()
    assert aucs["auc"].between(0.5, 0.9).all()
    assert len(aucs) == len(mc.FEATURE_SETS) * len(mc.MODELS) + len(mc.BASELINE)


def test_permutation_importance_covers_every_condition(fresh):
    importance = fresh["permutation_importance"]
    for (set_name, model), part in importance.groupby(["feature_set", "model"]):
        assert model in mc.IMPORTANCE_MODELS
        assert sorted(part["column"]) == sorted(mc.FEATURE_SETS[set_name])
