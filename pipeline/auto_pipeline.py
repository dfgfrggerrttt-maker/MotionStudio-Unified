#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline/auto_pipeline.py
=========================
Unified multi-channel AI HTML -> MP4 + standalone thumbnail.jpg pipeline.
Supports any channel defined in channels/<channel_id>.json (e.g. yt_ai_ar, fb_gold_en).
"""
import argparse
import hashlib
import html as html_lib
import json
import os
import random
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.visual_director import build_visual_directive, pick_channel_theme
from publishers.base import publish

WORK_DIR = ROOT / "work"
EMOJI_DIR = ROOT / "assets" / "emoji"
CHANNELS_DIR = ROOT / "channels"


def log(msg: str):
    print(f"[UNIFIED-PIPELINE] {msg}", flush=True)


def load_channel(channel_id: str) -> dict:
    p = CHANNELS_DIR / f"{channel_id}.json"
    if not p.is_file():
        raise FileNotFoundError(f"Unknown channel '{channel_id}'. Expected: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def topic_hash(text: str) -> str:
    return hashlib.sha256(re.sub(r"\s+", " ", text.strip().lower()).encode("utf-8")).hexdigest()[:16]


def load_history(path: Path) -> list:
    if not path.is_file():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_history(path: Path, history: list):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def available_emojis() -> list:
    if EMOJI_DIR.is_dir():
        return sorted(p.stem for p in EMOJI_DIR.glob("*.png"))
    return ["sparkles", "fire", "bulb", "rocket", "gem", "chart"]


def sanitize_emoji_paths(html: str) -> str:
    valid = set(available_emojis())
    def _fix(m):
        q, name = m.group(1), m.group(2).strip().lower()
        if name not in valid:
            name = "sparkles" if "sparkles" in valid else next(iter(valid), "sparkles")
        return f"src={q}../assets/emoji/{name}.png{q}"
    return re.sub(r"src=([\"'])(?:\.\./|\./|/)?assets/emoji/([a-zA-Z0-9_-]+)\.png\1", _fix, html)


def fetch_rss(feeds: list) -> list:
    items = []
    for url in feeds:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            root = ET.fromstring(r.content)
            for item in root.findall(".//item")[:10]:
                title = (item.findtext("title") or "").strip()
                desc = BeautifulSoup(item.findtext("description") or "", "html.parser").get_text(" ", strip=True)[:350]
                if title:
                    items.append({"topic": title, "context": desc, "source": f"rss:{url}"})
        except Exception as e:
            log(f"RSS warning ({url}): {e}")
    return items


def pick_topic(channel: dict, history: list, manual_topic: str = "") -> dict:
    seen = {h.get("id") for h in history}
    if manual_topic.strip():
        return {"id": topic_hash(manual_topic), "topic": manual_topic.strip(), "context": "", "source": "manual"}

    tf = ROOT / channel.get("topics_file", "")
    if tf.is_file():
        for line in tf.read_text(encoding="utf-8").splitlines():
            clean = line.strip()
            if not clean or clean.startswith("#"):
                continue
            tid = topic_hash(clean)
            if tid not in seen:
                return {"id": tid, "topic": clean, "context": "", "source": tf.name}

    for cand in fetch_rss(channel.get("rss_feeds") or []):
        tid = topic_hash(cand["topic"])
        if tid not in seen:
            cand["id"] = tid
            return cand

    raise RuntimeError(f"No fresh topic found for channel '{channel['id']}'. Pass --topic or add lines to {tf}.")


def discover_gemini_models(api_key: str, preferred: str) -> list:
    try:
        r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=20)
        r.raise_for_status()
        models = r.json().get("models", [])
    except Exception:
        return [(preferred, 16384)]
    excluded = ("embedding", "aqa", "imagen", "veo", "tts", "audio", "image", "robotics", "vision")
    scored = []
    for m in models:
        if "generateContent" not in (m.get("supportedGenerationMethods") or []):
            continue
        name = (m.get("name") or "").replace("models/", "").strip()
        low = name.lower()
        if not low.startswith("gemini") or any(b in low for b in excluded):
            continue
        ver_m = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
        ver = float(ver_m.group(1)) if ver_m else 0.0
        scored.append(((1 if "flash" in low else 0, 1 if "preview" not in low else 0, ver), name, int(m.get("outputTokenLimit") or 8192)))
    scored.sort(key=lambda x: x[0], reverse=True)
    out = [(preferred, 16384)] if preferred and any(n == preferred for _, n, _ in scored) else []
    out += [(n, lim) for _, n, lim in scored if n != preferred]
    return out[:5]


def call_ai(system_prompt: str, user_prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    gh_token = os.getenv("GITHUB_TOKEN", "").strip()
    errors = []

    if api_key:
        pref = os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip()
        for model, out_lim in discover_gemini_models(api_key, pref):
            try:
                log(f"Trying Gemini model: {model}")
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                    json={
                        "system_instruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"parts": [{"text": user_prompt}]}],
                        "generationConfig": {"temperature": 0.76, "maxOutputTokens": min(16384, out_lim)},
                    },
                    timeout=85,
                )
                if r.status_code in (400, 404, 429, 503):
                    errors.append(f"{model}: HTTP {r.status_code}")
                    continue
                r.raise_for_status()
                parts = r.json()["candidates"][0]["content"].get("parts", [])
                text = "\n".join(p.get("text", "") for p in parts if not p.get("thought") and "text" in p).strip()
                if text:
                    return text
            except Exception as e:
                errors.append(f"{model}: {e}")

    if gh_token:
        try:
            model = os.getenv("GITHUB_MODEL", "openai/gpt-4o-mini").strip()
            log(f"Falling back to GitHub Models: {model}")
            r = requests.post(
                "https://models.github.ai/inference/chat/completions",
                headers={"Authorization": f"Bearer {gh_token}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                    "temperature": 0.76, "max_tokens": 16000,
                },
                timeout=90,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            errors.append(f"GitHub Models: {e}")

    raise RuntimeError("All AI providers failed: " + " | ".join(errors))


def extract_meta_and_html(raw: str, channel: dict, fallback_title: str) -> tuple:
    cleaned = re.sub(r"^```(?:html)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    meta = {
        "title": fallback_title,
        "caption": channel.get("default_subtitle", fallback_title),
        "hashtags": channel.get("default_hashtags", ""),
    }
    m = re.search(r"<!--\s*META:\s*(\{.*?\})\s*-->", cleaned, flags=re.DOTALL)
    if m:
        try:
            meta.update({k: v for k, v in json.loads(m.group(1)).items() if v})
        except Exception:
            pass
    s = re.search(r"<!DOCTYPE\s+html|<html", cleaned, flags=re.IGNORECASE)
    e = re.search(r"</html>", cleaned, flags=re.IGNORECASE)
    html = cleaned[s.start(): e.end()] if (s and e) else (cleaned[s.start():] if s else cleaned)
    return meta, sanitize_emoji_paths(html.strip())


def inject_meta(html: str, channel: dict, meta: dict) -> str:
    title = html_lib.escape((meta.get("title") or "").strip()[:90], quote=True)
    badge = html_lib.escape(channel.get("default_badge", ""), quote=True)
    sub = html_lib.escape(((meta.get("caption") or "").splitlines()[0] if meta.get("caption") else channel.get("default_subtitle", ""))[:90], quote=True)
    tags = (
        f'\n<meta name="motion:cover" content="false">\n'
        f'<meta name="motion:dir" content="{channel.get("dir", "rtl")}">\n'
        f'<meta name="motion:title" content="{title}">\n'
        f'<meta name="motion:badge" content="{badge}">\n'
        f'<meta name="motion:subtitle" content="{sub}">\n'
    )
    if re.search(r"</head>", html, flags=re.IGNORECASE):
        return re.sub(r"</head>", tags + "</head>", html, count=1, flags=re.IGNORECASE)
    return tags + html


def validate_html(html: str, theme: dict) -> list:
    errors = []
    soup = BeautifulSoup(html, "html.parser")
    if not soup.find("body"):
        errors.append("Missing <body>.")
    scenes = soup.select(".scene, [data-scene]")
    if len(scenes) < 4:
        errors.append(f"Expected >= 4 scenes, got {len(scenes)}.")
    layouts = []
    for idx, sc in enumerate(scenes, 1):
        lay = (sc.get("data-layout") or "").strip().lower()
        if lay:
            layouts.append(lay)
        beats = sc.select("[data-say]")
        if len(beats) < 2:
            errors.append(f"Scene #{idx} has < 2 [data-say] beats; add 3-5 short beats.")
        for st in sc.select("svg text"):
            if re.search(r"[\u0600-\u06FF]", st.get_text() or ""):
                errors.append(f"Scene #{idx}: Arabic <text> inside <svg> is forbidden.")
                break
    for k in range(1, len(layouts)):
        if layouts[k] == layouts[k - 1]:
            errors.append(f"Scenes #{k} and #{k+1} repeat layout '{layouts[k]}'.")
            break
    css = "\n".join(s.get_text() for s in soup.find_all("style"))
    if re.search(r"\.scene\s*\{[^}]*(display\s*:\s*none|justify-content\s*:\s*space-between)", css, re.I | re.S):
        errors.append("Forbidden display:none or justify-content:space-between on .scene.")
    if re.search(r"\binfinite\b", css, re.I):
        errors.append("Remove all CSS 'infinite' animations.")
    if theme["bg"].lower() not in css.lower() and theme["accent"].lower() not in css.lower():
        errors.append(f"Theme '{theme['id']}' hex tokens (--bg {theme['bg']} / --accent {theme['accent']}) missing.")
    return errors


def build_format_hint(topic: str, channel: dict) -> str:
    if not channel.get("formats_enabled"):
        return f"Channel Style: {channel['name']} ({channel['lang'].upper()}). Engaging hook -> visual proof -> punchy takeaway -> viewer question."
    seed = random.randint(1000, 999999)
    if "[قبل وبعد]" in topic:
        return f"FORMAT: BEFORE/AFTER AI SHOWCASE (<=55s). Show exact prompt in monospace box + Pollinations image seed={seed}."
    if "[تحدي برومبت]" in topic:
        return f"FORMAT: PROMPT CHALLENGE (<=55s). Hook question -> prompt card -> visual result (seed={seed}) -> breakdown."
    if "[مقارنة VS]" in topic:
        return "FORMAT: AI TOOL VS TOOL BATTLE (<=55s). Use clean-split layout comparing speed, quality, price, and winner."
    return "FORMAT: MODERN AI TOOLS & UPDATES EXPLAINER (<=55s, 5-6 scenes)."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, help="Channel ID from channels/<id>.json")
    ap.add_argument("--topic", default="", help="Optional manual topic")
    ap.add_argument("--theme", default="auto", help="Optional theme ID or 'auto'")
    ap.add_argument("--no-tts", action="store_true", help="Test mode without TTS")
    ap.add_argument("--skip-publish", action="store_true", help="Do not send to Telegram/Release")
    args = ap.parse_args()

    channel = load_channel(args.channel)
    hist_path = ROOT / channel["history_file"]
    history = load_history(hist_path)

    topic_item = pick_topic(channel, history, args.topic)
    theme = pick_channel_theme(channel, history, args.theme)
    log(f"Channel={channel['id']} | Topic={topic_item['topic']} | Theme={theme['id']}")

    contract_file = ROOT / "pipeline" / "contracts" / ("ar_contract.txt" if channel["lang"] == "ar" else "en_contract.txt")
    system_prompt = contract_file.read_text(encoding="utf-8")
    directive = build_visual_directive(channel, theme, available_emojis())
    fmt_hint = build_format_hint(topic_item["topic"], channel)
    base_prompt = (
        f"Topic: {topic_item['topic']}\nContext: {topic_item.get('context', '')}\n\n"
        f"{fmt_hint}\n{directive}\n"
        "Generate complete self-contained HTML obeying every rule above."
    )

    user_prompt, meta, html = base_prompt, None, None
    last_errs = []
    for attempt in range(1, 4):
        log(f"AI HTML generation attempt {attempt}/3...")
        raw = call_ai(system_prompt, user_prompt)
        meta, html = extract_meta_and_html(raw, channel, topic_item["topic"])
        errs = validate_html(html, theme)
        if not errs:
            log("HTML passed all visual & engine validations.")
            break
        last_errs = errs
        log(f"Validation failed: {errs}")
        user_prompt = base_prompt + "\n\nFix ALL validation errors:\n- " + "\n- ".join(errs)
    else:
        raise RuntimeError(f"HTML validation failed after 3 attempts: {last_errs}")

    html = inject_meta(html, channel, meta)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    html_path = WORK_DIR / f"{channel['id']}_scene.html"
    mp4_path = WORK_DIR / f"{channel['id']}_output.mp4"
    thumb_path = WORK_DIR / "thumbnail.jpg"
    html_path.write_text(html, encoding="utf-8")

    cmd = [
        sys.executable, str(ROOT / "engine" / "html_motion_engineT.py"),
        str(html_path), "-o", str(mp4_path),
        "--no-cover", "--thumb-out", str(thumb_path),
        "--design", channel["size"], "--size", channel["size"],
        "--fps", str(channel["fps"]),
        "--voice", channel["fallback_tts"], "--en-voice", channel["fallback_tts"],
        "--speaker-wav", str(ROOT / channel["voice_wav"]),
        "--xtts-speed", str(channel["xtts_speed"]),
        f"--rate={channel['rate']}", "--hold", str(channel["hold"]),
        "--crf", str(channel["crf"]),
    ]
    if args.no_tts:
        cmd.append("--no-tts")

    env = {**os.environ, "XTTS_LANG": channel["lang"], "USE_PLAYWRIGHT_CHROMIUM": "1"}
    res = subprocess.run(cmd, cwd=str(ROOT), env=env)
    if res.returncode not in (0, 2) or not mp4_path.is_file():
        raise RuntimeError(f"Engine failed with code {res.returncode}")

    if not args.skip_publish:
        pub_res = publish(channel, mp4_path, thumb_path, meta)
        log(f"Publish result: {pub_res}")

    history.append({
        "id": topic_item["id"], "topic": topic_item["topic"], "title": meta["title"],
        "source": topic_item["source"], "theme": theme["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    save_history(hist_path, history)
    log("Pipeline completed cleanly.")


if __name__ == "__main__":
    main()
