#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import html as html_lib, re

NARRATIVE_CURVE = ["hook", "context", "proof", "contrast", "climax", "cta"]

def estimate_duration_sec(text: str, lang: str = "en") -> float:
    words = [w for w in re.split(r"\s+", (text or "").strip()) if w]
    return round(max(2.2, min(9.5, len(words) / (2.1 if lang == "ar" else 2.5) + 0.5)), 2)

def compress_hook_headline(text: str, max_words: int = 6) -> str:
    return " ".join([w for w in re.split(r"\s+", (text or "").strip()) if w][:max_words])

def build_structured_storyboard(sentences: list[str], title: str = "", lang: str = "en", template: str = "auto") -> dict:
    clean = [s.strip() for s in sentences if s and s.strip()] or ([title] if title else [])
    scenes = []
    for idx, sent in enumerate(clean):
        role = "hook" if idx == 0 else ("cta" if idx == len(clean) - 1 and len(clean) > 2 else NARRATIVE_CURVE[min(idx, len(NARRATIVE_CURVE) - 2)])
        dur = 2.8 if role == "hook" else estimate_duration_sec(sent, lang=lang)
        m = re.search(r"([\$€£]?\d[\d,\.]*[%kKmMbB\+]*)", sent)
        stat = m.group(1) if m else ""
        scenes.append({
            "scene_index": idx + 1, "role": role, "is_hook": role == "hook", "duration_sec": dur,
            "narration": sent, "headline": compress_hook_headline(sent, 6 if role == "hook" else 9),
            "focal_stat": stat, "style": "vibrant-pop" if role == "hook" else ("data-dashboard" if stat else "auto"),
            "template": template,
        })
    return {"title": title or (clean[0] if clean else "Episode"), "lang": lang, "dir": "rtl" if lang == "ar" else "ltr",
            "total_duration_sec": round(sum(s["duration_sec"] for s in scenes), 2), "scenes": scenes}

def render_storyboard_to_html(storyboard: dict) -> str:
    lang, direction = storyboard.get("lang", "en"), storyboard.get("dir", "ltr")
    sections = []
    for sc in storyboard.get("scenes", []):
        role_attr = ' data-role="hook"' if sc.get("is_hook") else f' data-role="{sc.get("role", "context")}"'
        head, say, stat = html_lib.escape(sc.get("headline", "")), html_lib.escape(sc.get("narration", "")), html_lib.escape(sc.get("focal_stat", ""))
        stat_html = f'<div class="card" style="padding:28px;text-align:center;"><div style="font-size:96px;font-weight:900;color:var(--ms-accent,#FF5A36);" data-extrude="3d">{stat}</div></div>' if stat else ""
        sections.append(f'<section class="scene" data-style="{sc.get("style","auto")}"{role_attr} data-dur="{sc.get("duration_sec",3.5)}"><div class="card" style="padding:36px;"><h1 class="card-title" data-extrude="3d" data-say="{say}">{head}</h1><p class="card-desc" data-say="{say}">{say}</p></div>{stat_html}</section>')
    return f'<!DOCTYPE html>\n<html lang="{lang}" dir="{direction}"><head><meta charset="UTF-8"><title>{html_lib.escape(storyboard.get("title",""))}</title></head><body>\n' + "\n".join(sections) + "\n</body></html>\n"
