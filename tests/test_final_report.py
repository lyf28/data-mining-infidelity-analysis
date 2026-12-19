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


@pytest.mark.parametrize("name", ["survey_overview", "factors_by_sex", "rule_metrics", "check_summary",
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


def test_rule_metrics_match_the_handover_notes_and_the_checks(fresh, gss):
    metrics = fresh["tables"]["rule_metrics"].set_index("rule_id")
    checks = pd.read_csv(fr.RULE_CHECKS).set_index("rule_id")
    assert list(metrics.index) == list(checks.index)
    # Discovery numbers are the ones task C recorded at hand-over (C01: n=129, lift=3.3787).
    c01 = metrics.loc["C01"]
    assert c01["discovery_n"] == 129
    assert c01["discovery_lift"] == pytest.approx(3.3787, abs=5e-5)
    married = gss[(gss["split"] == "discovery") & (gss["marital_now"] == "已婚")]
    assert c01["discovery_population_n"] == len(married)
    assert c01["discovery_support"] == pytest.approx(c01["discovery_affairs"] / len(married))
    assert c01["discovery_confidence"] == pytest.approx(c01["discovery_lift"] * c01["discovery_base_rate"])
    # Holdout numbers are the validation's.
    assert (metrics["holdout_n"] == checks["holdout_n"]).all()
    assert metrics["holdout_lift"].to_numpy() == pytest.approx(checks["holdout_lift"].to_numpy(), abs=1e-4)
    mined = metrics[metrics["source"].isin(fr.MINED)]
    assert metrics.loc[~metrics["source"].isin(fr.MINED), "retained"].isna().all()
    flipped = mined[mined["retained"] < 0].index
    assert set(flipped) == {"C24", "E-FS02", "E-FX02"}


def test_check_summary_counts_the_checks(fresh):
    summary = fresh["tables"]["check_summary"].set_index("source")
    rules = pd.read_csv(fr.RULE_CHECKS)
    for source in ("proposal", "C", "E"):
        part = rules[rules["source"] == source]
        assert summary.loc[source, "rules"] == len(part)
        assert summary.loc[source, "holdout_ci_claimed_side"] == (part["holdout_status"] == "pass").sum()
        assert summary.loc[source, "holdout_q_below_005"] == (part["holdout_q"] < 0.05).sum()
        assert summary.loc[source, "holdout_ci_claimed_side"] <= summary.loc[source, "holdout_claimed_side"]
    assert summary.loc["tree", "rules"] == len(pd.read_csv(fr.LEAF_CHECKS))
    assert summary.loc[["C", "E"], "closer_to_1"].sum() == 46
    assert summary.loc["proposal", "holdout_claimed_side"] == 6  # P4 (children) is on the wrong side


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
                     "04_discovery_vs_holdout_lift.png", "05_top_risk_rules.png", "06_top_protective_rules.png",
                     "07_adjusted_odds_ratios.png", "08_model_comparison.png"]
    assert all((tmp_path / "figures" / n).stat().st_size > 50_000 for n in names)
