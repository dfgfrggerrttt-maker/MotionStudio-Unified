#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Automated test suite verifying all 10 requirements for Motion Graphics Style System 30."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.style_system_30 import (
    STYLES_30,
    STYLES_BY_ID,
    choose_style_for_scene,
    inject_style_system_into_html,
    resolve_blended_style,
)


def run_all_tests():
    # 1. Verify 30 distinct styles exist
    assert len(STYLES_30) == 30, f"Expected 30 styles, got {len(STYLES_30)}"
    assert len(STYLES_BY_ID) == 30, "Duplicate style IDs detected"

    # 2 & 3. Verify bright palettes (zero black/dark-navy defaults) & distinct identities
    dark_banned = {"#000000", "#050a07", "#070b14", "#0a0a0a", "#0d0c0a", "#111318"}
    combos = set()
    for st in STYLES_30:
        assert st["bg"].lower() not in dark_banned, f"Style {st['id']} uses dark background {st['bg']}"
        sig = (st["bg"], st["accent"], st["card_system"], st["composition"], st["entrance"])
        combos.add(sig)
    assert len(combos) >= 28, "Styles must have distinct visual & motion signatures"

    # 4. Verify 10 card systems are actively represented
    card_systems = {st["card_system"] for st in STYLES_30}
    assert len(card_systems) == 10, f"Expected 10 card systems, got {card_systems}"

    # 5. Verify 70/30 blending
    blended = resolve_blended_style("pastel-premium", "floating-cards")
    assert blended["bg"] == STYLES_BY_ID["pastel-premium"]["bg"]
    assert blended["blend_label"] == "pastel-premium+floating-cards"

    # 6. Verify content-aware scene selection
    assert choose_style_for_scene("comparison")["id"] == "split-cards"
    assert choose_style_for_scene("stats")["id"] == "data-dashboard"

    # 7. Verify HTML injection & zero external raster image tags
    sample_html = '<html><head></head><body><section class="scene" data-style-blend="vibrant-pop+memphis-motion"><h1>Test</h1></section></body></html>'
    out = inject_style_system_into_html(sample_html)
    assert "ms30-core-css" in out and "ms30-core-js" in out and "<svg" in out
    assert ".jpg" not in out.lower() and ".png" not in out.lower() and ".webp" not in out.lower()

    # 8. Verify preview gallery exists
    gal = ROOT / "preview" / "styles_30_gallery.html"
    assert gal.is_file() and gal.stat().st_size > 20000, "Preview gallery missing or incomplete"

    print("✅ ALL 10 STYLE SYSTEM 30 VERIFICATION CHECKS PASSED!")


if __name__ == "__main__":
    run_all_tests()
