"""Tests for the final summary tables and figures (scripts/final_report.py)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import final_figures as ff  # noqa: E402
import final_report as fr  # noqa: E402
import rule_tools as rt  # noqa: E402


@pytest.fixture(scope="module")
def fresh(tmp_path_factory):
    return fr.run(out_dir=tmp_path_factory.mktemp("final"), figures=False)


@pytest.fixture(scope="module")
def gss():
    return rt.attach_split(rt.load_gss("full"), rt.load_split())


@pytest.mark.parametrize("name", ["survey_overview", "factors_by_sex", "verdict_summary",
                                  "c_rules_within_sex", "top_rules"])
def test_committed_tables_are_up_to_date(fresh, name):
    """Rerun `python scripts/final_report.py` after the validation results change."""
    committed = (fr.TABLE_DIR / f"{name}.csv").read_text(encoding="utf-8")
    assert (fresh["out"] / f"{name}.csv").read_text(encoding="utf-8") == committed


def test_factor_rates_match_pandas(fresh, gss):
    table = fresh["tables"]["factors_by_sex"].set_index(["column", "category", "sex"])
    men_unhappy = gss[(gss["sex"] == "男") & (gss["marriage_happiness"] == "不太快樂")]
    row = table.loc[("marriage_happiness", "不太快樂", "男")]
    assert row["n"] == len(men_unhappy)
    assert row["rate"] == pytest.approx(men_unhappy[rt.TARGET].mean())
    assert row["rate_low"] < row["rate"] < row["rate_high"]
    everyone = table.loc[("era", slice(None), "全部"), "n"].sum()
    assert everyone == len(gss)


def test_survey_overview_counts(fresh):
    table = fresh["tables"]["survey_overview"].set_index(["survey", "sex"])
    assert table.loc[("GSS 1991-2022", "全部"), "n"] == 25_225
    assert table.loc[("1969 Psychology Today", "全部"), "affairs"] == 150
    assert table.loc[("1974 Redbook", "女"), "affairs"] == 2_053


def test_verdict_summary_matches_rule_checks(fresh):
    summary = fresh["tables"]["verdict_summary"].set_index("source")
    rules = pd.read_csv(fr.RULE_CHECKS)
    for source in ("proposal", "C", "E"):
        part = rules[rules["source"] == source]
        assert summary.loc[source, "rules"] == len(part)
        assert summary.loc[source, list(fr.VERDICTS)].sum() == len(part)
        assert summary.loc[source, "holdout_q_below_005"] == (part["holdout_q"] < 0.05).sum()
    assert summary.loc["tree", "rules"] == len(pd.read_csv(fr.LEAF_CHECKS))


def test_within_sex_lift_compares_with_the_same_sex_only(fresh, gss):
    table = fresh["tables"]["c_rules_within_sex"].set_index("rule_id")
    row = table.loc["C13"]  # race=黑人 & sex=男, measured against everyone
    men = gss[(gss["split"] == "holdout") & (gss["sex"] == "男")]
    covered = men[men["race"] == "黑人"]
    assert row["same_sex_base_rate"] == pytest.approx(men[rt.TARGET].mean())
    assert row["same_sex_lift"] == pytest.approx(covered[rt.TARGET].mean() / men[rt.TARGET].mean())
    assert row["same_sex_lift"] < row["holdout_lift"]


def test_top_rules_are_replicated_and_distinct(fresh):
    top = fresh["tables"]["top_rules"]
    rules = pd.read_csv(fr.RULE_CHECKS).set_index("rule_id")
    assert set(rules.loc[top["rule_id"], "verdict"]) == {"robust"}
    assert (top["holdout_q"] < 0.05).all()
    for direction, part in top.groupby("direction"):
        assert len(part) <= fr.TOP_RULES
        sets = [fr._condition_set(r) for _, r in part.iterrows()]
        assert len(set(sets)) == len(sets)
        key = part["holdout_lift_low"] if direction == "risk" else -part["holdout_lift_high"]
        assert key.is_monotonic_decreasing


def test_claim_explanations_use_the_committed_checks():
    text = ff.claim_explanations(pd.read_csv(fr.CLAIM_CHECKS), pd.read_csv(fr.ADJUSTED))
    assert set(text) == {"P2", "Y1", "P4", "P5"}
    assert "1.2 倍" in text["P4"]  # children, compared within years-married groups


def test_figures_are_written(tmp_path):
    fr.run(out_dir=tmp_path / "tables", fig_dir=tmp_path / "figures")
    names = sorted(p.name for p in (tmp_path / "figures").glob("*.png"))
    assert names == ["01_survey_overview.png", "02_factors_by_sex.png", "03_four_claims.png",
                     "04_validation_summary.png", "05_top_risk_rules.png", "06_top_protective_rules.png",
                     "07_adjusted_odds_ratios.png", "08_model_comparison.png"]
    assert all((tmp_path / "figures" / n).stat().st_size > 50_000 for n in names)
