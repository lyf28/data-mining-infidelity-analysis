"""Build the slide fonts: three OFL fonts cut down to the characters the deck uses.

The deck in slides/dm-final-findings/ uses three variable fonts from Google Fonts:

    Noto Serif TC   titles                    -> assets/fonts/deck-serif-tc.woff2
    Noto Sans TC    body text                 -> assets/fonts/deck-sans-tc.woff2
    JetBrains Mono  numbers and rule notation -> assets/fonts/deck-mono.woff2

The full fonts are 12-17 MB each, so only the characters in index.tsx and assets/*.json are
kept (plus printable ASCII). The weight axis is kept, so every font weight still works. The
fonts are under the SIL Open Font License 1.1; the licence files are copied next to the subsets.

Run it again after adding text with new characters to the slides (needs Python 3.9+):

    pip install fonttools brotli
    npm run fonts

The original fonts are downloaded once from github.com/google/fonts into --cache.
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent.parent
DECK = HERE / "slides" / "dm-final-findings"
GOOGLE_FONTS = "https://raw.githubusercontent.com/google/fonts/main/ofl"
FONTS = {
    # output name: (Google Fonts folder, variable font file, licence file name in assets/fonts)
    "deck-serif-tc": ("notoseriftc", "NotoSerifTC[wght].ttf", "OFL-NotoSerifTC.txt"),
    "deck-sans-tc": ("notosanstc", "NotoSansTC[wght].ttf", "OFL-NotoSansTC.txt"),
    "deck-mono": ("jetbrainsmono", "JetBrainsMono[wght].ttf", "OFL-JetBrainsMono.txt"),
}
# Name records kept in the subsets: the usual 0-6 plus the licence description and URL.
NAME_IDS = [0, 1, 2, 3, 4, 5, 6, 13, 14]


def used_text(deck: Path = DECK) -> str:
    """Every character in the slide source and its data files, plus printable ASCII."""
    files = [deck / "index.tsx", *sorted((deck / "assets").glob("*.json"))]
    chars = set("".join(chr(c) for c in range(0x20, 0x7F)))
    for path in files:
        chars |= set(path.read_text(encoding="utf-8"))
    return "".join(sorted(c for c in chars if c.isprintable()))


def _download(url: str, path: Path) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {url}")
        with urllib.request.urlopen(url) as response:  # noqa: S310 (fixed https URL)
            path.write_bytes(response.read())
    return path


def build(cache: Path, out: Path, deck: Path = DECK) -> list[Path]:
    text = used_text(deck)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, (folder, font_file, licence) in FONTS.items():
        quoted = font_file.replace("[", "%5B").replace("]", "%5D")
        source = _download(f"{GOOGLE_FONTS}/{folder}/{quoted}", cache / folder / font_file)
        _download(f"{GOOGLE_FONTS}/{folder}/OFL.txt", cache / folder / "OFL.txt")
        (out / licence).write_bytes((cache / folder / "OFL.txt").read_bytes())

        options = subset.Options()
        options.flavor = "woff2"
        options.hinting = False
        options.name_IDs = NAME_IDS
        options.layout_features = ["*"]
        font = TTFont(source)
        subsetter = subset.Subsetter(options)
        subsetter.populate(text=text)
        subsetter.subset(font)
        target = out / f"{name}.woff2"
        subset.save_font(font, target, options)
        missing = [c for c in text if ord(c) > 0x7F and ord(c) not in font.getBestCmap()]
        print(f"{target.relative_to(HERE)}: {target.stat().st_size / 1024:.0f} KB, "
              f"{len(font.getGlyphOrder())} glyphs, {len(missing)} characters left to the fallback font")
        written.append(target)
    return written


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Subset the slide fonts to the characters the deck uses.")
    parser.add_argument("--cache", type=Path, default=HERE / "node_modules" / ".cache" / "deck-fonts",
                        help="where the original fonts are downloaded (default: node_modules/.cache/deck-fonts)")
    parser.add_argument("--out", type=Path, default=DECK / "assets" / "fonts",
                        help="output folder (default: slides/dm-final-findings/assets/fonts)")
    args = parser.parse_args(argv)
    build(args.cache, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
