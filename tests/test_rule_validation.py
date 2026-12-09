"""Tests for task D: holdout split, rule files, checks, verdicts and the decision tree."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import decision_tree as dt  # noqa: E402
import rule_tools as rt  # noqa: E402
import validate_rules as vr  # noqa: E402

RESULTS = ROOT / "results" / "validation" / "full"
HEADER = "rule_id,source,direction,antecedent,population,note\n"


@pytest.fixture(scope="module")
def data():
    return rt.attach_split(rt.load_gss("full"), rt.load_split())


@pytest.fixture(scope="module")
def fresh_run(tmp_path_factory):
    return vr.run("full", out_dir=tmp_path_factory.mktemp("validation"))


def write(tmp_path, text, name="rules.csv", encoding="utf-8"):
    path = tmp_path / name
    path.write_text(text, encoding=encoding)
    return path


def synthetic(n=1200, seed=0):
    """Rows where x=a has a 60% outcome rate and x=b 10%, spread over every check."""
    rng = np.random.default_rng(seed)
    i = np.arange(n)
    frame = pd.DataFrame({
        "year": 2000,
        "id": i,
        "weight": rng.uniform(0.5, 1.5, n),
        "era": np.array(["1990年代", "2000年代", "2010年後"])[i % 3],
        "sex": np.where(i % 2 == 0, "男", "女"),
        "ever_divorced": np.where(i % 4 < 2, "否", "是"),
        "x": np.where(i % 5 == 0, "a", "b"),
        "split": np.where(i % 10 < 3, "holdout", "discovery"),
    })
    frame[rt.TARGET] = (rng.random(n) < np.where(frame["x"] == "a", 0.6, 0.1)).astype(int)
    return frame


# ------------------------------------------------------------------ split

def test_committed_split_is_reproducible_and_stratified(data):
    full = rt.load_gss("full")
    committed = rt.load_split()
    pd.testing.assert_frame_equal(rt.make_split(full), committed)
    assert len(committed) == len(full) == len(committed.drop_duplicates(rt.KEYS))
    strata = data.groupby(["year", "sex", rt.TARGET])["split"]
    holdout = strata.apply(lambda s: (s == "holdout").sum())
    # Every stratum holds round(30%) of its respondents in the holdout.
    assert ((holdout - 0.3 * strata.size()).abs() <= 0.5).all()


def test_split_covers_balanced_extract():
    balanced = rt.attach_split(rt.load_gss("balanced"), rt.load_split())
    assert balanced["split"].isin(["discovery", "holdout"]).all()


def test_attach_split_rejects_unknown_respondents():
    frame = pd.DataFrame({"year": [1991], "id": [10**9], "sex": ["男"], rt.TARGET: [0]})
    with pytest.raises(ValueError, match="missing from the split file"):
        rt.attach_split(frame, rt.load_split())


# ------------------------------------------------------------- rule files

def test_parse_conditions_handles_alternatives_and_spacing():
    parsed = rt.parse_conditions(" attitude = 有時錯 | 完全沒錯 & sex=男 ")
    assert parsed == (rt.Condition("attitude", ("有時錯", "完全沒錯")), rt.Condition("sex", ("男",)))
    assert rt.parse_conditions("") == rt.parse_conditions(float("nan")) == ()


@pytest.mark.parametrize("text", ["sex", "sex=", "=男", "sex=男 & & age_group"])
def test_parse_conditions_rejects_malformed_text(text):
    with pytest.raises(ValueError, match="column=value"):
        rt.parse_conditions(text)


def test_parse_conditions_rejects_repeated_column():
    with pytest.raises(ValueError, match="appears twice"):
        rt.parse_conditions("sex=男 & sex=女")


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp950"])
def test_load_rules_reads_excel_encodings(tmp_path, encoding):
    body = HEADER + "E1,E,risk,marriage_happiness=不太快樂,sex=男,men only\n"
    rules = rt.load_rules([write(tmp_path, body, encoding=encoding)])
    assert rules == [rt.Rule(
        "E1", "E", "risk",
        (rt.Condition("marriage_happiness", ("不太快樂",)),),
        (rt.Condition("sex", ("男",)),),
        "men only",
    )]


def test_load_rules_defaults_source_and_normalises_direction(tmp_path):
    path = write(tmp_path, "rule_id,direction,antecedent\nC1,Protective,religion=天主教\n", "C_rules.csv")
    rule = rt.load_rules([path])[0]
    assert (rule.source, rule.direction, rule.population) == ("C_rules", "protective", ())


@pytest.mark.parametrize("body, fragment", [
    ("rule_id,antecedent\nX,sex=男\n", "missing column"),
    ("rule_id,direction,antecedent\nX,up,sex=男\n", "direction must be"),
    ("rule_id,direction,antecedent\nX,risk,\n", "antecedent is empty"),
    ("rule_id,direction,antecedent\n,risk,sex=男\n", "rule_id is empty"),
    ("rule_id,direction,antecedent\nX,risk,sex\n", "line 2"),
    ("rule_id,direction,antecedent\nX,risk,sex=男\nX,risk,sex=女\n", "Duplicate rule_id"),
])
def test_load_rules_rejects_bad_files(tmp_path, body, fragment):
    with pytest.raises(ValueError, match=fragment):
        rt.load_rules([write(tmp_path, body)])


def test_vocabulary_check_lists_valid_labels(data):
    rules = [
        rt.Rule("X", "t", "risk", rt.parse_conditions("marriage_happiness=不快樂")),
        rt.Rule("Y", "t", "risk", rt.parse_conditions("age=30")),
    ]
    with pytest.raises(ValueError) as error:
        rt.check_vocabulary(rules, data)
    assert "X: marriage_happiness has no label(s) ['不快樂']" in str(error.value)
    assert "不太快樂 | 很快樂 | 還算快樂 | (missing)" in str(error.value)
    assert "Y: 'age' is not a usable column" in str(error.value)


def test_committed_rule_files_are_valid(data):
    rules = rt.load_rules(sorted((ROOT / "rules").glob("*.csv")))
    rt.check_vocabulary(rules, data)
    assert rules


# ---------------------------------------------------------- masks, rates

def test_condition_mask_matches_missing_token():
    frame = pd.DataFrame({"a": ["x", None, "y"], "b": ["u", "u", None]})
    assert rt.condition_mask(frame, rt.parse_conditions("a=x|(missing)")).tolist() == [True, True, False]
    assert rt.condition_mask(frame, rt.parse_conditions("b=(missing)")).tolist() == [False, False, True]
    assert rt.condition_mask(frame, ()).all()


def test_wilson_interval_known_value():
    assert rt.wilson_interval(0.5, 100) == pytest.approx((0.4038, 0.5962), abs=1e-4)
    assert all(math.isnan(value) for value in rt.wilson_interval(0.5, 0))


def test_weighted_rate_uses_weights_and_kish_size():
    frame = pd.DataFrame({rt.TARGET: [1, 0, 0, 0], rt.WEIGHT: [3.0, 1.0, 1.0, 1.0]})
    weighted = rt.outcome_rate(frame, weighted=True)
    assert (weighted.rate, weighted.n_eff) == pytest.approx((0.5, 3.0))
    assert rt.outcome_rate(frame).rate == pytest.approx(0.25)
    assert rt.outcome_rate(frame.iloc[:0]).n == 0


# ------------------------------------------------------- checks, verdicts

def rate(n, p, low, high):
    return rt.Rate(n=n, rate=p, low=low, high=high, n_eff=n)


@pytest.mark.parametrize("direction, group, expected", [
    ("risk", rate(100, 0.30, 0.22, 0.39), "pass"),
    ("risk", rate(100, 0.20, 0.13, 0.29), "weak"),
    ("risk", rate(100, 0.10, 0.05, 0.17), "fail"),
    ("risk", rate(10, 0.90, 0.60, 0.98), "few"),
    ("protective", rate(100, 0.08, 0.04, 0.15), "pass"),
    ("protective", rate(100, 0.15, 0.09, 0.23), "weak"),
    ("protective", rate(100, 0.25, 0.17, 0.34), "fail"),
])
def test_direction_status(direction, group, expected):
    assert vr.direction_status(direction, group, base=0.175) == expected


@pytest.mark.parametrize("statuses, expected", [
    (("pass", "pass", "pass", "pass"), "robust"),
    (("pass", "pass", "not applicable", "pass"), "robust"),
    (("pass", "weak", "pass", "pass"), "supported"),
    (("weak", "pass", "few", "weak"), "supported"),
    (("pass", "pass", "fail", "pass"), "mixed"),
    (("fail", "pass", "pass", "pass"), "not replicated"),
    (("few", "pass", "pass", "pass"), "insufficient"),
])
def test_verdict(statuses, expected):
    assert vr.verdict(dict(zip(vr.CHECKS, statuses)))[0] == expected


def test_evaluate_rule_on_synthetic_data():
    frame = synthetic()
    row = vr.evaluate_rule(rt.Rule("S", "t", "risk", rt.parse_conditions("x=a")), frame, {"x"})
    assert row["verdict"] == "robust"
    assert row["holdout_n"] == ((frame["x"] == "a") & (frame["split"] == "holdout")).sum()
    assert (row["eras_consistent"], row["tree_columns_used"]) == ("3/3", "1/1")

    divorced = rt.Rule("D", "t", "risk", rt.parse_conditions("ever_divorced=是 & x=a"))
    assert vr.evaluate_rule(divorced, frame, set())["never_divorced_status"] == "not applicable"

    wrong_way = rt.Rule("W", "t", "protective", rt.parse_conditions("x=a"))
    assert vr.evaluate_rule(wrong_way, frame, set())["verdict"] == "not replicated"


def test_population_sets_the_base_rate():
    frame = synthetic()
    frame.loc[frame["sex"] == "男", rt.TARGET] = 1
    rule = rt.Rule("M", "t", "risk", rt.parse_conditions("x=a"), rt.parse_conditions("sex=男"))
    row = vr.evaluate_rule(rule, frame, set())
    assert (row["all_base_rate"], row["all_lift"]) == pytest.approx((1.0, 1.0))
    assert row["verdict"] == "not replicated"


def test_display_conditions_prefers_the_short_form():
    labels = {"attitude": ["完全沒錯", "幾乎總是錯", "有時錯", "總是錯", "(missing)"]}
    assert vr.display_conditions("attitude=有時錯", labels) == "attitude=有時錯"
    assert vr.display_conditions("attitude=完全沒錯|幾乎總是錯|有時錯|(missing)", labels) == "attitude≠總是錯"
    assert vr.display_conditions("attitude=完全沒錯|幾乎總是錯|有時錯", labels) == "attitude∉{總是錯, (missing)}"
    assert vr.display_conditions("attitude=完全沒錯|有時錯", labels) == "attitude=完全沒錯|有時錯"


# ------------------------------------------------------------------- tree

def test_choose_depth_uses_one_standard_error_rule_and_cap():
    table = pd.DataFrame({
        "max_depth": [1, 2, 3, 4, 5, 6],
        "cv_auc_mean": [0.60, 0.68, 0.70, 0.705, 0.71, 0.712],
        "cv_auc_se": [0.01] * 6,
    })
    assert dt.choose_depth(table, cap=6) == (4, 4)
    assert dt.choose_depth(table, cap=3) == (4, 3)


def test_leaf_conditions_reproduce_the_tree():
    rng = np.random.default_rng(1)
    frame = pd.DataFrame({
        "a": rng.choice(np.array(["x", "y", "z", None], dtype=object), 3000),
        "b": rng.choice(["u", "v", "w"], 3000),
    })
    y = (((frame["a"] == "x") & (frame["b"] != "w")) | (rng.random(3000) < 0.1)).astype(int)
    X = dt.encode(frame, ["a", "b"])
    model = DecisionTreeClassifier(max_depth=4, min_samples_leaf=20, random_state=0).fit(X, y)
    labels = {column: rt.observed_labels(frame[column]) for column in ["a", "b"]}
    leaf_of_row = model.apply(X)
    paths = dt.leaf_conditions(model, list(X.columns), labels)
    assert set(paths) == set(np.unique(leaf_of_row))
    for leaf, conditions in paths.items():
        assert np.array_equal(rt.condition_mask(frame, conditions).to_numpy(), leaf_of_row == leaf)


# ------------------------------------------------------------ end to end

def test_tree_on_real_data(data, fresh_run):
    tree = fresh_run["tree"]
    assert tree.depth <= dt.MAX_READABLE_DEPTH
    assert tree.holdout_auc > 0.65
    leaves = np.column_stack([rt.condition_mask(data, r.antecedent) for r in tree.leaf_rules])
    assert (leaves.sum(axis=1) == 1).all()


@pytest.mark.parametrize("name", ["rule_checks.csv", "tree_leaf_checks.csv", "tree.txt", "report.md"])
def test_committed_results_are_up_to_date(fresh_run, name):
    """Rerun `python scripts/validate_rules.py` after changing rules or code."""
    fresh = (fresh_run["out"] / name).read_text(encoding="utf-8")
    assert fresh == (RESULTS / name).read_text(encoding="utf-8")


def test_figures_are_written(fresh_run):
    lift_figures = [vr.lift_figure_name(s) for s in fresh_run["rules"]["source"].unique()]
    assert "rule_lifts_proposal.png" in lift_figures
    for name in ["decision_tree.png"] + lift_figures:
        assert (fresh_run["out"] / name).stat().st_size > 10_000
    assert vr.lift_figure_name("C overall/2") == "rule_lifts_C_overall_2.png"


def test_lift_ticks_stay_apart_on_wide_axes():
    import validation_figures as vf

    assert vf.lift_ticks(0.45, 3.3) == [0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 3]
    wide = vf.lift_ticks(0.018, 3.9)
    assert wide == [0.02, 0.05, 0.1, 0.25, 0.5, 1, 2]
    assert min(b / a for a, b in zip(wide, wide[1:])) >= 2


def test_cli_reports_rule_errors(tmp_path, capsys):
    bad = write(tmp_path, HEADER + "X,C,risk,marriage_happiness=不快樂,,\n")
    assert vr.main(["--rules", str(bad), "--out", str(tmp_path / "out"), "--no-figures"]) == 1
    assert "valid labels" in capsys.readouterr().err


def test_bh_qvalues_match_a_hand_computed_example():
    q = vr.bh_qvalues(pd.Series([0.01, 0.04, np.nan, 0.03, 0.20], index=list("abcde")))
    # Four valid p-values: 0.01x4/1, 0.03x4/2, 0.04x4/3, 0.20x4/4, then the running minimum from the top.
    assert q[["a", "d", "b", "e"]].tolist() == pytest.approx([0.04, 0.16 / 3, 0.16 / 3, 0.20])
    assert math.isnan(q["c"])


def test_one_sided_p_follows_the_claimed_direction(fresh_run):
    outcomes = pd.Series([1] * 30 + [0] * 70)
    assert vr.one_sided_p(outcomes, 0.2, "risk") < 0.02
    assert vr.one_sided_p(outcomes, 0.2, "protective") > 0.9
    assert math.isnan(vr.one_sided_p(outcomes.iloc[:0], 0.2, "risk"))
    rules = fresh_run["rules"]
    assert (rules["holdout_q"] >= rules["holdout_p"] - 1e-12).all()


def test_check_only_computes_and_writes_nothing(tmp_path, capsys):
    good = write(tmp_path, HEADER + "X1,C,risk,sex=男,,\nX2,C,protective,religion=天主教,,\n")
    out = tmp_path / "out"
    assert vr.main(["--check-only", "--rules", str(good), "--out", str(out)]) == 0
    assert "2 rules" in capsys.readouterr().out
    assert not out.exists()
    bad = write(tmp_path, HEADER + "X,C,risk,marriage_happiness=不快樂,,\n", name="bad.csv")
    assert vr.main(["--check-only", "--rules", str(bad)]) == 1
    assert "valid labels" in capsys.readouterr().err
