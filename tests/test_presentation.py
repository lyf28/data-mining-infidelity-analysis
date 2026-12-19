"""Tests for the slide deck's data files and PPTX font swap (presentation/)."""

import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "presentation" / "scripts"))

import pptx_fonts  # noqa: E402
import presentation_data as pdata  # noqa: E402


@pytest.fixture(scope="module")
def fresh(tmp_path_factory):
    return pdata.write(tmp_path_factory.mktemp("slides"))


@pytest.mark.parametrize("name", ["data.json", "e_candidates.json"])
def test_committed_slide_data_is_up_to_date(fresh, name):
    """Rerun `python scripts/presentation_data.py` after the results change."""
    committed = (pdata.OUT_DIR / name).read_text(encoding="utf-8")
    assert (fresh / name).read_text(encoding="utf-8") == committed


def test_slide_data_matches_the_summary_tables(fresh):
    data = json.loads((fresh / "data.json").read_text(encoding="utf-8"))
    rules = {r["rule_id"]: r for r in data["rules"]}
    assert len(rules) == 73
    assert rules["C01"]["discovery_n"] == 129
    checks = {c["source"]: c for c in data["checks"]}
    assert sum(checks[s]["holdout_ci_claimed_side"] for s in ("proposal", "C", "E")) == 52
    candidates = json.loads((fresh / "e_candidates.json").read_text(encoding="utf-8"))
    assert len(candidates["rows"]) == 9_716
    assert all(len(row) == len(candidates["columns"]) for row in candidates["rows"])


def test_swap_fonts_maps_each_slot():
    xml = ('<a:rPr><a:latin typeface="Deck Mono"/><a:ea typeface="Deck Mono"/><a:cs typeface="Deck Mono"/>'
           '</a:rPr><a:rPr><a:latin typeface="Deck Serif TC"/><a:ea typeface="Deck Serif TC"/></a:rPr>'
           '<a:latin typeface="Calibri"/>')
    counts = Counter()
    out = pptx_fonts.swap_fonts(xml, counts)
    assert '<a:latin typeface="Consolas"' in out
    assert '<a:ea typeface="Microsoft JhengHei"' in out
    assert '<a:cs typeface="Consolas"' in out
    assert '<a:latin typeface="Cambria"' in out and '<a:ea typeface="PMingLiU"' in out
    assert '<a:latin typeface="Calibri"' in out
    assert "Deck" not in out
    assert counts == {"Deck Mono": 3, "Deck Serif TC": 2}


def test_convert_rewrites_only_xml_parts(tmp_path):
    source, target = tmp_path / "in.pptx", tmp_path / "out.pptx"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("ppt/slides/slide1.xml", '<a:latin typeface="Deck Sans TC"/>')
        z.writestr("ppt/media/image1.png", b'typeface="Deck Sans TC"')
    counts = pptx_fonts.convert(source, target)
    assert counts == {"Deck Sans TC": 1}
    with zipfile.ZipFile(target) as z:
        assert z.namelist()[0] == "[Content_Types].xml"
        assert z.read("ppt/slides/slide1.xml") == b'<a:latin typeface="Microsoft JhengHei"/>'
        assert z.read("ppt/media/image1.png") == b'typeface="Deck Sans TC"'
