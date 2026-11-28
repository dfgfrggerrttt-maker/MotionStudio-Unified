#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verification suite for MotionStudio-Unified EP100 upgrade."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.storage_router import detect_platform, resolve_movies_dir, route_video_file
from engine.style_system_30 import auto_assign_styles_for_html, inject_style_system_into_html
from engine.vfx_director import inject_vfx_into_html, select_vfx_recipe
from engine.thumbnail_studio import generate_ab_thumbnails
from engine.pre_render_compact import recommended_breath_ms


def run_tests():
    # 1. Phone Movies Storage Router tests
    assert detect_platform("yt_ai_ar") == "youtube"
    assert detect_platform("simlogic_en") == "youtube"
    assert detect_platform("fb_gold_en") == "facebook"
    assert detect_platform("telegram") == "telegram"

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        assert resolve_movies_dir("yt_ai_ar", base=base).name == "YouTube_Channel"
        assert resolve_movies_dir("fb_gold_en", base=base).name == "Facebook_Page"
        assert resolve_movies_dir("telegram", base=base).name == "Telegram"
        dummy = base / "sample.mp4"
        dummy.write_bytes(b"mp4data")
        routed = route_video_file(dummy, "fb_gold_en", copy_mode=True, base=base)
        assert routed.parent.name == "Facebook_Page" and routed.is_file()

    # 2. Multi-Channel Registry test
    reg_p = ROOT / "channels" / "registry.json"
    assert reg_p.is_file(), "channels/registry.json missing"
    reg = json.loads(reg_p.read_text(encoding="utf-8"))
    assert len(reg.get("channels", [])) >= 3, "Expected >= 3 registered channels"

    # 3. Deterministic Style Director & Aspect-Safe SVG test
    raw_html = (
        '<html><head></head><body>'
        '<section class="scene" data-style="auto"><h1 data-say="Gold vs Cash comparison">Compare</h1></section>'
        '<section class="scene"><h1 data-say="Gold rose 42% to $3,650">Stats</h1></section>'
        '</body></html>'
    )
    assigned = auto_assign_styles_for_html(raw_html)
    assert 'data-style="split-cards"' in assigned, "Expected split-cards for comparison"
    assert 'data-style="data-dashboard"' in assigned, "Expected data-dashboard for stats"

    styled = inject_style_system_into_html(raw_html)
    assert 'preserveAspectRatio="none"' not in styled, "SVG distortion attribute must be removed"
    assert "xMidYMid slice" in styled
    assert "ms-vfx-js" in styled and "ms-vfx-css" in styled

    # 4. VFX Director semantic routing & off-switch test
    assert "particles" in select_vfx_recipe("Quantum atom orbit in space", tier="lite")
    assert select_vfx_recipe("Anything", tier="off") == "off"
    vfx_off = inject_vfx_into_html(raw_html, tier="off")
    assert 'content="off"' in vfx_off

    # 5. High-CTR Thumbnail Studio A/B test
    with tempfile.TemporaryDirectory() as td:
        thumbs = generate_ab_thumbnails("Why Gold Never Rusts", "3,000+", lang="en", aspect="16:9", out_dir=Path(td))
        assert len(thumbs) == 3 and all(p.is_file() for p in thumbs)

    # 6. Pre-Render Breath Intelligence test
    assert 80 <= recommended_breath_ms("Simple short sentence") <= 120
    assert recommended_breath_ms("Why did gold jump 42%?") == 140

    print("✅ ALL EP100 UPGRADE VERIFICATION TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
