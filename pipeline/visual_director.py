
# STYLE_SYSTEM_30 INTEGRATION
try:
    from engine.style_system_30 import STYLES_30, choose_style_for_scene, resolve_blended_style
except Exception:
    STYLES_30 = []
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/visual_director.py
===========================
Visual Intelligence Engine for MotionStudio-Unified (v3.4):
  * Selects ONE cohesive theme per episode from the channel's allowed themes
    (never repeats the last 3 episodes; never defaults to navy).
  * Provides 5 flexible layout blueprints + v3.4 Automatic Cinematic Visuals
    and Sequential Title-First Rolling Card Slot Replacement.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES_FILE = ROOT / "channels" / "themes.json"

LAYOUT_BLUEPRINTS = [
    ("big-stat", "Giant central number/metric + short sharp insight cards (best for numbers, records, prices)."),
    ("stacked-cards", "Crisp generously-padded rolling cards filling the screen (best for key points/steps)."),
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
THEME_BG_PROMPT (USE THIS exact prompt inside data-bg-prompt="..." on main <section class="scene"> tags, varying camera angle/details slightly per scene): {theme.get('bg_prompt', 'cinematic dark luxury background, vertical 9:16, no text, 8k')}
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
* Scene 1 MUST be visually rich and 100% opaque at t=0.00s (no black start). Put a `data-hero="1"` centerpiece in every scene.
* Keep `<svg>` purely for crisp vector shapes/diagrams (NO Arabic `<text>` inside `<svg>`).
* Local stickers available (`../assets/emoji/NAME.png`): [{emojis_csv}]
* Vary transitions/entrances (`data-anim`: `top`, `right`, `left`, `bottom`, `pop`, `slam`, `tilt`) and SFX (`data-sfx`: `bubble`, `pop`, `ding`, `kaching`, `impact`, `sparkle`).

=== 4. 30 BRIGHT MOTION GRAPHICS STYLES + 10 CARD SYSTEMS + 70/30 BLENDING (v4.0) ===
* STRICTLY BRIGHT & VIBRANT PALETTES ONLY (Cream, Peach, Coral, Sky Blue, Mint, Lavender, Sunshine Yellow). NEVER use black or dark navy backgrounds.
* ZERO EXTERNAL IMAGES: Never use PNG/JPG/WebP URLs or data-bg-prompt internet images. Use `data-style="<style-id>"` or `data-style-blend="<primary>+<secondary>"` (75%/25%) on each `<section class="scene">`.
* CONTENT-AWARE SCENE MATCHING: Comparisons -> `split-cards` or `modular-grid`; Stats -> `data-dashboard`; Steps -> `timeline-cards` or `process-flow`; Bold Headlines -> `kinetic-typography`; Science -> `scientific-cards`; Story -> `cinematic-color`; Multi-items -> `floating-cards` or `layered-stack`.
* NEVER ask the user for images. For cinematic/story/science scenes, add `data-bg-prompt="cinematic dark moody ..."` directly on `<section class="scene">`, or `<img data-img-prompt="..." />`. The engine automatically generates & caches them with Ken Burns motion.
* SEQUENTIAL CHOREOGRAPHY (TITLE FIRST -> FULL SCREEN -> ROLLING REPLACEMENT):
  1. Put `data-hero="1"` AND `data-say="..."` on the scene `<h1>` so the title appears immediately at Frame 0 and speaks FIRST.
  2. Fill the screen with 4 card slots (`.slot-deck` with 4 `.slot-box` containers; zero giant empty black voids).
  3. Each card inside slot N gets `data-slot="N"` and `data-exit="left"` (or `right`/`up`) plus `data-anim="right|left|bottom|pop"`.
  4. NEVER nest Wave 1 & Wave 2 inside the same wrapper div (breaks DOM speech order!). Place ALL cards as direct children of `.slot-deck` in strict speaking order: Cards 1..4 (`data-slot="1..4"`) FIRST so the screen fills completely, THEN Cards 5..8 (`data-slot="1..4"`). Position them via CSS `[data-slot="1"] {{ grid-row: 1; grid-column: 1; }}` ... `[data-slot="4"] {{ grid-row: 4; grid-column: 1; }}` so Card 5 replaces Card 1 ONLY after all 4 slots are full.
* NO PRE-DRAWN FLOATING CONNECTORS: Never draw static empty vertical pipes, arrows, or workflow nodes across empty space before cards enter. Attach any connector line or node directly to its card via CSS (e.g., `.card::before` / `.card::after`) so the visual flow builds dynamically as each card enters.
* TYPOGRAPHY BALANCE: Minimum body/card font-size is 34px-40px; Hero stats must be 150px-200px free-standing (not cramped inside small boxes).
"""
