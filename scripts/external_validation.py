"""Task D, second check: do the proposal's claims hold in two older, independent surveys?

The project's main data are the GSS extracts. The repository also holds the two
surveys the proposal started from:

- 1969 Psychology Today (R package AER, ``Affairs``): 601 married men and women.
- 1974 Redbook (statsmodels ``fair``): 6,366 married women.

They come from different people, use different questions and were collected
decades earlier, so a GSS finding that also appears here is unlikely to be a
quirk of one sample. Both surveys record years married, which the GSS extract
lacks, so only these surveys can test the proposal's two claims about marriage
length.

Each survey is recoded onto GSS-style labels so a claim reads the same in every
survey, but every comparison stays inside one survey: lift is measured against
that survey's own affair rate. The outcome follows task A's definition,
``affairs > 0``.

Run from the repository root:

    python scripts/external_validation.py

Results are written to results/validation/external/.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402
import validate_rules as vr  # noqa: E402

SURVEY_FILES = {
    "1969": Path("data/raw/affairs_both_1969.csv"),
    "1974": Path("data/raw/affairs_women_1974.csv"),
}
SURVEY_NAMES = {"gss": "GSS 1991-2022", "1969": "1969 Psychology Today", "1974": "1974 Redbook"}
PROPOSAL_RULES = Path("rules/proposal_hypotheses.csv")
# The old surveys only include married people, so the GSS side uses currently married respondents.
GSS_MARRIED = rt.Condition("marital_now", ("已婚",))

# Marriage rating onto the GSS marriage_happiness labels.
# 1969 rating: 1 very unhappy, 2 somewhat unhappy, 3 average, 4 above average, 5 very happy.
# 1974 rate_marriage: 1 very poor, 2 poor, 3 fair, 4 good, 5 very good.
HAPPINESS = {1: "不太快樂", 2: "不太快樂", 3: "還算快樂", 4: "還算快樂", 5: "很快樂"}
HAPPINESS_LEVELS = ("很快樂", "還算快樂", "不太快樂")
# Self-rated religiousness; the GSS extract measures church attendance instead.
RELIGIOUSNESS = {
    "1969": {1: "不虔誠", 2: "不虔誠", 3: "有一點", 4: "虔誠", 5: "虔誠"},  # anti, not, slightly, somewhat, very
    "1974": {1: "不虔誠", 2: "有一點", 3: "虔誠", 4: "虔誠"},  # not, mildly, fairly, strongly
}
# Years married is stored as interval codes (1969: 0.125-15, 1974: 0.5-23), so band edges are approximate.
YEARS_BANDS = (("未滿3年", 3), ("3到10年", 10), ("10年以上", math.inf))
LONG_MARRIAGE = "10年以上"
ALL = "全部"


@dataclass(frozen=True)
class Claim:
    claim_id: str
    direction: str
    label: str  # short Traditional Chinese label for the figure
    conditions: str  # conditions on the recoded old surveys


# IDs match rules/proposal_hypotheses.csv; the GSS side uses that file's rule.
CLAIMS = (
    Claim("P1", "risk", "男性", "sex=男"),
    Claim("P2", "risk", "婚姻不太快樂", "marriage_happiness=不太快樂"),
    Claim("P3", "protective", "婚姻很快樂", "marriage_happiness=很快樂"),
    Claim("P4", "protective", "有小孩", "has_children=有"),
    Claim("P5", "protective", "有信仰", "religiousness_3=虔誠"),
    Claim("P6", "risk", "沒有信仰", "religiousness_3=不虔誠"),
    Claim("P7", "risk", "婚姻不太快樂＋沒有信仰", "marriage_happiness=不太快樂 & religiousness_3=不虔誠"),
    Claim("Y1", "risk", "結婚10年以上", f"years_married_3={LONG_MARRIAGE}"),
)


@dataclass(frozen=True)
class Comparison:
    key: str
    exposed: str
    reference: str
    adjust_for: tuple[str, ...]


# Each comparison is reported crude and then within strata of each adjust_for column.
COMPARISONS = (
    # Proposal: "having children" may only reflect how long people have been married.
    Comparison("children", "has_children=有", "has_children=沒有", ("years_married", "age")),
    # Proposal: whether longer marriages have more affairs may depend on marital satisfaction.
    Comparison("married_10_years", f"years_married_3={LONG_MARRIAGE}", "years_married_3=未滿3年|3到10年",
               ("marriage_rating", "age")),
    # Is the satisfaction gap just marriage length?
    Comparison("unhappy", "marriage_happiness=不太快樂", "marriage_happiness=還算快樂|很快樂",
               ("years_married",)),
)
ADJUSTMENTS = {None: "none", "years_married": "years married", "age": "age",
               "marriage_rating": "marriage rating"}


def years_band(years: pd.Series) -> pd.Series:
    edges = [-math.inf] + [upper for _, upper in YEARS_BANDS]
    labels = [label for label, _ in YEARS_BANDS]
    return pd.cut(years, edges, right=False, labels=labels).astype(object)


def load_survey(survey: str, root: Path = rt.ROOT) -> pd.DataFrame:
    """Read one old survey and recode it onto GSS-style labels; raw codes are kept for strata."""
    if survey not in SURVEY_FILES:
        raise ValueError(f"Unknown survey {survey!r}; choose from {sorted(SURVEY_FILES)}")
    raw = pd.read_csv(root / SURVEY_FILES[survey])
    if survey == "1969":
        rating, religious, years = raw["rating"], raw["religiousness"], raw["yearsmarried"]
        sex = raw["gender"].map({"male": "男", "female": "女"})
        children = raw["children"].map({"yes": "有", "no": "沒有"})
    else:
        rating, religious, years = raw["rate_marriage"], raw["religious"], raw["yrs_married"]
        sex = pd.Series("女", index=raw.index)  # a survey of women; no sex column is stored
        children = raw["children"].gt(0).map({True: "有", False: "沒有"})
    frame = pd.DataFrame({
        rt.TARGET: raw["affairs"].gt(0).astype(int),
        "sex": sex,
        "marriage_happiness": rating.map(HAPPINESS),
        "has_children": children,
        "religiousness_3": religious.map(RELIGIOUSNESS[survey]),
        "years_married_3": years_band(years),
        "marriage_rating": rating,
        "years_married": years,
        "age": raw["age"],
    })
    unmapped = frame.columns[frame.isna().any()].tolist()
    if unmapped:
        raise ValueError(f"{survey}: unexpected codes in {unmapped}")
    return frame


def load_surveys(root: Path = rt.ROOT) -> dict[str, pd.DataFrame]:
    return {survey: load_survey(survey, root) for survey in SURVEY_FILES}


def survey_verdict(statuses: dict[str, str]) -> tuple[str, str]:
    """Combine the old surveys' statuses into one verdict plus a short reason."""
    usable = {survey: s for survey, s in statuses.items() if s not in (vr.NOT_APPLICABLE, "few")}
    if not usable:
        return "insufficient", f"no survey has {vr.MIN_N} or more covered respondents"
    failed = [survey for survey, s in usable.items() if s == "fail"]
    weak = [survey for survey, s in usable.items() if s == "weak"]
    if len(failed) == len(usable):
        return "not replicated", "wrong direction in " + ", ".join(failed)
    if failed:
        return "mixed", "wrong direction in " + ", ".join(failed)
    if weak:
        return "supported", "right direction but not significant in " + ", ".join(weak)
    return "robust", "significant in every survey that measures it"


def claim_table(surveys: dict[str, pd.DataFrame], gss: pd.DataFrame) -> pd.DataFrame:
    """Each claim's lift in the GSS (currently married) and in both old surveys."""
    proposal = {rule.rule_id: rule for rule in rt.load_rules([rt.ROOT / PROPOSAL_RULES])}
    old_rules = [rt.Rule(c.claim_id, "external", c.direction, rt.parse_conditions(c.conditions))
                 for c in CLAIMS]
    rt.check_vocabulary(old_rules, pd.concat(surveys.values(), ignore_index=True))
    married = gss[rt.condition_mask(gss, (GSS_MARRIED,))]
    rows = []
    for claim, old_rule in zip(CLAIMS, old_rules):
        gss_rule = proposal.get(claim.claim_id)
        if gss_rule is not None and gss_rule.direction != claim.direction:
            raise ValueError(f"{claim.claim_id}: direction differs from {PROPOSAL_RULES.as_posix()}")
        row = {
            "claim_id": claim.claim_id,
            "direction": claim.direction,
            "label": claim.label,
            "old_conditions": claim.conditions,
            "gss_conditions": gss_rule.antecedent_text if gss_rule else "",
        }
        if gss_rule:
            covered = rt.condition_mask(married, gss_rule.antecedent)
        else:
            covered = pd.Series(False, index=married.index)
        row.update(vr.compare("gss", married, covered, claim.direction))
        if gss_rule is None:
            row["gss_status"] = vr.NOT_APPLICABLE
        for survey, frame in surveys.items():
            prefix = f"y{survey}"
            row.update(vr.compare(prefix, frame, rt.condition_mask(frame, old_rule.antecedent),
                                  claim.direction))
            if vr.impossible_in(old_rule, frame):
                row[f"{prefix}_status"] = vr.NOT_APPLICABLE
        row["verdict"], row["reason"] = survey_verdict(
            {survey: row[f"y{survey}_status"] for survey in surveys})
        rows.append(row)
    return pd.DataFrame(rows)


def risk_ratio(frame: pd.DataFrame, exposed: pd.Series, reference: pd.Series, stratum=None) -> dict:
    """Affair rate of ``exposed`` / affair rate of ``reference``, with a 95% interval.

    With ``stratum`` this is the Mantel-Haenszel ratio: respondents are only
    compared with others in the same stratum (e.g. the same years-married code),
    and the interval uses the Greenland-Robins variance. Strata without both
    groups carry no information and are dropped. Without ``stratum`` it is the
    crude ratio with the usual log-scale interval.
    """
    if (exposed & reference).any():
        raise ValueError("The exposed and reference groups overlap")
    keep = (exposed | reference).to_numpy()
    table = pd.DataFrame({
        "x": exposed.to_numpy(dtype=bool)[keep],
        "y": frame[rt.TARGET].to_numpy(dtype=float)[keep],
        "s": frame[stratum].to_numpy()[keep] if stratum else 0,
    })
    numerator = denominator = variance = 0.0
    exposed_n = reference_n = strata = 0
    for _, group in table.groupby("s"):
        n1, n0, total = int(group["x"].sum()), int((~group["x"]).sum()), len(group)
        if n1 == 0 or n0 == 0:
            continue
        a, c = group.loc[group["x"], "y"].sum(), group.loc[~group["x"], "y"].sum()
        numerator += a * n0 / total
        denominator += c * n1 / total
        variance += ((a + c) * n1 * n0 - a * c * total) / total**2
        exposed_n, reference_n, strata = exposed_n + n1, reference_n + n0, strata + 1
    ratio = numerator / denominator if denominator > 0 else math.nan
    low = high = math.nan
    if numerator > 0 and denominator > 0:
        half = rt.Z_95 * math.sqrt(variance / (numerator * denominator))
        low, high = ratio * math.exp(-half), ratio * math.exp(half)
    return {"risk_ratio": ratio, "low": low, "high": high,
            "exposed_n": exposed_n, "reference_n": reference_n, "strata": strata}


def adjusted_table(surveys: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for survey, frame in surveys.items():
        for comparison in COMPARISONS:
            exposed = rt.condition_mask(frame, rt.parse_conditions(comparison.exposed))
            reference = rt.condition_mask(frame, rt.parse_conditions(comparison.reference))
            for stratum in (None,) + comparison.adjust_for:
                rows.append({
                    "survey": survey,
                    "comparison": comparison.key,
                    "exposed": comparison.exposed,
                    "reference": comparison.reference,
                    "adjusted_for": ADJUSTMENTS[stratum],
                    **risk_ratio(frame, exposed, reference, stratum),
                })
    return pd.DataFrame(rows)


def group_rates(surveys: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Affair rates (Wilson 95% intervals) behind the years-married figures."""
    rows = []

    def add(table, survey, frame, row, group):
        rate = rt.outcome_rate(frame)
        rows.append({"table": table, "survey": survey, "row": row, "group": group, "n": rate.n,
                     "affair_rate": rate.rate, "low": rate.low, "high": rate.high})

    for survey, frame in surveys.items():
        for years, part in frame.groupby("years_married"):
            add("years_married", survey, part, f"{years:g}", ALL)
        everyone = pd.Series(True, index=frame.index)
        long = frame["years_married_3"] == LONG_MARRIAGE
        for level in (ALL,) + HAPPINESS_LEVELS:
            in_level = everyone if level == ALL else frame["marriage_happiness"] == level
            for group, in_group in (("未滿10年", ~long), (LONG_MARRIAGE, long)):
                add("happiness_by_years", survey, frame[in_level & in_group], level, group)
        for band in (ALL,) + tuple(label for label, _ in YEARS_BANDS):
            in_band = everyone if band == ALL else frame["years_married_3"] == band
            for group in ("沒有", "有"):
                add("children_by_years", survey, frame[in_band & (frame["has_children"] == group)],
                    band, group)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- report

def lift_cell(row, prefix: str) -> str:
    if row[f"{prefix}_status"] == vr.NOT_APPLICABLE:
        return vr.NOT_APPLICABLE
    return (f"{vr.num(row[f'{prefix}_lift'])} ({vr.num(row[f'{prefix}_lift_low'])}-"
            f"{vr.num(row[f'{prefix}_lift_high'])}) {row[f'{prefix}_status']}")


def ratio_cell(row) -> str:
    return f"{vr.num(row['risk_ratio'])} ({vr.num(row['low'])}-{vr.num(row['high'])})"


def rate_cell(rates: pd.DataFrame, table: str, survey: str, row: str, group: str) -> str:
    match = rates[(rates["table"] == table) & (rates["survey"] == survey) & (rates["row"] == row)
                  & (rates["group"] == group)].iloc[0]
    return f"{vr.pct(match['affair_rate'])} (n {int(match['n']):,})"


def render_report(surveys, gss, claims, adjusted, rates) -> str:
    married = gss[rt.condition_mask(gss, (GSS_MARRIED,))]
    lines = [
        "# External validation on the 1969 and 1974 surveys (task D)",
        "",
        "Generated by `python scripts/external_validation.py`; do not edit by hand. Method, "
        "recoding and caveats: [docs/external_validation.md](../../../docs/external_validation.md).",
        "",
        "## Surveys",
        "",
    ]
    survey_rows = [
        [SURVEY_NAMES["1969"], f"{len(surveys['1969']):,}", "married men and women",
         vr.pct(surveys["1969"][rt.TARGET].mean()), "any extramarital sex in the past year (`affairs > 0`)"],
        [SURVEY_NAMES["1974"], f"{len(surveys['1974']):,}", "married women",
         vr.pct(surveys["1974"][rt.TARGET].mean()), "any time spent in affairs (`affairs > 0`)"],
        [SURVEY_NAMES["gss"], f"{len(married):,}", "currently married (`marital_now=已婚`)",
         vr.pct(married[rt.TARGET].mean()), "`had_affair = 1`"],
    ]
    lines += vr.markdown_table(["Survey", "Respondents", "Who", "Affair rate", "Outcome"], survey_rows)
    lines += [
        "",
        "The surveys ask different questions about different periods, so compare directions and "
        "lifts across surveys, not affair rates.",
        "",
        "## Proposal claims",
        "",
        "Lift = affair rate of the respondents a claim covers / affair rate of everyone in the same "
        "survey (GSS: every currently married respondent). Each cell shows the lift, its 95% interval "
        "and the status used in the main report (pass, weak, fail, few, not applicable). The verdict "
        "uses the two old surveys only; the GSS column repeats the original finding for currently "
        "married respondents.",
        "",
    ]
    claim_rows = [
        [r["claim_id"], r["direction"], f"`{r['old_conditions']}`",
         f"`{r['gss_conditions']}`" if r["gss_conditions"] else "not measured",
         lift_cell(r, "gss"), lift_cell(r, "y1969"), lift_cell(r, "y1974"), f"**{r['verdict']}**"]
        for _, r in claims.iterrows()
    ]
    lines += vr.markdown_table(
        ["ID", "Direction", "Old-survey conditions", "GSS conditions", "GSS lift", "1969 lift",
         "1974 lift", "Verdict"], claim_rows)
    notes = [f"- **{r['claim_id']}** ({r['verdict']}): {r['reason']}." for _, r in claims.iterrows()
             if r["verdict"] != "robust"]
    if notes:
        lines += ["", "Why a claim is not robust:", ""] + notes
    lines += ["", "![Claims in three surveys](survey_lifts.png)", "", "## Years married", ""]

    gradient = rates[rates["table"] == "years_married"]
    gradient_rows = [[SURVEY_NAMES[r.survey], r.row, f"{int(r.n):,}", vr.pct(r.affair_rate),
                      f"{vr.pct(r.low)}-{vr.pct(r.high)}"] for r in gradient.itertuples()]
    lines += vr.markdown_table(["Survey", "Years married (code)", "Respondents", "Affair rate",
                                "95% interval"], gradient_rows)
    lines += [
        "",
        "![Affair rate by years married](years_married.png)",
        "",
        "## Adjusted comparisons",
        "",
        "Risk ratio = affair rate of the first group / affair rate of the second group. Adjusted rows "
        "are Mantel-Haenszel ratios: respondents are only compared with others who share the same "
        "years-married code, age code or original marriage rating. Strata without both groups are "
        "dropped, so the respondent counts can be smaller than in the crude row.",
        "",
    ]
    adjusted_rows = [[SURVEY_NAMES[r["survey"]], f"`{r['exposed']}` vs `{r['reference']}`",
                      r["adjusted_for"], ratio_cell(r), f"{int(r['exposed_n']):,} / {int(r['reference_n']):,}",
                      str(int(r["strata"]))] for _, r in adjusted.iterrows()]
    lines += vr.markdown_table(["Survey", "Comparison", "Adjusted for", "Risk ratio (95% CI)",
                                "Respondents", "Strata"], adjusted_rows)
    lines += ["", "## Rates within groups", "",
              "Marital happiness and marriage length (10 years or more by the stored codes):", ""]
    happiness_rows = [
        [SURVEY_NAMES[survey], level, rate_cell(rates, "happiness_by_years", survey, level, "未滿10年"),
         rate_cell(rates, "happiness_by_years", survey, level, LONG_MARRIAGE)]
        for survey in surveys for level in (ALL,) + HAPPINESS_LEVELS
    ]
    lines += vr.markdown_table(["Survey", "Marriage happiness", "Under 10 years", "10 years or more"],
                               happiness_rows)
    lines += ["", "![Years married within each happiness level](years_married_by_happiness.png)", "",
              "Children and marriage length:", ""]
    children_rows = [
        [SURVEY_NAMES[survey], band, rate_cell(rates, "children_by_years", survey, band, "沒有"),
         rate_cell(rates, "children_by_years", survey, band, "有")]
        for survey in surveys for band in (ALL,) + tuple(label for label, _ in YEARS_BANDS)
    ]
    lines += vr.markdown_table(["Survey", "Years married", "No children", "Children"], children_rows)
    lines += ["", "![Children within each marriage-length band](children_by_years.png)"]
    return "\n".join(lines) + "\n"


# -------------------------------------------------------------------- run

def run(out_dir=None, figures: bool = True) -> dict:
    surveys = load_surveys()
    gss = rt.load_gss("full")
    claims = claim_table(surveys, gss)
    adjusted = adjusted_table(surveys)
    rates = group_rates(surveys)

    out = Path(out_dir) if out_dir else rt.ROOT / "results" / "validation" / "external"
    out.mkdir(parents=True, exist_ok=True)
    csv_options = {"index": False, "float_format": "%.4f", "lineterminator": "\n"}
    claims.to_csv(out / "claim_checks.csv", **csv_options)
    adjusted.to_csv(out / "adjusted_ratios.csv", **csv_options)
    rates.to_csv(out / "group_rates.csv", **csv_options)
    (out / "report.md").write_text(render_report(surveys, gss, claims, adjusted, rates), encoding="utf-8")
    if figures:
        import external_figures as ef

        ef.plot_survey_lifts(claims, out / "survey_lifts.png")
        ef.plot_years_married(rates, out / "years_married.png")
        ef.plot_happiness_by_years(rates, out / "years_married_by_happiness.png")
        ef.plot_children_by_years(rates, out / "children_by_years.png")
    return {"claims": claims, "adjusted": adjusted, "rates": rates, "out": out}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check the proposal's claims in the 1969 and 1974 surveys.")
    parser.add_argument("--out", help="output folder (default: results/validation/external)")
    parser.add_argument("--no-figures", action="store_true", help="skip the PNG figures")
    args = parser.parse_args(argv)
    try:
        result = run(args.out, figures=not args.no_figures)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    columns = ["claim_id", "direction", "gss_lift", "y1969_lift", "y1974_lift", "verdict"]
    print(result["claims"][columns].round(2).to_string(index=False))
    print(f"\nWrote {vr.shown(result['out'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
