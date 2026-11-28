#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/vfx_director.py
======================
Visual Enhancement Engine Director (EP100 + EP102):
  * Semantic VFX recipe selection (depth, light, particles, trails, motiondna, charts, transition).
  * Context-aware seamless scene transitions (8 deterministic transitions; Frame 0 protected).
  * Deterministic Animated Charts & Counters injection.
  * Episode-level overrides.json & Brand DNA support.
  * Clean off-switch via vfx_tier="off".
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

SEMANTIC_TRANSITION_RULES = [
    (r"(?:\bvs\b|versus|مقارنة|ضد|الفرق بين)", "split-curtain"),
    (r"(?:%|\\$|million|billion|tons|نسبة|إحصائ|أرباح|ذهب|سعر)", "zoom-through"),
    (r"(?:step|first|second|third|timeline|خطوة|مراحل|تاريخ)", "whip-pan"),
    (r"(?:ai|app|tool|workflow|code|ذكاء اصطناعي|تقنية)", "diagonal-slice"),
    (r"(?:story|secret|imagine|قصة|سر|تخيل)", "iris-reveal"),
]


def select_vfx_recipe(scene_text: str, tier: str = "lite") -> str:
    if (tier or "lite").lower() == "off":
        return "off"
    txt = (scene_text or "").lower()
    base = "depth"
    for pat, recipe in SEMANTIC_VFX_RULES:
        if re.search(pat, txt, flags=re.I):
            base = recipe
            break
    extras = ["motiondna", "transition", "wordsync", "camera"]
    if "data-chart=" in txt or "data-count-to=" in txt:
        extras.append("charts")
    return ",".join(dict.fromkeys(base.split(",") + extras))


def select_transition_for_scene(scene_text: str, scene_index: int, tier: str = "lite") -> str:
    if (tier or "lite").lower() == "off" or scene_index <= 1:
        return "none"
    txt = (scene_text or "").lower()
    for pat, trans in SEMANTIC_TRANSITION_RULES:
        if re.search(pat, txt, flags=re.I):
            return trans
    fallback_cycle = ("iris-reveal", "whip-pan", "liquid-wipe", "card-morph", "light-leak")
    return fallback_cycle[(scene_index - 2) % len(fallback_cycle)]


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

        if sc_ov.get("style"):
            if re.search(r'\bdata-style=(["\']).*?\1', open_tag, flags=re.I):
                open_tag = re.sub(r'\bdata-style=(["\']).*?\1', f'data-style="{sc_ov["style"]}"', open_tag, count=1)
            else:
                open_tag = open_tag[:-1] + f' data-style="{sc_ov["style"]}">'

        if "data-vfx=" not in open_tag.lower():
            recipe = sc_ov.get("vfx") or select_vfx_recipe(inner, tier=tier_norm)
            open_tag = open_tag[:-1] + f' data-vfx="{recipe}">'

        if "data-transition=" not in open_tag.lower():
            trans = sc_ov.get("transition") or select_transition_for_scene(inner, scene_idx, tier=tier_norm)
            if trans and trans != "none":
                open_tag = open_tag[:-1] + f' data-transition="{trans}">'

        return open_tag + inner + close_tag

    from engine.widgets_kit import expand_motion_widgets
    html = expand_motion_widgets(html)
    out = re.sub(r"(<section\b[^>]*>)([\s\S]*?)(</section>)", _enhance_section, html, flags=re.I)

    if 'name="motion:vfx_tier"' not in out and "</head>" in out:
        out = out.replace("</head>", f'  <meta name="motion:vfx_tier" content="{tier_norm}">\n</head>', 1)

    vfx_dir = ROOT / "assets" / "vfx"
    css_parts = []
    js_parts = []

    for css_name in ("depth_light.css", "transitions.css", "word_sync.css"):
        cp = vfx_dir / css_name
        if cp.is_file():
            css_parts.append(cp.read_text(encoding="utf-8"))

    if (vfx_dir / "layout_guard.js").is_file():
        js_parts.append((vfx_dir / "layout_guard.js").read_text(encoding="utf-8"))

    if tier_norm != "off":
        for js_name in (
            "vfx_core.js",
            "depth_light.js",
            "particles_trails.js",
            "motion_dna_runtime.js",
            "transitions.js",
            "charts_engine.js",
            "word_sync.js",
            "virtual_camera.js",
        ):
            jp = vfx_dir / js_name
            if jp.is_file():
                js_parts.append(jp.read_text(encoding="utf-8"))

    if css_parts and 'id="ms-vfx-css"' not in out:
        style_tag = '<style id="ms-vfx-css">\n' + "\n".join(css_parts) + "\n</style>\n"
        out = out.replace("</head>", style_tag + "</head>", 1) if "</head>" in out else style_tag + out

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
