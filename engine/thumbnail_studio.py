#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/thumbnail_studio.py
==========================
High-CTR Programmatic Thumbnail Studio (EP100 + EP102):
  * Generates 3 distinct A/B thumbnail HTML templates (v1_bold_stat, v2_split_contrast, v3_editorial_hook).
  * Renders HTML templates to high-contrast PNGs via Playwright Chromium when available.
  * Optionally sends rendered PNGs directly to Telegram (clean skip if secrets missing).
"""
import argparse
import html as html_lib
import json
import os
import urllib.request
import uuid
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


def render_ab_thumbnails_png(html_files: list[Path], aspect: str = "16:9") -> list[Path]:
    """Render HTML thumbnails to PNG via Playwright Chromium; skips cleanly if Playwright unavailable."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return []

    w, h = (1280, 720) if aspect == "16:9" else (1080, 1920)
    rendered = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": w, "height": h})
        for hf in html_files:
            hp = Path(hf).resolve()
            out_png = hp.with_suffix(".png")
            page.goto(hp.as_uri(), wait_until="load")
            page.screenshot(path=str(out_png), type="png")
            rendered.append(out_png)
        browser.close()
    return rendered


def send_thumbnails_telegram(png_files: list[Path], caption_prefix: str = "A/B Thumbnail") -> list[dict]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not (token and chat_id):
        return [{"status": "skipped", "reason": "missing_telegram_secrets"}]

    results = []
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    for idx, img in enumerate(png_files, 1):
        p = Path(img)
        if not p.is_file():
            continue
        boundary = f"----MSThumb{uuid.uuid4().hex}"
        body = bytearray()
        for name, val in (("chat_id", chat_id), ("caption", f"{caption_prefix} #{idx}: {p.stem}")):
            body.extend(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode("utf-8"))
        body.extend(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{p.name}\"\r\nContent-Type: image/png\r\n\r\n".encode("utf-8")
        )
        body.extend(p.read_bytes())
        body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))

        req = urllib.request.Request(url, data=bytes(body), headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            results.append({"file": p.name, "status": "sent", "response": json.loads(resp.read().decode("utf-8"))})
    return results


def main():
    ap = argparse.ArgumentParser(description="Generate & optionally render/send A/B High-CTR thumbnails")
    ap.add_argument("--headline", required=True)
    ap.add_argument("--stat", required=True)
    ap.add_argument("--badge", default="SIMLOGIC")
    ap.add_argument("--lang", choices=["en", "ar"], default="en")
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9")
    ap.add_argument("--render-png", action="store_true")
    ap.add_argument("--telegram", action="store_true")
    args = ap.parse_args()

    htmls = generate_ab_thumbnails(args.headline, args.stat, badge=args.badge, lang=args.lang, aspect=args.aspect)
    print(f"[thumbnail_studio] Generated {len(htmls)} HTML variants")
    if args.render_png:
        pngs = render_ab_thumbnails_png(htmls, aspect=args.aspect)
        print(f"[thumbnail_studio] Rendered {len(pngs)} PNG thumbnails")
        if args.telegram and pngs:
            print(send_thumbnails_telegram(pngs, caption_prefix=args.badge))


if __name__ == "__main__":
    main()
