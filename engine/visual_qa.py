#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import re

def _rgb(h):
    h = (h or "#FFFFFF").strip().lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) if len(h) == 6 else (255, 255, 255)

def _lum(rgb):
    v = [(c / 255.0) / 12.92 if c / 255.0 <= 0.03928 else ((c / 255.0 + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]

def wcag_contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _lum(_rgb(fg)), _lum(_rgb(bg))
    return round((max(l1, l2) + 0.05) / (min(l1, l2) + 0.05), 2)

def audit_html_visual_quality(html: str) -> dict:
    issues = []
    scenes = re.findall(r"<section\b[^>]*>[\s\S]*?</section>", html, flags=re.I)
    if not scenes: issues.append("no_scenes_found")
    if re.search(r"<ms-(?:phone|chat|vs-meter|poll|iso-bars|exploded|globe)\b", html, flags=re.I):
        issues.append("unexpanded_ms_widget_tags")
    for idx, sc in enumerate(scenes, 1):
        if len(re.sub(r"<[^>]+>", " ", sc).strip()) < 3:
            issues.append(f"scene_{idx}_empty_text")
    return {"passed": len(issues) == 0, "scene_count": len(scenes), "issues": issues}
