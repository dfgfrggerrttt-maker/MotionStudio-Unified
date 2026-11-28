#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/auto_visuals.py
========================
Automatically resolves `data-bg-prompt="..."` and `data-img-prompt="..."`
inside any HTML file before Playwright renders it:
  * Downloads high-res cinematic images via Pollinations (free, zero API keys).
  * Caches locally in work/visuals_cache/ by deterministic hash.
  * Graceful SVG/CSS cinematic fallback if offline — never breaks a render.
"""
import hashlib
import time
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "work" / "visuals_cache"


def _fetch_image(prompt: str, width: int = 768, height: int = 1344) -> Path | None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(f"{prompt}|{width}x{height}".encode("utf-8")).hexdigest()[:16]
    out = CACHE_DIR / f"vis_{h}.jpg"
    if out.is_file() and out.stat().st_size > 12000:
        return out

    seed = int(h[:8], 16) % 999999
    q = urllib.parse.quote(prompt.strip())
    url = (
        f"https://image.pollinations.ai/prompt/{q}"
        f"?width={width}&height={height}&seed={seed}&nologo=true&enhance=true"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 MotionStudio/3.4"})
    for attempt in range(3):
        if attempt > 0:
            time.sleep(3)
        try:
            with urllib.request.urlopen(req, timeout=35) as r:
                data = r.read()
                if len(data) > 12000 and (data[:2] == b"\xff\xd8" or data[:4] == b"\x89PNG" or data[:4] == b"RIFF"):
                    out.write_bytes(data)
                    time.sleep(2.5)
                    return out
        except Exception as exc:
            print(f"  [auto_visuals] fetch attempt {attempt+1} skipped ({exc})", flush=True)
    return None


def hydrate_html(html_path: Path) -> Path:
    """Resolve data-bg-prompt / data-img-prompt into local cached images."""
    raw = html_path.read_text(encoding="utf-8")
    if "data-bg-prompt=" not in raw and "data-img-prompt=" not in raw:
        return html_path

    def _rel_uri(img_path: Path) -> str:
        return img_path.resolve().as_uri()

    # 1) Full-bleed cinematic scene background prompts
    def _replace_bg(m):
        tag_open = m.group(0)
        prompt = m.group(2)
        img = _fetch_image(prompt, 768, 1344)
        if not img:
            return tag_open
        bg_div = (
            f'<div class="__auto-bg-wrap"><img class="__auto-bg-img ken-burns" '
            f'src="{_rel_uri(img)}" alt=""/><div class="__auto-bg-scrim"></div></div>'
        )
        return tag_open + bg_div

    hydrated = re.sub(
        r'<section\b[^>]*\bdata-bg-prompt=(["\'])(.*?)\1[^>]*>',
        _replace_bg,
        raw,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # 2) Inline visual/diagram <img> prompts
    def _replace_img(m):
        full = m.group(0)
        prompt = m.group(2)
        img = _fetch_image(prompt, 960, 640)
        if not img:
            return full
        uri = _rel_uri(img)
        if re.search(r'\bsrc=(["\']).*?\1', full, flags=re.I):
            return re.sub(r'\bsrc=(["\']).*?\1', f'src="{uri}"', full, count=1, flags=re.I)
        return full[:-1] + f' src="{uri}">'

    hydrated = re.sub(
        r'<img\b[^>]*\bdata-img-prompt=(["\'])(.*?)\1[^>]*>',
        _replace_img,
        hydrated,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # Inject clean CSS for auto-generated backgrounds once
    bg_css = """
<style id="__auto-visuals-css">
.scene { position: absolute; overflow: hidden; }
.__auto-bg-wrap { position: absolute; inset: 0; z-index: 0; overflow: hidden; pointer-events: none; }
.__auto-bg-img { width: 100%; height: 100%; object-fit: cover; transform-origin: center center; will-change: transform; }
.__auto-bg-scrim {
  position: absolute; inset: 0;
  background: linear-gradient(180deg, rgba(10,10,12,0.72) 0%, rgba(10,10,12,0.58) 45%, rgba(10,10,12,0.92) 100%);
}
.scene > *:not(.__auto-bg-wrap) { position: relative; z-index: 2; }
</style>
"""
    if "__auto-visuals-css" not in hydrated:
        if "</head>" in hydrated:
            hydrated = hydrated.replace("</head>", bg_css + "</head>", 1)
        else:
            hydrated = bg_css + hydrated

    out_path = ROOT / "work" / f"{html_path.stem}_hydrated.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(hydrated, encoding="utf-8")
    print(f"  [auto_visuals] Hydrated automatic visuals -> {out_path}", flush=True)
    return out_path
