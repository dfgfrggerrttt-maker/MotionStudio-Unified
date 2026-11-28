#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/thumbnail_studio.py
==========================
High-CTR Programmatic Thumbnail Studio.
Generates 3 distinct A/B thumbnail HTML templates (v1_bold_stat, v2_split_contrast, v3_editorial_hook)
using Style System 30 bright palettes + 3D extruded headline + focal number.
Supports both Arabic (RTL) and English (LTR), 9:16 and 16:9.
"""
import html as html_lib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def generate_ab_thumbnails(
    headline: str,
    focal_stat: str,
    badge: str = "SIMLOGIC",
    lang: str = "en",
    aspect: str = "16:9",
    out_dir: Path | None = None,
) -> list[Path]:
    w, h = (1280, 720) if aspect == "16:9" else (1080, 1920)
    direction = "rtl" if lang == "ar" else "ltr"
    font = "'Alexandria', 'Noto Naskh Arabic', sans-serif" if lang == "ar" else "'Inter', system-ui, sans-serif"
    safe_head = html_lib.escape(headline)
    safe_stat = html_lib.escape(focal_stat)
    safe_badge = html_lib.escape(badge)

    variants = [
        ("v1_bold_stat", "#FFF8E7", "#FF5A36", "#161925", "#FFFFFF"),
        ("v2_split_contrast", "#E0F2FE", "#2563EB", "#0F172A", "#FEF08A"),
        ("v3_editorial_hook", "#FFFDF8", "#C2410C", "#18181B", "#FDE68A"),
    ]

    dest = Path(out_dir) if out_dir else (ROOT / "work" / "thumbnails_ab")
    dest.mkdir(parents=True, exist_ok=True)
    files = []

    for name, bg, accent, ink, card_bg in variants:
        doc = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="UTF-8">
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; padding: 0; width: {w}px; height: {h}px;
      background: {bg}; color: {ink}; font-family: {font};
      display: flex; flex-direction: column; justify-content: center;
      padding: 64px; overflow: hidden;
    }}
    .badge {{
      display: inline-block; align-self: flex-start;
      padding: 12px 26px; border-radius: 999px;
      background: {accent}; color: #FFFFFF;
      font-size: 30px; font-weight: 900; letter-spacing: 2px;
      margin-bottom: 24px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: {'1.2fr 0.8fr' if aspect == '16:9' else '1fr'};
      gap: 32px; align-items: center;
    }}
    h1 {{
      margin: 0; font-size: {'86px' if aspect == '16:9' else '102px'};
      line-height: 1.05; font-weight: 900;
      text-shadow: 0 4px 0 rgba(0,0,0,0.16), 0 12px 28px rgba(0,0,0,0.12);
    }}
    .stat-card {{
      background: {card_bg}; border: 6px solid {ink};
      border-radius: 32px; padding: 36px; text-align: center;
      box-shadow: 14px 14px 0 {ink};
    }}
    .stat-num {{
      font-size: {'132px' if aspect == '16:9' else '168px'};
      font-weight: 900; line-height: 0.95; color: {accent};
    }}
  </style>
</head>
<body>
  <div class="badge">{safe_badge}</div>
  <div class="grid">
    <h1>{safe_head}</h1>
    <div class="stat-card"><div class="stat-num">{safe_stat}</div></div>
  </div>
</body>
</html>
"""
        fp = dest / f"thumb_{name}.html"
        fp.write_text(doc, encoding="utf-8")
        files.append(fp)
    return files
