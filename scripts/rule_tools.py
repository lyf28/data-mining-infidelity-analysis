"""Shared helpers for task D: validating candidate rules on the GSS project extracts.

A rule claims that respondents who meet some conditions have a higher (``risk``)
or lower (``protective``) affair rate than the population they belong to.
Conditions are written ``column=value`` and joined with `` & ``. One condition
may accept several labels separated by ``|`` (``attitude=有時錯|完全沒錯``), and
the token ``(missing)`` matches blank cells. Labels must match the CSV exactly.
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATASETS = {
    "full": Path("data/raw/gss_clean_full.csv"),
    "balanced": Path("data/processed/gss_clean_balanced.csv"),
}
SPLIT_PATH = Path("data/splits/gss_holdout_split.csv")
KEYS = ["year", "id"]
TARGET = "had_affair"
WEIGHT = "weight"
MISSING = "(missing)"
# Identifiers, the outcome, weights and raw age cannot appear in a rule;
# rules use the grouped ``age_group`` column instead of raw ``age``.
NOT_CONDITIONS = frozenset({"id", "year", "weight", "had_affair", "age"})
DIRECTIONS = ("risk", "protective")
HOLDOUT_FRACTION = 0.3
SPLIT_SALT = "dm-final-holdout-v1"
RULE_FILE_COLUMNS = ("rule_id", "source", "direction", "antecedent", "population", "note")
REQUIRED_RULE_COLUMNS = ("rule_id", "direction", "antecedent")
Z_95 = 1.959963984540054


def load_gss(name: str = "full", root: Path = ROOT) -> pd.DataFrame:
    """Read one GSS extract; category labels stay exactly as stored."""
    if name not in DATASETS:
        raise ValueError(f"Unknown dataset {name!r}; choose from {sorted(DATASETS)}")
    return pd.read_csv(root / DATASETS[name])


def make_split(
    frame: pd.DataFrame, fraction: float = HOLDOUT_FRACTION, salt: str = SPLIT_SALT
) -> pd.DataFrame:
    """Assign every respondent to ``discovery`` or ``holdout``.

    Within each year x sex x outcome stratum, respondents are ordered by the
    SHA-256 hash of ``salt:year:id`` and the first ``round(fraction * n)`` go to
    the holdout. Hashing gives the same split on every machine and library
    version without a random number generator.
    """
    strata = ["year", "sex", TARGET]
    keyed = frame[KEYS + ["sex", TARGET]].copy()
    keyed["_order"] = [
        hashlib.sha256(f"{salt}:{year}:{rid}".encode()).hexdigest()
        for year, rid in zip(keyed["year"], keyed["id"])
    ]
    keyed = keyed.sort_values(strata + ["_order"], kind="mergesort")
    position = keyed.groupby(strata).cumcount()
    size = keyed.groupby(strata)["_order"].transform("size")
    keyed["split"] = np.where(position < np.floor(size * fraction + 0.5), "holdout", "discovery")
    return keyed.sort_values(KEYS, kind="mergesort")[KEYS + ["split"]].reset_index(drop=True)


def load_split(root: Path = ROOT) -> pd.DataFrame:
    return pd.read_csv(root / SPLIT_PATH)


def attach_split(frame: pd.DataFrame, split: pd.DataFrame) -> pd.DataFrame:
    """Add the ``split`` column; every respondent must appear in the split file."""
    merged = frame.merge(split, on=KEYS, how="left", validate="one_to_one")
    unmatched = int(merged["split"].isna().sum())
    if unmatched:
        raise ValueError(
            f"{unmatched} respondents are missing from the split file; "
            "rerun scripts/make_holdout_split.py"
        )
    return merged


@dataclass(frozen=True)
class Condition:
    column: str
    values: tuple[str, ...]

    def text(self) -> str:
        return f"{self.column}={'|'.join(self.values)}"


@dataclass(frozen=True)
class Rule:
    rule_id: str
    source: str
    direction: str
    antecedent: tuple[Condition, ...]
    population: tuple[Condition, ...] = ()
    note: str = ""

    @property
    def columns(self) -> tuple[str, ...]:
        return tuple(condition.column for condition in self.antecedent)

    @property
    def antecedent_text(self) -> str:
        return format_conditions(self.antecedent)

    @property
    def population_text(self) -> str:
        return format_conditions(self.population)


def format_conditions(conditions: tuple[Condition, ...]) -> str:
    return " & ".join(condition.text() for condition in conditions)


def parse_conditions(text: str) -> tuple[Condition, ...]:
    """Parse ``a=x & b=y|z``; an empty (or NaN) cell means "no conditions"."""
    if text is None or (isinstance(text, float) and math.isnan(text)):
        return ()
    conditions = []
    for part in filter(None, (piece.strip() for piece in str(text).split("&"))):
        column, separator, raw = part.partition("=")
        column = column.strip()
        values = tuple(dict.fromkeys(v.strip() for v in raw.split("|") if v.strip()))
        if not separator or not column or not values:
            raise ValueError(f"Condition {part!r} must look like column=value")
        if any(existing.column == column for existing in conditions):
            raise ValueError(
                f"Column {column!r} appears twice in {text!r}; list alternatives with '|'"
            )
        conditions.append(Condition(column, values))
    return tuple(conditions)


def _read_rule_table(path: Path) -> pd.DataFrame:
    # Excel on Traditional Chinese Windows saves plain "CSV" as cp950 (Big5).
    for encoding in ("utf-8-sig", "cp950"):
        try:
            return pd.read_csv(path, dtype=str, keep_default_na=False, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{path}: cannot decode the file; save it as 'CSV UTF-8'")


def load_rules(paths) -> list[Rule]:
    """Read rule files (see rules/README.md for the format)."""
    rules = []
    for path in map(Path, paths):
        table = _read_rule_table(path)
        table.columns = [column.strip() for column in table.columns]
        missing = [column for column in REQUIRED_RULE_COLUMNS if column not in table.columns]
        if missing:
            raise ValueError(
                f"{path}: missing column(s) {missing}; expected {list(RULE_FILE_COLUMNS)}"
            )
        for line, row in enumerate(table.to_dict("records"), start=2):
            where = f"{path.name} line {line}"
            rule_id = row["rule_id"].strip()
            direction = row["direction"].strip().lower()
            if not rule_id:
                raise ValueError(f"{where}: rule_id is empty")
            if direction not in DIRECTIONS:
                raise ValueError(
                    f"{where}: direction must be 'risk' or 'protective', got {row['direction']!r}"
                )
            try:
                antecedent = parse_conditions(row["antecedent"])
                population = parse_conditions(row.get("population", ""))
            except ValueError as error:
                raise ValueError(f"{where}: {error}") from None
            if not antecedent:
                raise ValueError(f"{where}: antecedent is empty")
            rules.append(
                Rule(
                    rule_id=rule_id,
                    source=(row.get("source") or "").strip() or path.stem,
                    direction=direction,
                    antecedent=antecedent,
                    population=population,
                    note=(row.get("note") or "").strip(),
                )
            )
    duplicated = sorted(rid for rid, count in Counter(r.rule_id for r in rules).items() if count > 1)
    if duplicated:
        raise ValueError(f"Duplicate rule_id values: {duplicated}")
    return rules


def observed_labels(series: pd.Series) -> list[str]:
    labels = sorted(series.dropna().astype(str).unique())
    return labels + [MISSING] if series.isna().any() else labels


def check_vocabulary(rules: list[Rule], frame: pd.DataFrame) -> None:
    """Fail early, listing the valid labels, if a rule names an unknown column or label."""
    problems = []
    for rule in rules:
        for condition in rule.population + rule.antecedent:
            if condition.column in NOT_CONDITIONS or condition.column not in frame.columns:
                problems.append(
                    f"{rule.rule_id}: {condition.column!r} is not a usable column "
                    "(use the grouped columns, e.g. age_group instead of age)"
                )
                continue
            labels = observed_labels(frame[condition.column])
            unknown = [value for value in condition.values if value not in labels]
            if unknown:
                problems.append(
                    f"{rule.rule_id}: {condition.column} has no label(s) {unknown}; "
                    f"valid labels: {' | '.join(labels)}"
                )
    if problems:
        raise ValueError("Unknown rule conditions:\n" + "\n".join(problems))


def condition_mask(frame: pd.DataFrame, conditions: tuple[Condition, ...]) -> pd.Series:
    """True for rows that satisfy every condition (no conditions = every row)."""
    mask = pd.Series(True, index=frame.index)
    for condition in conditions:
        column = frame[condition.column]
        hit = column.isin([value for value in condition.values if value != MISSING])
        if MISSING in condition.values:
            hit |= column.isna()
        mask &= hit
    return mask


@dataclass(frozen=True)
class Rate:
    n: int
    rate: float
    low: float
    high: float
    n_eff: float


def wilson_interval(p: float, n: float, z: float = Z_95) -> tuple[float, float]:
    if n <= 0 or math.isnan(p):
        return math.nan, math.nan
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def outcome_rate(frame: pd.DataFrame, weighted: bool = False) -> Rate:
    """Affair rate with a Wilson 95% interval.

    The weighted rate uses the stored ``weight`` column; its interval uses Kish's
    effective sample size, (sum w)^2 / sum w^2.
    """
    n = len(frame)
    if n == 0:
        return Rate(0, math.nan, math.nan, math.nan, 0.0)
    y = frame[TARGET].to_numpy(dtype=float)
    if weighted:
        w = frame[WEIGHT].to_numpy(dtype=float)
        rate = float(np.dot(w, y) / w.sum())
        n_eff = float(w.sum() ** 2 / np.dot(w, w))
    else:
        rate, n_eff = float(y.mean()), float(n)
    low, high = wilson_interval(rate, n_eff)
    return Rate(n, rate, low, high, n_eff)
