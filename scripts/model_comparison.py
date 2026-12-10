"""Multivariable models for currently married GSS respondents (final summary).

The rules and the decision tree look at one condition or one combination at a time. This
script answers two further questions:

1. Adjusted associations. Does a condition still go with affairs once the other conditions
   are held fixed? A logistic regression on all currently married respondents with complete
   answers gives each condition's odds ratio against a reference level, next to its crude
   odds ratio (that condition alone) on the same respondents.
2. Prediction. How well do the conditions tell individual respondents apart? Four
   classifiers are fitted on the discovery split and scored on the holdout split by ROC AUC
   with a bootstrap interval. Each is fitted twice: with background conditions only, and
   with divorce history and the attitude toward affairs added. Those two may follow an
   affair rather than precede it (see docs/rule_validation.md).

Settings are fixed in advance; the holdout split is only used for scoring.

    python scripts/model_comparison.py

Writes results/models/: summary.csv, odds_ratios.csv, model_auc.csv,
permutation_importance.csv and report.md. `python scripts/final_report.py` draws the slide figures from these files.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import rankdata
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))

import decision_tree as dt  # noqa: E402
import final_report as fr  # noqa: E402
import rule_tools as rt  # noqa: E402

OUT_DIR = rt.ROOT / "results" / "models"
SEED = 2026
N_BOOT = 1000  # bootstrap resamples of the holdout for the AUC interval
N_REPEATS = 20  # shuffles per condition for the permutation importance
# Conditions describing the respondent and the marriage. The first label of each is the
# reference level of the regression.
BACKGROUND = [
    "sex", "age_group", "marriage_happiness", "life_happiness", "religiosity_3", "religion",
    "children_3", "education_3", "income_3", "prestige_3", "work_status", "race", "era",
]
LATER = ["ever_divorced", "attitude"]  # may be consequences of an affair
LEVELS = {**fr.FACTORS, "sex": ["女", "男"]}
FEATURE_SETS = {"background": BACKGROUND, "with_divorce_attitude": BACKGROUND + LATER}
# Reference point: marital happiness alone, the strongest single condition.
BASELINE = {"marriage_only": ["marriage_happiness"]}
MODELS = ("logistic", "tree", "forest", "boosting")
IMPORTANCE_MODELS = ("logistic", "boosting")


def levels(column: str) -> list[str]:
    """Labels of a column; attitude also has a level for respondents who were not asked."""
    return LEVELS[column] + ([rt.MISSING] if column == "attitude" else [])


def married_sample(data: pd.DataFrame) -> pd.DataFrame:
    """Currently married respondents who answered every background condition and divorce history."""
    married = data[data["marital_now"] == "已婚"]
    sample = married.dropna(subset=BACKGROUND + ["ever_divorced"]).copy()
    # Attitude was asked of only part of the sample; a blank is its own level.
    sample["attitude"] = sample["attitude"].fillna(rt.MISSING)
    for column in BACKGROUND + LATER:
        unknown = set(sample[column]) - set(levels(column))
        if unknown:
            raise ValueError(f"{column}: unexpected labels {sorted(unknown)}")
    return sample.reset_index(drop=True)


# 1. Adjusted associations --------------------------------------------------------------

def design(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Constant plus one 0/1 column per non-reference level, named `column=level`."""
    parts = []
    for column in columns:
        values = pd.Categorical(frame[column], categories=levels(column))
        parts.append(pd.get_dummies(values, prefix=column, prefix_sep="=", dtype=float).iloc[:, 1:])
    matrix = pd.concat(parts, axis=1)
    matrix.index = frame.index
    return sm.add_constant(matrix)


def fit_logit(outcome: pd.Series, matrix: pd.DataFrame):
    return sm.Logit(outcome, matrix).fit(disp=0, maxiter=200)


def odds_ratios(sample: pd.DataFrame):
    """Crude and adjusted odds ratios (95% Wald intervals) of every non-reference level."""
    outcome = sample[rt.TARGET]
    adjusted = fit_logit(outcome, design(sample, BACKGROUND))
    adjusted_ci = np.exp(adjusted.conf_int())
    rows = []
    for column in BACKGROUND:
        crude = fit_logit(outcome, design(sample, [column]))
        crude_ci = np.exp(crude.conf_int())
        reference = levels(column)[0]
        for level in levels(column)[1:]:
            term = f"{column}={level}"
            in_level = sample[column] == level
            rows.append({
                "column": column, "level": level, "reference": reference,
                "n": int(in_level.sum()), "affairs": int(outcome[in_level].sum()),
                "rate": outcome[in_level].mean(),
                "reference_rate": outcome[sample[column] == reference].mean(),
                "crude_or": np.exp(crude.params[term]),
                "crude_low": crude_ci.loc[term, 0], "crude_high": crude_ci.loc[term, 1],
                "adjusted_or": np.exp(adjusted.params[term]),
                "adjusted_low": adjusted_ci.loc[term, 0], "adjusted_high": adjusted_ci.loc[term, 1],
                "adjusted_p": adjusted.pvalues[term],
            })
    return pd.DataFrame(rows), adjusted


# 2. Prediction --------------------------------------------------------------------------

def make_model(name: str):
    """Classifiers with settings fixed in advance (the tree matches the validation tree)."""
    if name == "logistic":
        return LogisticRegression(max_iter=5000)
    if name == "tree":
        return DecisionTreeClassifier(max_depth=dt.MAX_READABLE_DEPTH,
                                      min_samples_leaf=dt.MIN_SAMPLES_LEAF, random_state=SEED)
    if name == "forest":
        return RandomForestClassifier(n_estimators=300, min_samples_leaf=20, random_state=SEED,
                                      n_jobs=1)
    if name == "boosting":
        return HistGradientBoostingClassifier(early_stopping=False, random_state=SEED)
    raise ValueError(f"Unknown model {name!r}")


def make_pipeline(name: str, columns: list[str]) -> Pipeline:
    encoder = OneHotEncoder(categories=[levels(c) for c in columns], sparse_output=False,
                            dtype=float)
    return Pipeline([("encode", ColumnTransformer([("onehot", encoder, columns)])),
                     ("model", make_model(name))])


def auc(outcome, score) -> float:
    """ROC AUC from ranks (ties count one half), the Mann-Whitney form."""
    positive = np.asarray(outcome, dtype=bool)
    ranks = rankdata(score)
    n1 = int(positive.sum())
    n0 = len(positive) - n1
    return float((ranks[positive].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def predict_holdout(sample: pd.DataFrame, n_boot: int = N_BOOT):
    """Fit on discovery, score the holdout; paired bootstrap intervals for every model."""
    train = sample[sample["split"] == "discovery"]
    test = sample[sample["split"] == "holdout"]
    y_train, y_test = train[rt.TARGET].to_numpy(), test[rt.TARGET].to_numpy()
    rng = np.random.default_rng(SEED)
    resamples = rng.integers(0, len(test), size=(n_boot, len(test)), dtype=np.int32)
    runs = [(set_name, name) for set_name in FEATURE_SETS for name in MODELS]
    runs += [(set_name, "logistic") for set_name in BASELINE]
    rows, fitted = [], {}
    for set_name, name in runs:
        columns = {**FEATURE_SETS, **BASELINE}[set_name]
        model = make_pipeline(name, columns).fit(train[columns], y_train)
        score = model.predict_proba(test[columns])[:, 1]
        boot = np.array([auc(y_test[i], score[i]) for i in resamples])
        low, high = np.percentile(boot, [2.5, 97.5])
        rows.append({"feature_set": set_name, "model": name, "n_train": len(train),
                     "n_test": len(test), "test_rate": y_test.mean(), "auc": auc(y_test, score),
                     "auc_low": low, "auc_high": high})
        fitted[(set_name, name)] = (model, columns)
    importance = []
    for (set_name, name), (model, columns) in fitted.items():
        if set_name not in FEATURE_SETS or name not in IMPORTANCE_MODELS:
            continue
        result = permutation_importance(model, test[columns], y_test, scoring="roc_auc",
                                        n_repeats=N_REPEATS, random_state=SEED)
        for column, mean, std in zip(columns, result.importances_mean, result.importances_std):
            importance.append({"feature_set": set_name, "model": name, "column": column,
                               "auc_drop": mean, "auc_drop_sd": std})
    return pd.DataFrame(rows), pd.DataFrame(importance)


# Report ---------------------------------------------------------------------------------

def _f(value, digits=2) -> str:
    return f"{value:.{digits}f}"


def render_report(sample, ratios, adjusted, aucs, importance) -> str:
    holdout = sample["split"] == "holdout"
    lines = [
        "# Multivariable models (final summary)",
        "",
        "Currently married GSS respondents (`marital_now=已婚`) who answered every background "
        f"condition and divorce history: {len(sample):,} respondents, affair rate "
        f"{sample[rt.TARGET].mean():.1%} ({int((~holdout).sum()):,} discovery, "
        f"{int(holdout.sum()):,} holdout). Unweighted. Method: `scripts/model_comparison.py`.",
        "",
        "## 1. Adjusted odds ratios",
        "",
        "Logistic regression of `had_affair` on all background conditions at once, on every "
        f"respondent above (McFadden pseudo R² {adjusted.prsquared:.3f}). Crude = that condition "
        "alone on the same respondents. Divorce history and attitude are left out because they "
        "may follow an affair. 95% Wald intervals.",
        "",
        "| Condition | Level (reference) | n | Affair rate | Crude OR (95% CI) | Adjusted OR (95% CI) | p |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in ratios.itertuples():
        lines.append(
            f"| `{row.column}` | {row.level} ({row.reference}) | {row.n:,} | {row.rate:.1%} | "
            f"{_f(row.crude_or)} ({_f(row.crude_low)}-{_f(row.crude_high)}) | "
            f"{_f(row.adjusted_or)} ({_f(row.adjusted_low)}-{_f(row.adjusted_high)}) | "
            f"{row.adjusted_p:.2g} |"
        )
    lines += [
        "",
        "## 2. Prediction on the holdout",
        "",
        "Fitted on the discovery split, scored on the holdout split. ROC AUC 0.5 is guessing, "
        f"1 is perfect; intervals are 2.5th-97.5th percentiles of {N_BOOT} paired bootstrap "
        "resamples of the holdout. Settings: logistic regression (L2, C = 1), decision tree "
        f"(depth {dt.MAX_READABLE_DEPTH}, at least {dt.MIN_SAMPLES_LEAF} per leaf, as in the "
        "validation), random forest (300 trees, at least 20 per leaf), histogram gradient boosting "
        "(scikit-learn defaults).",
        "",
        "| Conditions | Model | Holdout AUC (95% CI) |",
        "| --- | --- | --- |",
    ]
    for row in aucs.itertuples():
        lines.append(f"| {row.feature_set} | {row.model} | {_f(row.auc, 3)} "
                     f"({_f(row.auc_low, 3)}-{_f(row.auc_high, 3)}) |")
    lines += [
        "",
        "Permutation importance: drop in holdout AUC when one condition is shuffled "
        f"({N_REPEATS} shuffles), largest first.",
        "",
        "| Conditions | Model | Condition | AUC drop (SD) |",
        "| --- | --- | --- | --- |",
    ]
    ordered = importance.sort_values(["feature_set", "model", "auc_drop"],
                                     ascending=[True, True, False])
    for row in ordered.itertuples():
        lines.append(f"| {row.feature_set} | {row.model} | `{row.column}` | "
                     f"{_f(row.auc_drop, 4)} ({_f(row.auc_drop_sd, 4)}) |")
    lines += [
        "",
        "## Reading the results",
        "",
        "- Odds ratios are not risk ratios: with an affair rate near 13% they overstate the "
        "ratio of rates somewhat.",
        "- `had_affair` is lifetime while the conditions describe the present, so adjusted odds "
        "ratios are still associations, not effects.",
        "- An AUC around 0.7 means the conditions rank a random respondent with an affair above "
        "one without about 70% of the time; they cannot identify individuals.",
    ]
    return "\n".join(lines) + "\n"


def run(out_dir=None, n_boot: int = N_BOOT) -> dict:
    data = rt.attach_split(rt.load_gss("full"), rt.load_split())
    sample = married_sample(data)
    ratios, adjusted = odds_ratios(sample)
    aucs, importance = predict_holdout(sample, n_boot=n_boot)
    out = Path(out_dir) if out_dir else OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    holdout = sample["split"] == "holdout"
    summary = pd.DataFrame([{
        "n": len(sample), "affairs": int(sample[rt.TARGET].sum()), "rate": sample[rt.TARGET].mean(),
        "n_discovery": int((~holdout).sum()), "n_holdout": int(holdout.sum()),
        "holdout_rate": sample.loc[holdout, rt.TARGET].mean(), "pseudo_r2": adjusted.prsquared,
    }])
    tables = {"summary": summary, "odds_ratios": ratios, "model_auc": aucs,
              "permutation_importance": importance}
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False, float_format="%.4f", lineterminator="\n")
    (out / "report.md").write_text(render_report(sample, ratios, adjusted, aucs, importance),
                                   encoding="utf-8")
    return {"sample": sample, "adjusted": adjusted, "out": out, **tables}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Adjusted odds ratios and holdout model comparison.")
    parser.add_argument("--out", help=f"output folder (default: {OUT_DIR.relative_to(rt.ROOT)})")
    args = parser.parse_args(argv)
    result = run(args.out)
    print(result["model_auc"].to_string(index=False))
    print(f"\nWrote {result['out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
