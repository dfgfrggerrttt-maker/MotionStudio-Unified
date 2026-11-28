#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verification suite for MotionStudio-Unified EP102 upgrade."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.style_system_30 import inject_style_system_into_html
from engine.vfx_director import select_transition_for_scene, select_vfx_recipe
from engine.thumbnail_studio import generate_ab_thumbnails, send_thumbnails_telegram
from engine.pre_render_compact import compact_tts_segments, compact_wav_silence


def run_ep102_tests():
    # 1. Verify transitions, charts & motiondna runtime files exist and contain zero raster image refs
    vfx_dir = ROOT / "assets" / "vfx"
    for fname in ("motion_dna_runtime.js", "transitions.css", "transitions.js", "charts_engine.js"):
        fp = vfx_dir / fname
        assert fp.is_file() and fp.stat().st_size > 200, f"Missing VFX asset: {fname}"
        low = fp.read_text(encoding="utf-8").lower()
        assert ".jpg" not in low and ".png" not in low and ".webp" not in low, f"Raster ref found in {fname}"

    # 2. Verify Frame 0 transition protection (scene 1 must be 'none', scene 2+ contextual)
    assert select_transition_for_scene("Gold vs Cash", scene_index=1) == "none"
    assert select_transition_for_scene("Gold vs Cash", scene_index=2) == "split-curtain"
    assert select_transition_for_scene("Gold rose 42%", scene_index=3) == "zoom-through"

    # 3. Verify charts & motiondna injection through Style System 30
    sample = (
        '<html><head></head><body>'
        '<section class="scene" data-style="auto">'
        '<h1>Gold Surge</h1>'
        '<div data-chart="bar" data-values="10,45,84" data-labels="Q1,Q2,Q3"></div>'
        '<span data-count-to="675" data-suffix=" Tons"></span>'
        '</section>'
        '<section class="scene" data-style="auto">'
        '<h1>Gold vs Cash</h1>'
        '</section>'
        '</body></html>'
    )
    out = inject_style_system_into_html(sample)
    assert "charts" in select_vfx_recipe('<div data-chart="bar"></div>')
    assert 'data-transition="split-curtain"' in out
    assert "ms-chart-svg" in out and "is-active-focus" in out

    # 4. Verify Thumbnail Studio Telegram clean skip when secrets are absent
    with tempfile.TemporaryDirectory() as td:
        thumbs = generate_ab_thumbnails("100 Cheaters vs Nice", "84%", out_dir=Path(td))
        assert len(thumbs) == 3
        res = send_thumbnails_telegram(thumbs)
        assert isinstance(res, list)

    # 5. Verify Pre-Render Compaction safe fallback
    with tempfile.TemporaryDirectory() as td:
        fake_wav = Path(td) / "s1.wav"
        fake_wav.write_bytes(b"RIFF0000WAVEfmt ")
        r = compact_wav_silence(fake_wav, Path(td) / "out.wav", breath_ms=110)
        assert r["status"] in ("compacted", "fallback_no_ffmpeg", "fallback_error")
        plan = compact_tts_segments([fake_wav], ["Why did gold rise 42%?"], execute_trim=True, out_dir=Path(td))
        assert plan["segments"][0]["breath_ms"] == 140

    print("✅ ALL EP102 UPGRADE VERIFICATION TESTS PASSED!")


if __name__ == "__main__":
    run_ep102_tests()
