"""Swap the deck's web fonts in an exported PPTX for fonts that PowerPoint on Windows has.

open-slide's "Export as PPTX" names the fonts the slides use in the browser: Deck Serif TC,
Deck Sans TC and Deck Mono, the subsets made by subset_fonts.py. PowerPoint does not have
them, so this script rewrites the Latin, East Asian and complex-script font of every run:

    Deck Serif TC  -> Cambria for Latin text, PMingLiU (新細明體) for Chinese
    Deck Sans TC   -> Microsoft JhengHei (微軟正黑體)
    Deck Mono      -> Consolas for Latin text, Microsoft JhengHei for Chinese

The charts are pictures in the PPTX, so they keep the fonts of the slides. Usage:

    python scripts/pptx_fonts.py dm-final-findings.pptx exports/final-presentation-draft.pptx
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

# web font -> font for each slot of a run: <a:latin>, <a:ea> and <a:cs>
FONTS = {
    "Deck Serif TC": {"latin": "Cambria", "ea": "PMingLiU", "cs": "Cambria"},
    "Deck Sans TC": {"latin": "Microsoft JhengHei", "ea": "Microsoft JhengHei", "cs": "Microsoft JhengHei"},
    "Deck Mono": {"latin": "Consolas", "ea": "Microsoft JhengHei", "cs": "Consolas"},
}
FONT_TAG = re.compile(r'<a:(latin|ea|cs) typeface="([^"]*)"')


def swap_fonts(xml: str, counts: Counter) -> str:
    """Replace the web fonts in one XML part; count the replacements per web font."""

    def replace(match: re.Match) -> str:
        slot, font = match.groups()
        if font not in FONTS:
            return match.group(0)
        counts[font] += 1
        return f'<a:{slot} typeface="{FONTS[font][slot]}"'

    return FONT_TAG.sub(replace, xml)


def convert(source: Path, target: Path) -> Counter:
    """Write a copy of the PPTX at source to target with the fonts swapped."""
    counts: Counter = Counter()
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.endswith(".xml"):
                data = swap_fonts(data.decode("utf-8"), counts).encode("utf-8")
            zout.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path, help="PPTX downloaded from open-slide")
    parser.add_argument("target", type=Path, help="where to write the PPTX with PowerPoint fonts")
    args = parser.parse_args(argv)
    if args.source.resolve() == args.target.resolve():
        parser.error("write to a different file than the source")
    counts = convert(args.source, args.target)
    if not counts:
        print("No Deck fonts found; is this the PPTX exported from the deck?", file=sys.stderr)
        return 1
    for font, n in sorted(counts.items()):
        print(f"{font}: {n} font tags replaced")
    print(f"Wrote {args.target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
