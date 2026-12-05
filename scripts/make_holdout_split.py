"""Create the fixed discovery/holdout split used by task D's replication check.

Run from the repository root:

    python scripts/make_holdout_split.py

Writes data/splits/gss_holdout_split.csv with one row per respondent of the
full GSS extract: year, id, split ("discovery" 70% or "holdout" 30%), stratified
by year x sex x outcome. The balanced extract reuses the same (year, id) keys,
so one file serves both. Rerunning reproduces the file byte for byte.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rule_tools as rt  # noqa: E402


def main() -> int:
    full = rt.load_gss("full")
    split = rt.make_split(full)
    path = rt.ROOT / rt.SPLIT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    split.to_csv(path, index=False, lineterminator="\n")
    summary = full.merge(split, on=rt.KEYS).groupby("split")[rt.TARGET].agg(
        respondents="size", affair_rate="mean"
    )
    print(summary.round(4).to_string())
    print(f"Wrote {rt.SPLIT_PATH.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
