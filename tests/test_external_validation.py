"""Tests for task D's second check: the proposal's claims in the 1969 and 1974 surveys."""

import math
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import external_validation as ev  # noqa: E402
import rule_tools as rt  # noqa: E402

RESULTS = ROOT / "results" / "validation" / "external"


@pytest.fixture(scope="module")
def surveys():
    return ev.load_surveys()


@pytest.fixture(scope="module")
def fresh_run(tmp_path_factory):
    return ev.run(out_dir=tmp_path_factory.mktemp("external"))


def groups_frame(groups):
    """Respondents from (stratum, exposed, affairs, respondents) tuples."""
    rows = []
    for stratum, exposed, affairs, count in groups:
        rows += [{"s": stratum, "x": exposed, rt.TARGET: int(i < affairs)} for i in range(count)]
    frame = pd.DataFrame(rows)
    return frame, frame["x"], ~frame["x"]


# ---------------------------------------------------------------- recoding

def test_recoding_keeps_every_respondent(surveys):
    assert {name: len(frame) for name, frame in surveys.items()} == {"1969": 601, "1974": 6366}
    # Task A's documented outcome counts for affairs > 0.
    assert surveys["1969"][rt.TARGET].sum() == 150
    assert surveys["1974"][rt.TARGET].sum() == 2053
    bands = {label for label, _ in ev.YEARS_BANDS}
    for frame in surveys.values():
        assert not frame.isna().any().any()
        assert set(frame["marriage_happiness"]) == set(ev.HAPPINESS_LEVELS)
        assert set(frame["religiousness_3"]) == {"虔誠", "有一點", "不虔誠"}
        assert set(frame["has_children"]) == {"有", "沒有"}
        assert set(frame["years_married_3"]) == bands
    assert set(surveys["1974"]["sex"]) == {"女"}
    assert surveys["1969"]["sex"].value_counts().to_dict() == {"女": 315, "男": 286}


def test_recoding_follows_the_codebooks(surveys):
    raw = pd.read_csv(ROOT / ev.SURVEY_FILES["1969"])
    frame = surveys["1969"]
    assert (frame.loc[raw["rating"] == 5, "marriage_happiness"] == "很快樂").all()
    assert (frame.loc[raw["rating"] <= 2, "marriage_happiness"] == "不太快樂").all()
    assert (frame.loc[raw["religiousness"] >= 4, "religiousness_3"] == "虔誠").all()
    assert (frame.loc[raw["yearsmarried"] >= 10, "years_married_3"] == "10年以上").all()
    assert (frame.loc[raw["yearsmarried"] < 3, "years_married_3"] == "未滿3年").all()
    raw = pd.read_csv(ROOT / ev.SURVEY_FILES["1974"])
    frame = surveys["1974"]
    assert (frame.loc[raw["religious"] == 1, "religiousness_3"] == "不虔誠").all()
    assert (frame.loc[raw["children"] == 0, "has_children"] == "沒有").all()
    assert (frame["years_married"] == raw["yrs_married"]).all()


def test_unexpected_codes_are_rejected(tmp_path):
    raw = pd.read_csv(ROOT / ev.SURVEY_FILES["1969"])
    raw.loc[0, "rating"] = 6
    target = tmp_path / ev.SURVEY_FILES["1969"]
    target.parent.mkdir(parents=True)
    raw.to_csv(target, index=False)
    with pytest.raises(ValueError, match="unexpected codes"):
        ev.load_survey("1969", root=tmp_path)


# ------------------------------------------------------------ risk ratios

def test_crude_risk_ratio_uses_the_log_scale_interval():
    frame, exposed, reference = groups_frame([(0, True, 30, 100), (0, False, 15, 100)])
    result = ev.risk_ratio(frame, exposed, reference)
    half = rt.Z_95 * math.sqrt(1 / 30 - 1 / 100 + 1 / 15 - 1 / 100)
    assert result["risk_ratio"] == pytest.approx(2.0)
    assert result["low"] == pytest.approx(2.0 * math.exp(-half))
    assert result["high"] == pytest.approx(2.0 * math.exp(half))


def test_mantel_haenszel_removes_a_confounder():
    # Equal rates inside each stratum, but the exposed sit mostly in the high-rate stratum.
    groups = [("a", True, 5, 50), ("a", False, 45, 450), ("b", True, 225, 450), ("b", False, 25, 50)]
    frame, exposed, reference = groups_frame(groups)
    crude = ev.risk_ratio(frame, exposed, reference)
    adjusted = ev.risk_ratio(frame, exposed, reference, "s")
    assert crude["risk_ratio"] > 3
    assert adjusted["risk_ratio"] == pytest.approx(1.0)
    assert adjusted["low"] < 1 < adjusted["high"]
    assert adjusted["strata"] == 2


def test_mantel_haenszel_drops_strata_without_both_groups():
    groups = [("a", True, 20, 100), ("a", False, 10, 100), ("b", True, 50, 100)]
    frame, exposed, reference = groups_frame(groups)
    result = ev.risk_ratio(frame, exposed, reference, "s")
    assert result["risk_ratio"] == pytest.approx(2.0)
    assert (result["exposed_n"], result["reference_n"], result["strata"]) == (100, 100, 1)


def test_overlapping_groups_are_rejected():
    frame, exposed, _ = groups_frame([(0, True, 1, 10)])
    with pytest.raises(ValueError, match="overlap"):
        ev.risk_ratio(frame, exposed, exposed)


# ---------------------------------------------------------------- verdicts

@pytest.mark.parametrize("statuses, expected", [
    ({"1969": "pass", "1974": "pass"}, "robust"),
    ({"1969": "weak", "1974": "not applicable"}, "supported"),
    ({"1969": "pass", "1974": "fail"}, "mixed"),
    ({"1969": "fail", "1974": "fail"}, "not replicated"),
    ({"1969": "few", "1974": "not applicable"}, "insufficient"),
])
def test_survey_verdict(statuses, expected):
    assert ev.survey_verdict(statuses)[0] == expected


def test_claim_directions_match_the_proposal_file():
    proposal = {rule.rule_id: rule.direction for rule in rt.load_rules([ROOT / ev.PROPOSAL_RULES])}
    for claim in ev.CLAIMS:
        assert proposal.get(claim.claim_id, claim.direction) == claim.direction


def test_claims_on_real_data(fresh_run):
    claims = fresh_run["claims"].set_index("claim_id")
    assert list(claims.index) == [claim.claim_id for claim in ev.CLAIMS]
    assert claims.loc["P1", "y1974_status"] == "not applicable"  # a survey of women
    assert claims.loc["Y1", "gss_status"] == "not applicable"  # no marriage length in the GSS
    assert claims.loc["P2", "verdict"] == "robust"
    assert claims.loc["P4", "verdict"] == "not replicated"
    # The GSS side uses the proposal rule on currently married respondents only.
    gss = rt.load_gss("full")
    married = gss[gss["marital_now"] == "已婚"]
    assert claims.loc["P1", "gss_base_rate"] == pytest.approx(married[rt.TARGET].mean())
    assert claims.loc["P1", "gss_n"] == (married["sex"] == "男").sum()


def test_adjusted_rows_cover_every_comparison(fresh_run):
    adjusted = fresh_run["adjusted"]
    expected = sum(1 + len(c.adjust_for) for c in ev.COMPARISONS) * len(ev.SURVEY_FILES)
    assert len(adjusted) == expected
    assert (adjusted["low"] < adjusted["risk_ratio"]).all()
    assert (adjusted["risk_ratio"] < adjusted["high"]).all()


# ------------------------------------------------------------------ output

@pytest.mark.parametrize("name", ["claim_checks.csv", "adjusted_ratios.csv", "group_rates.csv", "report.md"])
def test_committed_results_are_up_to_date(fresh_run, name):
    fresh = (fresh_run["out"] / name).read_text(encoding="utf-8")
    committed = (RESULTS / name).read_text(encoding="utf-8")
    assert fresh == committed, f"Rerun python scripts/external_validation.py and commit {name}"


def test_figures_are_written(fresh_run):
    for name in ("survey_lifts.png", "years_married.png", "years_married_by_happiness.png",
                 "children_by_years.png"):
        assert (fresh_run["out"] / name).stat().st_size > 10_000


def test_cli_writes_results(tmp_path, capsys):
    assert ev.main(["--out", str(tmp_path), "--no-figures"]) == 0
    assert "Wrote" in capsys.readouterr().out
    assert (tmp_path / "report.md").exists()
