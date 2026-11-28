#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/vfx_director.py
======================
Lightweight, opt-in Visual Enhancement Engine director (Phase 1 CPU-Native).
  * Analyzes scene text/intent and assigns data-vfx recipes (depth, light, particles, trails).
  * Supports episode-level overrides.json without editing HTML.
  * Respects channel vfx_tier (off | lite | full) and Brand DNA (progress bar, corner badge).
  * Injects assets/vfx/* cleanly without breaking __mSeek(t) or Frame 0 stability.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SEMANTIC_VFX_RULES = [
    (r"(?:planet|orbit|space|quantum|atom|star|physics|كوكب|فضاء|ذرة|فيزياء|علم)", "depth,particles"),
    (r"(?:gold|price|dollar|bank|ton|market|\$|%|ذهب|سعر|دولار|بنك|استثمار|أرباح)", "depth,light"),
    (r"(?:ai|app|tool|saas|workflow|code|ذكاء اصطناعي|أداة|تطبيق|برمجة|تقنية)", "depth,light,trails"),
    (r"(?:\bvs\b|versus|مقارنة|ضد|الفرق بين)", "depth"),
    (r"(?:step|rule|history|year|خطوة|تاريخ|سنة|قاعدة)", "depth,trails"),
]


def select_vfx_recipe(scene_text: str, tier: str = "lite") -> str:
    if (tier or "lite").lower() == "off":
        return "off"
    txt = (scene_text or "").lower()
    for pat, recipe in SEMANTIC_VFX_RULES:
        if re.search(pat, txt, flags=re.I):
            return recipe
    return "depth"


def load_episode_overrides(html_path: Path | None) -> dict:
    if not html_path:
        return {}
    cand = html_path.with_name(f"{html_path.stem}.overrides.json")
    if cand.is_file():
        try:
            return json.loads(cand.read_text(encoding="utf-8"))
        except Exception:
            return {}
    generic = html_path.parent / "overrides.json"
    if generic.is_file():
        try:
            return json.loads(generic.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def inject_vfx_into_html(html: str, tier: str = "lite", brand_dna: dict | None = None, overrides: dict | None = None) -> str:
    tier_norm = (tier or "lite").strip().lower()
    ov = overrides or {}
    scene_overrides = ov.get("scenes", {})
    scene_idx = 0

    def _enhance_section(m):
        nonlocal scene_idx
        scene_idx += 1
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        sc_ov = scene_overrides.get(str(scene_idx), {})

        # Apply optional style override from overrides.json
        if sc_ov.get("style"):
            if re.search(r'\bdata-style=(["\']).*?\1', open_tag, flags=re.I):
                open_tag = re.sub(r'\bdata-style=(["\']).*?\1', f'data-style="{sc_ov["style"]}"', open_tag, count=1)
            else:
                open_tag = open_tag[:-1] + f' data-style="{sc_ov["style"]}">'

        # Assign semantic data-vfx if not already set
        if "data-vfx=" not in open_tag.lower():
            recipe = sc_ov.get("vfx") or select_vfx_recipe(inner, tier=tier_norm)
            open_tag = open_tag[:-1] + f' data-vfx="{recipe}">'

        return open_tag + inner + close_tag

    out = re.sub(r"(<section\b[^>]*>)([\s\S]*?)(</section>)", _enhance_section, html, flags=re.I)

    # Inject VFX tier meta
    if 'name="motion:vfx_tier"' not in out and "</head>" in out:
        out = out.replace("</head>", f'  <meta name="motion:vfx_tier" content="{tier_norm}">\n</head>', 1)

    # Inject CSS + JS assets (always include layout_guard; include VFX modules if tier != off)
    vfx_dir = ROOT / "assets" / "vfx"
    css_parts = []
    js_parts = []

    if (vfx_dir / "depth_light.css").is_file():
        css_parts.append((vfx_dir / "depth_light.css").read_text(encoding="utf-8"))

    if (vfx_dir / "layout_guard.js").is_file():
        js_parts.append((vfx_dir / "layout_guard.js").read_text(encoding="utf-8"))

    if tier_norm != "off":
        for js_name in ("vfx_core.js", "depth_light.js", "particles_trails.js"):
            jp = vfx_dir / js_name
            if jp.is_file():
                js_parts.append(jp.read_text(encoding="utf-8"))

    if css_parts and 'id="ms-vfx-css"' not in out:
        style_tag = '<style id="ms-vfx-css">\n' + "\n".join(css_parts) + "\n</style>\n"
        out = out.replace("</head>", style_tag + "</head>", 1) if "</head>" in out else style_tag + out

    # Optional Brand DNA bar & corner badge
    if brand_dna and 'id="ms-brand-progress"' not in out and "</body>" in out:
        primary = brand_dna.get("primary_color", "#FF6B35")
        label = brand_dna.get("channel_label", "")
        brand_html = ""
        if brand_dna.get("progress_bar", True):
            brand_html += f'<div id="ms-brand-progress" style="--ms-brand-primary:{primary};"><div id="ms-brand-progress-fill"></div></div>\n'
        if brand_dna.get("corner_badge", False) and label:
            brand_html += f'<div id="ms-brand-corner">{label}</div>\n'
        out = out.replace("</body>", brand_html + "</body>", 1)

    if js_parts and 'id="ms-vfx-js"' not in out:
        script_tag = '<script id="ms-vfx-js">\n' + "\n".join(js_parts) + "\n</script>\n"
        out = out.replace("</body>", script_tag + "</body>", 1) if "</body>" in out else out + script_tag

    return out
