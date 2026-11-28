#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.style_system_30 import inject_style_system_into_html
from engine.storyboard_director import build_structured_storyboard, render_storyboard_to_html
from engine.widgets_kit import expand_motion_widgets
from engine.visual_qa import audit_html_visual_quality, wcag_contrast_ratio
from engine.audio_pro import mix_background_music_autoduck

def run_ep103_tests():
    for fn in ("word_sync.css", "word_sync.js", "virtual_camera.js"):
        assert (ROOT / "assets" / "vfx" / fn).is_file()
    sb = build_structured_storyboard(["Why 90% of traders lose", "Central banks bought 675 tons", "Start smart"], title="Gold", lang="en")
    assert sb["scenes"][0]["is_hook"] is True and 'data-role="hook"' in render_storyboard_to_html(sb)
    doc = '<section class="scene" data-style="auto"><ms-phone title="AI" message="Fast"></ms-phone><ms-vs-meter left="Gold" right="Cash" left-pct="80"></ms-vs-meter><ms-iso-bars values="30,60,95"></ms-iso-bars><ms-globe label="World"></ms-globe></section>'
    styled = inject_style_system_into_html(f"<html><head></head><body>{doc}</body></html>")
    assert "ms-word" in styled and "ms-camera-rig" in styled and "ms-widget-phone" in styled and "ms-widget-iso" in styled
    assert audit_html_visual_quality(styled)["passed"] is True and wcag_contrast_ratio("#0F172A", "#FFF8E7") >= 12.0
    assert (ROOT / "preview" / "episode_studio.html").is_file()
    with tempfile.TemporaryDirectory() as td:
        v, out = Path(td) / "v.wav", Path(td) / "m.wav"
        v.write_bytes(b"RIFF0000WAVEfmt ")
        assert mix_background_music_autoduck(v, None, out)["status"] == "fallback_voice_only"
    print("✅ ALL EP103 (ALL 6 PACKS) VERIFICATION TESTS PASSED!")

if __name__ == "__main__":
    run_ep103_tests()
