"""Tests for task E: rules mined by sex, the sex contrast, and marriage-type clustering."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import adjusted_rand_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import cluster_marriage_types as cm  # noqa: E402
import mine_rules_by_sex as mr  # noqa: E402
import rule_tools as rt  # noqa: E402

RULES_DIR = ROOT / "results" / "rules_by_sex"
CLUSTER_DIR = ROOT / "results" / "clustering"


# ------------------------------------------------------------------ mining helpers

def brute_force_itemsets(matrix, items, min_count, max_len):
    from itertools import combinations
    found = set()
    for size in range(1, max_len + 1):
        for combo in combinations(range(len(items)), size):
            if len({items[i][0] for i in combo}) < size:
                continue
            if matrix[:, list(combo)].all(axis=1).sum() >= min_count:
                found.add(combo)
    return found


def test_apriori_matches_brute_force():
    rng = np.random.default_rng(1)
    frame = pd.DataFrame({c: rng.choice(list("abc"), 400) for c in "xyzw"})
    frame.loc[rng.random(400) < 0.1, "z"] = np.nan
    matrix, items = mr.item_matrix(frame, columns=list("xyzw"))
    frequent = mr.apriori(matrix, items, min_count=20, max_len=3)
    assert set(frequent) == brute_force_itemsets(matrix, items, 20, 3)
    for key, mask in frequent.items():
        assert np.array_equal(mask, matrix[:, list(key)].all(axis=1))


def test_blank_cells_are_not_items():
    frame = pd.DataFrame({"a": ["x", None, "y"]})
    matrix, items = mr.item_matrix(frame, columns=["a"])
    assert items == [("a", "x"), ("a", "y")]
    assert matrix.sum() == 2


def test_bh_adjust_matches_definition():
    p = np.array([0.01, 0.04, 0.03, 0.2])
    q = mr.bh_adjust(p)
    # sorted p 0.01, 0.03, 0.04, 0.2 -> p*m/rank 0.04, 0.06, 0.0533, 0.2 -> running minimum from the top
    expected = np.array([0.04, 0.16 / 3, 0.16 / 3, 0.2])
    assert np.allclose(q, expected)
    assert np.all(q >= p)


def test_productive_filter_drops_borrowed_strength():
    """x=a drives the outcome; adding an unrelated condition must not survive."""
    rng = np.random.default_rng(3)
    n = 4000
    frame = pd.DataFrame({"x": rng.choice(["a", "b"], n, p=[0.3, 0.7]),
                          "noise": rng.choice(["p", "q"], n)})
    y = (rng.random(n) < np.where(frame["x"] == "a", 0.5, 0.1)).astype(int)
    matrix, items = mr.item_matrix(frame, columns=["x", "noise"])
    frequent = mr.apriori(matrix, items, 50, 2)
    table = mr.score_itemsets(frequent, items, y)
    table["productive"] = mr.mark_productive(table, frequent, y, min_gain=2.0, alpha=0.05)
    keep = set(table.loc[table["productive"], "antecedent"])
    assert "x=a" in keep
    assert not any(" & " in rule and "x=a" in rule for rule in keep)


# ------------------------------------------------------------------ real run

@pytest.fixture(scope="module")
def mined(tmp_path_factory):
    out = tmp_path_factory.mktemp("rules_by_sex")
    return mr.run(out_dir=out, rule_path=out / "E_by_sex.csv", figures=False), out


def test_mining_uses_discovery_married_only(mined):
    result, _ = mined
    data = rt.attach_split(rt.load_gss("full"), rt.load_split())
    married = data[(data["split"] == "discovery") & (data["marital_now"] == "已婚")]
    for sex in mr.SEXES:
        assert result["summary"]["n"][sex] == int((married["sex"] == sex).sum())


def test_candidate_counts_are_exact(mined):
    """Spot-check: n and affairs of every single-condition candidate against pandas."""
    result, _ = mined
    data = mr.load_discovery()
    data = data[data["marital_now"] == "已婚"]
    single = result["candidates"][result["candidates"]["length"] == 1]
    for row in single.itertuples():
        column, value = row.antecedent.split("=", 1)
        part = data[(data["sex"] == row.sex) & (data[column] == value)]
        assert row.n == len(part)
        assert row.affairs == int(part[rt.TARGET].sum())


def test_selected_rules_meet_the_criteria(mined):
    result, _ = mined
    sel, params = result["selected"], mr.DEFAULTS
    assert len(sel)
    assert (sel["q_value"] < params["alpha"]).all()
    assert (sel["n"] >= params["min_count"]).all()
    assert sel["productive"].all()
    assert (sel["length"] <= params["handover_max_len"]).all()
    assert sel["antecedent"].map(mr._readable).all()
    risk = sel["direction"] == "risk"
    assert (sel.loc[risk, "lift"] >= params["min_lift"]).all()
    assert (sel.loc[~risk, "lift"] <= 1 / params["min_lift"]).all()
    assert not sel.duplicated(["sex", "antecedent"]).any()
    assert set(sel["kind"]) <= set(mr.KINDS)
    for (sex, kind, direction), group in sel.groupby(["sex", "kind", "direction"]):
        assert len(group) <= params["per_kind"]
    syn = sel[sel["kind"] == "synergy"]
    assert (syn["length"] == 2).all()
    assert (syn.loc[syn["direction"] == "risk", "synergy"] >= params["min_synergy"]).all()
    assert (syn.loc[syn["direction"] == "protective", "synergy"] <= 1 / params["min_synergy"]).all()


def test_sex_specific_rules_differ_between_sexes(mined):
    result, _ = mined
    sel, c = result["selected"], result["contrasts"].set_index("antecedent")
    for row in sel[sel["kind"] == "sex_specific"].itertuples():
        other = c.at[row.antecedent, "lift_women" if row.sex == "男" else "lift_men"]
        assert c.at[row.antecedent, "p_value"] < mr.DEFAULTS["contrast_p"]
        assert other < 1.1 if row.direction == "risk" else other > 1 / 1.1


def test_handover_file_is_valid_for_task_d(mined):
    _, out = mined
    rules = rt.load_rules([out / "E_by_sex.csv"])
    rt.check_vocabulary(rules, rt.load_gss("full"))
    for rule in rules:
        assert rule.source == "E"
        assert rule.population_text in {"sex=男 & marital_now=已婚", "sex=女 & marital_now=已婚"}
        assert not set(rule.columns) & {"ever_divorced", "marital_now", "attitude", "sex"}


def test_committed_rule_outputs_are_up_to_date(mined):
    _, out = mined
    committed = (ROOT / mr.RULE_FILE).read_text(encoding="utf-8")
    assert (out / "E_by_sex.csv").read_text(encoding="utf-8") == committed
    for name in ("candidate_rules.csv", "selected_rules.csv", "sex_contrast.csv", "report.md"):
        assert (out / name).read_text(encoding="utf-8") == (RULES_DIR / name).read_text(encoding="utf-8"), name


def test_contrast_is_symmetric_in_definition(mined):
    result, _ = mined
    c = result["contrasts"]
    assert np.allclose(c["ratio_of_ratios"], c["rate_ratio_men"] / c["rate_ratio_women"])
    single = c[c["length"] == 1]
    assert single["q_single"].notna().all()
    assert c.loc[c["length"] > 1, "q_single"].isna().all()


# ------------------------------------------------------------------ clustering

def test_kmodes_recovers_planted_clusters():
    rng = np.random.default_rng(0)
    centres = np.array([[0, 0, 0, 0, 0], [1, 1, 1, 1, 1], [2, 2, 2, 2, 2]])
    truth = rng.integers(3, size=600)
    x = centres[truth].copy()
    noise = rng.random(x.shape) < 0.15
    x[noise] = rng.integers(3, size=noise.sum())
    assign, found, cost = cm.kmodes(x.astype(np.int16), 3, n_init=10, seed=1)
    assert adjusted_rand_score(truth, assign) > 0.8
    assert cost == int((x != found[assign]).sum())
    sizes = np.bincount(assign)
    assert list(sizes) == sorted(sizes, reverse=True), "clusters numbered by size"


def test_kmodes_is_deterministic():
    rng = np.random.default_rng(5)
    x = rng.integers(4, size=(300, 5)).astype(np.int16)
    a = cm.kmodes(x, 3, n_init=5, seed=7)
    b = cm.kmodes(x, 3, n_init=5, seed=7)
    assert np.array_equal(a[0], b[0]) and a[2] == b[2]


@pytest.fixture(scope="module")
def clustered(tmp_path_factory):
    out = tmp_path_factory.mktemp("clustering")
    return cm.run(out_dir=out, figures=False), out


def test_outcome_is_not_a_clustering_feature(clustered):
    results, _ = clustered
    for r in results.values():
        assert not {"had_affair", "affairs"} & set(r["features"])


def test_cluster_rates_match_outcomes(clustered):
    results, _ = clustered
    for survey, r in results.items():
        outcomes = pd.read_csv(ROOT / cm.PROCESSED / f"{survey}_outcomes.csv", index_col="source_row")
        joined = r["assignments"].join(outcomes)
        rates = joined.groupby("cluster")["had_affair"].agg(["size", "mean"])
        assert np.array_equal(rates["size"].to_numpy(), r["rates"]["n"].to_numpy())
        assert np.allclose(rates["mean"].to_numpy(), r["rates"]["affair_rate"].to_numpy())
        assert r["rates"]["n"].sum() == r["n"]


def test_committed_clustering_outputs_are_up_to_date(clustered):
    _, out = clustered
    for path in sorted(CLUSTER_DIR.glob("*.csv")) + [CLUSTER_DIR / "report.md"]:
        assert (out / path.name).read_text(encoding="utf-8") == path.read_text(encoding="utf-8"), path.name


# ------------------------------------------------------------------ interaction hypotheses

import interaction_by_sex as ib  # noqa: E402

INTERACTION_DIR = ROOT / "results" / "interactions"


def test_ratio_and_verdict_on_synthetic_data():
    groups = []
    # group a: exposure 30/100 vs reference 10/100 (ratio 3); group b: 20/100 vs 20/100 (ratio 1)
    for age, (e, r) in (("young", (30, 10)), ("old", (20, 20))):
        for label, k in (("bad", e), ("good", r)):
            groups += [dict(age=age, happy=label, had_affair=int(i < k)) for i in range(100)]
    data = pd.DataFrame(groups)
    table = pd.DataFrame([dict(hypothesis_id="T1", population="", exposure="happy=bad", reference="happy=good",
                               group_a="age=young", group_b="age=old", claim="a_larger", note="")])
    out = ib.evaluate(table, data).iloc[0]
    assert out["rate_ratio_a"] == pytest.approx(3.0)
    assert out["rate_ratio_b"] == pytest.approx(1.0)
    assert out["ratio_of_ratios"] == pytest.approx(3.0)
    assert out["verdict"] == "supported"
    flipped = ib.evaluate(table.assign(claim="b_larger"), data).iloc[0]
    assert flipped["verdict"] == "not supported"


def test_interaction_discovery_numbers_match_pandas():
    results = ib.run("discovery", out_dir=Path("/tmp/e_interactions_test"), figures=False)
    data = ib.load_split("discovery")
    married = data[data["marital_now"] == "已婚"]
    young, old = ["29歲以下", "30-39歲"], ["50-59歲", "60歲以上"]
    for r in results.itertuples():
        sex = "男" if "男" in r.population else "女"
        for tag, ages in (("a", young), ("b", old)):
            part = married[(married["sex"] == sex) & married["age_group"].isin(ages)]
            exp = part.loc[part["marriage_happiness"] == "還算快樂", rt.TARGET]
            ref = part.loc[part["marriage_happiness"] == "很快樂", rt.TARGET]
            assert getattr(r, f"n_exposure_{tag}") == len(exp)
            assert getattr(r, f"rate_ratio_{tag}") == pytest.approx(exp.mean() / ref.mean())


def test_interaction_rejects_unknown_labels():
    table = pd.DataFrame([dict(hypothesis_id="T", population="sex=男", exposure="marriage_happiness=超快樂",
                               reference="marriage_happiness=很快樂", group_a="", group_b="",
                               claim="a_larger", note="")])
    with pytest.raises(ValueError, match="unknown label"):
        ib.check_labels(table, rt.load_gss("full"))


@pytest.mark.parametrize("split", ["discovery", "holdout"])
def test_committed_interaction_results_are_up_to_date(tmp_path, split):
    """Task E commits discovery/, task D commits holdout/; rerun the script after changes."""
    ib.run(split, out_dir=tmp_path, figures=False)
    for name in ("interactions.csv", "report.md"):
        assert (tmp_path / name).read_text(encoding="utf-8") == \
            (INTERACTION_DIR / split / name).read_text(encoding="utf-8"), name


# ------------------------------------------------------------------ robustness checks

import cluster_checks as cc  # noqa: E402
import rule_robustness as rr  # noqa: E402

ROBUST_DIR = ROOT / "results" / "robustness"


def test_robustness_covers_every_handover_rule():
    committed = pd.read_csv(ROBUST_DIR / "rule_robustness.csv")
    rules = pd.read_csv(ROOT / mr.RULE_FILE)
    assert list(committed["rule_id"]) == list(rules["rule_id"])
    assert committed["boot_pass"].between(0, 1).all()
    assert (committed["boot_selected"] <= committed["boot_pass"] + 1e-9).all()
    assert committed["grid_pass"].between(0, len(rr.GRID)).all()


def test_robustness_weighted_and_era_columns_are_current():
    committed = pd.read_csv(ROBUST_DIR / "rule_robustness.csv")
    fresh = rr.weighted_and_era(rr.load_population(), rr.load_handover())
    for column in fresh.columns.drop("rule_id"):
        assert np.allclose(fresh[column].to_numpy(float), committed[column].to_numpy(float), equal_nan=True), column


def test_robustness_grade_matches_definition():
    committed = pd.read_csv(ROBUST_DIR / "rule_robustness.csv")
    assert list(rr.grade(committed)) == list(committed["grade"])


def test_weighted_rate_uses_weights():
    frame = pd.DataFrame({"weight": [1.0, 3.0], rt.TARGET: [1, 0]})
    assert rr._weighted_rate(frame) == pytest.approx(0.25)


def test_bootstrap_runs_and_finds_the_strongest_rule():
    data, rules = rr.load_population(), rr.load_handover()
    out = rr.bootstrap(data, rules, n_boot=2, seed=1)
    strongest = out.set_index("rule_id").loc["E-MS01"]
    assert strongest["boot_pass"] == 1.0


def test_mantel_haenszel_removes_a_pure_confounder():
    """Exposure only goes with the strata; within strata it has no effect."""
    strata = pd.Series(["s1"] * 400 + ["s2"] * 400)
    exposed = np.array([1] * 300 + [0] * 100 + [1] * 100 + [0] * 300)
    rng = np.random.default_rng(0)
    y = (rng.random(800) < np.where(strata == "s1", 0.1, 0.5)).astype(int)
    out = cc.mantel_haenszel(exposed, y, strata)
    assert out["crude_or"] < 0.5
    assert 0.6 < out["mh_or"] < 1.6


def test_lr_test_detects_added_information():
    rng = np.random.default_rng(1)
    control = pd.Series(rng.choice(list("ab"), 2000))
    cluster = pd.Series(rng.choice(list("xy"), 2000))
    y = (rng.random(2000) < np.where(cluster == "x", 0.4, 0.1)).astype(int)
    assert cc.lr_test(control, cluster, y)["p_value"] < 1e-6
    noise = pd.Series(rng.choice(list("xy"), 2000))
    assert cc.lr_test(control, noise, y)["p_value"] > 0.001


def test_lca_recovers_planted_classes():
    rng = np.random.default_rng(2)
    truth = rng.integers(2, size=800)
    probs = np.array([[0.85, 0.1, 0.05], [0.05, 0.1, 0.85]])
    x = np.column_stack([np.array([rng.choice(3, p=probs[t]) for t in truth]) for _ in range(6)]).astype(np.int16)
    fit = cc.lca(x, 2, n_starts=5, seed=0)
    assert adjusted_rand_score(truth, fit["assign"]) > 0.8
    assert cc.lca(x, 1, 1, 0)["bic"] > fit["bic"]


def test_committed_cluster_checks_are_up_to_date(tmp_path):
    cc.run(out_dir=tmp_path)
    committed = ROOT / cc.OUT_DIR
    for path in sorted(committed.glob("*.csv")) + [committed / "report.md"]:
        assert (tmp_path / path.name).read_text(encoding="utf-8") == path.read_text(encoding="utf-8"), path.name
