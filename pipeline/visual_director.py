#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/visual_director.py
===========================
Visual Intelligence Engine for MotionStudio-Unified:
  * Selects ONE cohesive theme per episode from the channel's allowed themes
    (never repeats the last 3 episodes; never defaults to navy).
  * Provides 5 flexible layout blueprints chosen by content semantics
    (Big Stat, Stacked Cards, Clean Split, Central Focus, Sequential Flow).
  * Enforces zero dead empty voids, crisp typography, and zero infinite loops.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES_FILE = ROOT / "channels" / "themes.json"

LAYOUT_BLUEPRINTS = [
    ("big-stat", "Giant central number/metric + short sharp insight cards (best for numbers, records, prices)."),
    ("stacked-cards", "3 crisp generously-padded sequential cards filling 65% of vertical space (best for key points/steps)."),
    ("clean-split", "High-contrast top/bottom or side-by-side split comparison (best for VS, Before/After, Myth vs Fact)."),
    ("central-focus", "Single strong SVG diagram or visual centerpiece in the middle with concise surrounding takeaways (best for science/concepts)."),
    ("sequential-flow", "3-stage vertical storytelling rail: Cause -> Mechanism -> Result (best for explainers & histories)."),
]


def load_themes() -> list:
    return json.loads(THEMES_FILE.read_text(encoding="utf-8"))


def pick_channel_theme(channel: dict, history: list, manual_theme: str = "auto") -> dict:
    all_themes = {t["id"]: t for t in load_themes()}
    allowed_ids = channel.get("allowed_themes") or list(all_themes.keys())
    pool = [all_themes[tid] for tid in allowed_ids if tid in all_themes] or list(all_themes.values())

    mt = (manual_theme or "auto").strip().lower()
    if mt and mt != "auto" and mt in all_themes:
        return all_themes[mt]

    recent = [h.get("theme") for h in history[-3:] if h.get("theme")]
    fresh = [t for t in pool if t["id"] not in recent] or pool
    return random.choice(fresh)


def build_visual_directive(channel: dict, theme: dict, emoji_names: list) -> str:
    is_ar = channel["lang"].startswith("ar")
    font_head = "'Alexandria', 'Noto Sans Arabic', sans-serif" if is_ar else "'Inter', 'Segoe UI', system-ui, sans-serif"
    font_body = "'IBM Plex Sans Arabic', 'Noto Sans Arabic', sans-serif" if is_ar else "'Inter', 'Segoe UI', system-ui, sans-serif"
    safe_pad = "75px 125px 225px 55px" if channel["size"] == "1080x1920" else "60px 80px 80px 80px"
    layouts_txt = "\n".join(f'  - data-layout="{lid}": {desc}' for lid, desc in LAYOUT_BLUEPRINTS)
    emojis_csv = ", ".join(emoji_names[:40])

    return f"""
=== 1. COHESIVE SINGLE-EPISODE THEME (NO RANDOM JUMPS, NO DEFAULT NAVY) ===
Theme ID: {theme['id']} ({theme['label']}) | Mode: {theme['mode'].upper()}
Direction: {theme['style_note']}
Use ONE cohesive palette across ALL scenes via `:root`:
  --bg: {theme['bg']}; --surface: {theme['surface']}; --surface2: {theme['surface2']};
  --text: {theme['text']}; --muted: {theme['muted']};
  --accent: {theme['accent']}; --accent2: {theme['accent2']}; --border: {theme['border']};
Fonts: Heading={font_head} | Body={font_body}

=== 2. VISUAL INTELLIGENCE LAYOUT SELECTION (5 ARCHITECTURES) ===
Pick the layout that best serves each scene's information (NEVER repeat two consecutive data-layout values):
{layouts_txt}

=== 3. FRAME-0 INSTANT CLARITY + ZERO DEAD VOIDS + SAFE ZONES ===
* Viewport: {channel['size']} | Safe padding on .scene: `{safe_pad}`
* FORBIDDEN: `justify-content: space-between` on `.scene`, `display: none` on `.scene`, `infinite` animations, or `progress-bar` elements.
* Wrap main elements in `.scene-body {{ flex: 1; display: flex; flex-direction: column; justify-content: space-evenly; gap: 22px; }}`.
* Scene 1 MUST be visually rich and 100% opaque at t=0.00s (no black start). Put a `data-hero="1"` centerpiece in every scene.
* Keep `<svg>` purely for crisp vector shapes/diagrams (NO Arabic `<text>` inside `<svg>`).
* Local stickers available (`../assets/emoji/NAME.png`): [{emojis_csv}]
* Vary transitions/entrances (`data-anim`: `top`, `right`, `left`, `bottom`, `pop`, `slam`, `tilt`) and SFX (`data-sfx`: `bubble`, `pop`, `ding`, `kaching`, `impact`, `sparkle`).
"""
