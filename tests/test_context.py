"""Tests for the distribution check and the era context (instructor's suggestions)."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import era_context as ec  # noqa: E402
import pattern_distributions as pdist  # noqa: E402
import rule_tools as rt  # noqa: E402


@pytest.fixture(scope="module")
def gss():
    return rt.load_gss("full")


def test_pattern_summary_matches_committed(gss):
    committed = pd.read_csv(ROOT / "results/distributions/pattern_summary.csv")
    patterns = pdist.load_patterns()
    assert list(patterns["rule_id"]) == list(committed["rule_id"])
    for (_, row), (_, saved) in zip(patterns.iterrows(), committed.iterrows()):
        summary, groups = pdist.profile(gss, row)
        assert summary["n"] == saved["n"]
        assert summary["rate"] == pytest.approx(saved["rate"], abs=1e-4)
        era = [g for g in groups if g["group"] == "era"]
        assert sum(g["n"] for g in era) == summary["n"]


def test_group_shares_sum_to_one(gss):
    row = pdist.load_patterns().iloc[0]
    _, groups = pdist.profile(gss, row)
    frame = pd.DataFrame(groups)
    for name, part in frame.groupby("group"):
        if name == "age_group":  # a few respondents have no recorded age
            assert part["population_share"].sum() <= 1.0
            continue
        assert part["match_share"].sum() == pytest.approx(1.0)
        assert part["population_share"].sum() == pytest.approx(1.0)


def test_era_table_matches_committed(gss):
    committed = pd.read_csv(ROOT / "results/era_context/era_table.csv", index_col="indicator")
    fresh = ec.era_table(gss)
    pd.testing.assert_frame_equal(fresh.round(4), committed, check_names=False, check_dtype=False)
    assert fresh.loc["respondents"].sum() == len(gss)


def test_cohort_rates_cover_everyone_with_a_cohort(gss):
    cohorts = ec._rate(gss, ["cohort_group", "sex"])
    assert cohorts["n"].sum() == gss["cohort_group"].notna().sum()
    assert set(cohorts["cohort_group"]) == set(ec.COHORTS)


import cluster_gss as cg  # noqa: E402


def test_hamming_silhouette_matches_brute_force():
    rng = np.random.default_rng(0)
    x = rng.integers(0, 3, size=(60, 4)).astype(np.int16)
    assign = rng.integers(0, 3, size=60)
    d = (x[:, None, :] != x[None, :, :]).sum(axis=2).astype(float)
    scores = []
    for i in range(len(x)):
        own = assign == assign[i]
        if own.sum() == 1:
            scores.append(0.0)
            continue
        a = d[i, own].sum() / (own.sum() - 1)
        b = min(d[i, assign == c].mean() for c in set(assign) - {assign[i]})
        scores.append((b - a) / max(a, b))
    assert cg.silhouette(x, assign, [3, 3, 3, 3]) == pytest.approx(np.mean(scores))


def test_adjusted_rand_and_auc():
    a = np.array([0, 0, 1, 1, 2, 2])
    assert cg.adjusted_rand(a, a) == pytest.approx(1.0)
    assert cg.adjusted_rand(a, np.array([5, 5, 7, 7, 9, 9])) == pytest.approx(1.0)
    y = np.array([0, 0, 1, 1])
    assert cg.auc(np.array([0.1, 0.2, 0.8, 0.9]), y) == pytest.approx(1.0)
    assert cg.auc(np.array([0.5, 0.5, 0.5, 0.5]), y) == pytest.approx(0.5)


def test_gss_clusters_match_committed():
    committed = json.loads((ROOT / "results/clustering_gss/checks.json").read_text(encoding="utf-8"))
    frame = cg.married()
    assert len(frame) == committed["all"]["n"]
    params = {**cg.DEFAULTS, "n_boot": 2}
    for name, features in cg.FEATURE_SETS.items():
        r = cg.analyse(params, features, frame=frame)
        assert r["k"] == committed[name]["k"]
        assert r["checks"]["silhouette"] == pytest.approx(committed[name]["silhouette"], abs=1e-6)
        saved = pd.read_csv(ROOT / f"results/clustering_gss/{name}_assignments.csv")
        assert (r["frame"]["cluster"].to_numpy() == saved["cluster"].to_numpy()).all()
        assert not set(features) & {"had_affair", "sex", "age_group", "era"}
