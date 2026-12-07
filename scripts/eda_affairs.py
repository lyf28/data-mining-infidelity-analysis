"""Describe the committed Fair/AER preprocessing outputs without pooling surveys."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

if __package__:
    from . import preprocess_affairs as prep
else:
    import preprocess_affairs as prep

ROOT = Path(__file__).resolve().parents[1]
MIN_GROUP_N = 30
SURVEYS = {
    "fair_1974": ("Fair 1974 | Redbook women", "#2563A6"),
    "aer_1969": ("AER 1969 | Psychology Today men and women", "#B85B22"),
}
FIGURES = {
    "marriage_satisfaction": ("Marriage satisfaction", "marriage_quality", "marriage_happiness"),
    "marriage_duration": ("Marriage duration categories", "years_married_group", "years_married_group"),
    "children": ("Children", "children_count_group", "has_children"),
    "religiousness": ("Self-rated religiousness", "religiousness", "religiousness"),
    "education": ("Education", "education_level", "education_level"),
}


def category_orders(dataset: str, features: list[str]) -> dict[str, list[str]]:
    """Reuse preprocessing's codebook order, including documented unused levels."""
    orders = {label: [mapping[code] for code in sorted(mapping)]
              for label, mapping in prep.CODEBOOKS[dataset].values()}
    orders.update({"gender": ["female", "male"], "has_children": ["no", "yes"]})
    return {feature: orders[feature] for feature in features}


def load_inputs(root: Path = ROOT) -> tuple[dict, dict]:
    """Read and align validated feature/outcome files; fail on lost or invalid rows."""
    processed = root / "data/processed"
    schema = json.loads((processed / "affairs_feature_schema.json").read_text(encoding="utf-8"))
    frames = {}
    for dataset in SURVEYS:
        fields = schema[dataset]
        key, columns = fields["key_column"], fields["categorical_features"]
        features = prep.load_csv(processed / fields["features_file"])
        outcomes = prep.load_csv(processed / fields["outcomes_file"])
        if fields["numeric_features"] or list(features) != [key] + columns:
            raise ValueError(f"{dataset}: expected the categorical preprocessing schema")
        if list(outcomes) != [key, "affairs", "had_affair"]:
            raise ValueError(f"{dataset}: unexpected outcome schema")
        frame = features.merge(outcomes, on=key, how="outer", validate="one_to_one", sort=True)
        if (len(frame) != fields["rows"] or frame.isna().any().any()
                or frame[key].tolist() != list(range(1, fields["rows"] + 1))):
            raise ValueError(f"{dataset}: incomplete or invalid aligned records")
        if (not np.isfinite(frame["affairs"]).all() or frame["affairs"].lt(0).any()
                or not frame["had_affair"].isin([0, 1]).all()
                or not frame["had_affair"].eq(frame["affairs"].gt(0).astype(int)).all()):
            raise ValueError(f"{dataset}: invalid or inconsistent outcomes")
        for feature, labels in category_orders(dataset, columns).items():
            if not frame[feature].isin(labels).all():
                raise ValueError(f"{dataset}: unknown labels for {feature}")
        frames[dataset] = frame
    return frames, schema


def summarize(frame: pd.DataFrame, orders: dict[str, list[str]]) -> dict[str, pd.DataFrame]:
    """Use all records for overall proportions and each category's n for its rate."""
    total, positive = len(frame), int(frame["had_affair"].sum())
    overall = pd.DataFrame([{
        "total_observations": total, "positive_count": positive,
        "positive_proportion": positive / total,
    }])
    categories, descriptions = [], []
    for feature, labels in orders.items():
        groups = frame.groupby(feature, sort=False)["had_affair"].agg(["size", "sum"])
        groups = groups.reindex(labels, fill_value=0)
        for label, row in groups.iterrows():
            n, positives = int(row["size"]), int(row["sum"])
            categories.append({
                "feature": feature, "category": label, "n": n,
                "positive_count": positives,
                "positive_proportion": positives / n if n else np.nan,
                "sample_proportion": n / total, "small_group": n < MIN_GROUP_N,
            })
        mode = groups["size"].idxmax()
        descriptions.append({
            "feature": feature, "total_observations": total,
            "nonmissing_count": int(frame[feature].notna().sum()),
            "missing_count": int(frame[feature].isna().sum()),
            "observed_categories": int(groups["size"].gt(0).sum()),
            "most_common_category": mode, "most_common_n": int(groups.loc[mode, "size"]),
            "most_common_proportion": int(groups.loc[mode, "size"]) / total,
        })
    return {"overview": overall, "categories": pd.DataFrame(categories),
            "descriptive": pd.DataFrame(descriptions)}


def display_label(label: str) -> str:
    """Shorten display text without changing stored survey labels or measurements."""
    if label.startswith("over_10_years_oldest_child_"):
        child_age = label.removeprefix("over_10_years_oldest_child_").replace("_", "-")
        child_age = child_age.replace("under-", "under ").replace("-plus", "+")
        return f"Over 10 years\noldest child {child_age}"
    text = re.sub(r"(\d+)_(\d+)", r"\1-\2", label).replace("_", " ")
    return text.capitalize()


def plot_categories(tables: dict, filename: str, path: Path) -> None:
    """Two separate survey panels on the same percentage scale, with every n shown."""
    title, *features = FIGURES[filename]
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 12}):
        fig = plt.figure(figsize=(16, 9), dpi=200, facecolor="white")
        fig.text(0.02, 0.95, title, fontsize=24, weight="bold")
        fig.text(0.02, 0.90, "Observed affair proportions | Unweighted samples; surveys analyzed separately",
                 fontsize=14, color="#555555")
        for panel, ((dataset, (name, color)), feature) in enumerate(zip(SURVEYS.items(), features)):
            offset = panel * 0.5
            ax = fig.add_axes([0.19 + offset, 0.19, 0.19, 0.55])
            rows = tables[dataset]["categories"].query("feature == @feature")
            overall = tables[dataset]["overview"].iloc[0]
            y = np.arange(len(rows))
            ax.barh(y, rows["positive_proportion"], height=0.55, color=color, zorder=2)
            ax.set_yticks(y, [display_label(label) for label in rows["category"]])
            ax.set_ylim(len(rows) - 0.5, -0.5)
            ax.set_xlim(0, 1)
            ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            ax.set_xlabel("Positive outcomes / category n", labelpad=10)
            ax.axvline(overall["positive_proportion"], color="#555555", linestyle=":", linewidth=1.5)
            ax.grid(axis="x", color="#E5E7EB", linewidth=0.7, zorder=0)
            ax.tick_params(axis="y", length=0, pad=10)
            for spine in ax.spines.values():
                spine.set_visible(False)
            for position, row in enumerate(rows.itertuples()):
                rate = f"{row.positive_proportion:.1%}" if row.n else "undefined"
                flag = " *" if row.small_group else ""
                ax.text(1.025, position, f"{row.positive_count:,}/{row.n:,} ({rate}){flag}",
                        transform=ax.get_yaxis_transform(), va="center", fontsize=12)
            fig.text(0.02 + offset, 0.83, name, fontsize=17, weight="bold", color=color)
            fig.text(0.02 + offset, 0.79,
                     f"Overall: {int(overall['positive_count']):,}/{int(overall['total_observations']):,}"
                     f" positive ({overall['positive_proportion']:.1%})", fontsize=13)
        fig.text(0.02, 0.09, "Labels: positives / category n (percent).  * n < 30; interpret cautiously."
                 "  Dotted line: survey's overall proportion.", fontsize=12, color="#555555")
        fig.text(0.02, 0.045, "Outcome: affairs > 0. Fair: time-in-affairs measure; AER: past-year frequency."
                 " Descriptive, unadjusted sample associations.", fontsize=12, color="#555555")
        fig.savefig(path, metadata={"Software": "affairs-eda"})
        plt.close(fig)


def run(root: Path = ROOT, results_dir: Path | None = None,
        figures_dir: Path | None = None) -> dict:
    """Write three CSVs per survey and five figures from committed processed files."""
    results_dir = results_dir if results_dir is not None else root / "results/eda"
    figures_dir = figures_dir if figures_dir is not None else root / "reports/figures/eda"
    frames, schema = load_inputs(root)
    tables = {dataset: summarize(frame, category_orders(dataset, schema[dataset]["categorical_features"]))
              for dataset, frame in frames.items()}
    results_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    for dataset, outputs in tables.items():
        for kind, table in outputs.items():
            table.to_csv(results_dir / f"{dataset}_{kind}.csv", index=False,
                         encoding="utf-8", lineterminator="\n", float_format="%.10f")
    for filename in FIGURES:
        plot_categories(tables, filename, figures_dir / f"{filename}.png")
    return tables


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results/eda")
    parser.add_argument("--figures-dir", type=Path, default=ROOT / "reports/figures/eda")
    args = parser.parse_args(argv)
    try:
        tables = run(results_dir=args.results_dir, figures_dir=args.figures_dir)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"EDA failed: {error}\n")
    for dataset, outputs in tables.items():
        row = outputs["overview"].iloc[0]
        print(f"{dataset}: {int(row['positive_count'])}/{int(row['total_observations'])}"
              f" positive ({row['positive_proportion']:.2%})")
    print("Wrote six summary CSVs and five figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
