"""Decision tree for task D: an independent, readable view of high- and low-risk groups.

The tree is grown on the discovery split only and scored on the holdout split.
Every leaf is turned back into a rule (``column=value`` conditions) so it can go
through the same checks as the candidate rules from tasks C and E.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier, export_text

import rule_tools as rt

# Personal conditions offered to the tree. ``has_children`` is left out because
# ``children_3`` already contains its "none" level; ``era`` is kept for the
# stability check; raw ``age`` is represented by ``age_group``.
FEATURES = [
    "sex", "age_group", "cohort_group", "race", "education_3", "religion",
    "ever_divorced", "marital_now", "marriage_happiness", "life_happiness",
    "children_3", "religiosity_3", "work_status", "income_3", "prestige_3",
    "attitude", "same_religion", "spouse_edu_gap",
]
# A rule on has_children counts as matched when the tree splits on children_3.
FEATURE_ALIASES = {"has_children": "children_3"}
DEPTHS = range(1, 9)
MAX_READABLE_DEPTH = 4
MIN_SAMPLES_LEAF = 200
CV_FOLDS = 5
SEED = 2026


@dataclass
class TreeResult:
    model: DecisionTreeClassifier
    feature_names: list[str]
    cv_table: pd.DataFrame
    one_se_depth: int
    depth: int
    discovery_auc: float
    holdout_auc: float
    importance: pd.DataFrame
    leaf_rules: list[rt.Rule]
    leaf_ids: dict[int, str]
    node_stats: pd.DataFrame
    text: str


def encode(frame: pd.DataFrame, features=FEATURES) -> pd.DataFrame:
    """One-hot encode the features; blank cells become their own ``(missing)`` level."""
    filled = frame[features].astype(object).where(frame[features].notna(), rt.MISSING)
    return pd.get_dummies(filled, prefix_sep="=", dtype=np.uint8)


def tune_depth(X, y, depths=DEPTHS, min_leaf=MIN_SAMPLES_LEAF, folds=CV_FOLDS, seed=SEED):
    """Cross-validated ROC AUC for each maximum depth (discovery rows only)."""
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    rows = []
    for depth in depths:
        model = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=min_leaf, random_state=seed)
        scores = cross_val_score(model, X, y, cv=splitter, scoring="roc_auc")
        rows.append({
            "max_depth": depth,
            "cv_auc_mean": scores.mean(),
            "cv_auc_se": scores.std(ddof=1) / np.sqrt(folds),
        })
    return pd.DataFrame(rows)


def choose_depth(cv_table: pd.DataFrame, cap: int = MAX_READABLE_DEPTH) -> tuple[int, int]:
    """Return (smallest depth within one standard error of the best, depth used).

    The depth used is capped so the tree still fits on one slide; the report
    shows how much AUC the cap gives up.
    """
    best = cv_table.loc[cv_table["cv_auc_mean"].idxmax()]
    eligible = cv_table[cv_table["cv_auc_mean"] >= best["cv_auc_mean"] - best["cv_auc_se"]]
    one_se = int(eligible["max_depth"].min())
    return one_se, min(one_se, cap)


def leaf_conditions(model, feature_names, categories) -> dict[int, tuple[rt.Condition, ...]]:
    """Map each leaf node id to the conditions on its path.

    Splits are on one-hot columns ``column=label``: the left branch (value 0)
    means "any other label", the right branch (value 1) means "this label".
    Consecutive splits on one column are intersected into a single condition.
    """
    tree = model.tree_
    leaves = {}

    def walk(node, allowed):
        left, right = tree.children_left[node], tree.children_right[node]
        if left == right:
            leaves[node] = tuple(
                rt.Condition(column, tuple(v for v in categories[column] if v in labels))
                for column, labels in allowed.items()
            )
            return
        column, label = feature_names[tree.feature[node]].split("=", 1)
        current = allowed.get(column, set(categories[column]))
        walk(left, {**allowed, column: current - {label}})
        walk(right, {**allowed, column: current & {label}})

    walk(0, {})
    return leaves


def fit_tree(data: pd.DataFrame) -> TreeResult:
    """Tune and grow the tree on discovery rows; score it on holdout rows."""
    X = encode(data)
    y = data[rt.TARGET].to_numpy()
    discovery = (data["split"] == "discovery").to_numpy()
    cv_table = tune_depth(X[discovery], y[discovery])
    one_se_depth, depth = choose_depth(cv_table)
    model = DecisionTreeClassifier(
        max_depth=depth, min_samples_leaf=MIN_SAMPLES_LEAF, random_state=SEED
    ).fit(X[discovery], y[discovery])
    names = list(X.columns)
    probability = model.predict_proba(X)[:, 1]

    importance = (
        pd.Series(model.feature_importances_, index=names)
        .groupby(lambda name: name.split("=", 1)[0])
        .sum()
        .rename("importance")
        .rename_axis("column")
        .reset_index()
        .sort_values(["importance", "column"], ascending=[False, True], ignore_index=True)
    )

    categories = {column: rt.observed_labels(data[column]) for column in FEATURES}
    paths = leaf_conditions(model, names, categories)
    leaf_of_row = model.apply(X)
    base = y[discovery].mean()
    discovery_rate = {leaf: y[discovery & (leaf_of_row == leaf)].mean() for leaf in paths}
    ordered = sorted(paths, key=lambda leaf: (-discovery_rate[leaf], leaf))
    leaf_rules, leaf_ids = [], {}
    for rank, leaf in enumerate(ordered, start=1):
        conditions = paths[leaf]
        # The rule text must select exactly the rows the tree puts in this leaf.
        if not np.array_equal(rt.condition_mask(data, conditions).to_numpy(), leaf_of_row == leaf):
            raise AssertionError(f"Leaf {leaf}: rule text does not reproduce the tree")
        leaf_ids[leaf] = f"T{rank:02d}"
        leaf_rules.append(rt.Rule(
            rule_id=leaf_ids[leaf],
            source="tree",
            direction="risk" if discovery_rate[leaf] > base else "protective",
            antecedent=conditions,
            note=f"tree leaf node {leaf}",
        ))

    # Respondents and affair rate at every node (row = node id), for the figure.
    on_path = model.decision_path(X).toarray().astype(bool)
    positive = (y == 1)[:, None]
    stats = {}
    for name, rows in (("discovery", discovery), ("holdout", ~discovery)):
        count = on_path[rows].sum(axis=0)
        stats[f"{name}_n"] = count
        stats[f"{name}_rate"] = (on_path[rows] & positive[rows]).sum(axis=0) / np.maximum(count, 1)
    node_stats = pd.DataFrame(stats)

    return TreeResult(
        model=model,
        feature_names=names,
        cv_table=cv_table,
        one_se_depth=one_se_depth,
        depth=depth,
        discovery_auc=roc_auc_score(y[discovery], probability[discovery]),
        holdout_auc=roc_auc_score(y[~discovery], probability[~discovery]),
        importance=importance,
        leaf_rules=leaf_rules,
        leaf_ids=leaf_ids,
        node_stats=node_stats,
        text=export_text(model, feature_names=names, show_weights=True, decimals=1),
    )
