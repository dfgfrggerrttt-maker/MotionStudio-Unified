#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deliver rendered MP4 + standalone thumbnail.jpg to Telegram using GitHub Secrets."""
import os
import subprocess
from pathlib import Path
import requests


def ensure_telegram_size(video_path: Path, max_mb: float = 47.0) -> Path:
    size_mb = video_path.stat().st_size / (1024 * 1024)
    if size_mb <= max_mb:
        return video_path
    out = video_path.with_name(video_path.stem + "_tg.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(video_path),
            "-c:v", "libx264", "-crf", "26", "-preset", "fast",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out),
        ],
        check=True,
    )
    return out


def make_small_thumb(src: Path, dst: Path) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(src),
            "-vf", "scale='min(320,iw)':'min(320,ih)':force_original_aspect_ratio=decrease",
            "-q:v", "4", str(dst),
        ],
        check=True,
    )
    return dst if dst.exists() and dst.stat().st_size > 500 else None


def deliver_telegram(channel: dict, video_path: Path, thumb_path: Path, meta: dict, reply_to: str = "") -> dict:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID in environment/secrets.")

    final_mp4 = ensure_telegram_size(video_path)
    title = meta.get("title") or video_path.stem
    caption = f"🎬 [{channel['id']}] {title}\n\n{meta.get('caption', '')}\n\n{meta.get('hashtags', '')}".strip()[:1000]
    w, h = channel.get("size", "1080x1920").lower().split("x")

    small_thumb = None
    if thumb_path and thumb_path.is_file():
        small_thumb = make_small_thumb(thumb_path, video_path.with_name("tg_thumb_320.jpg"))

    base_url = f"https://api.telegram.org/bot{token}"
    data = {"chat_id": chat_id, "caption": caption, "supports_streaming": "true", "width": w, "height": h}
    if reply_to and str(reply_to).isdigit():
        data["reply_to_message_id"] = str(reply_to)

    with final_mp4.open("rb") as vf:
        files = {"video": (final_mp4.name, vf, "video/mp4")}
        tf = small_thumb.open("rb") if small_thumb else None
        try:
            if tf:
                files["thumbnail"] = ("thumb.jpg", tf, "image/jpeg")
            r = requests.post(f"{base_url}/sendVideo", data=data, files=files, timeout=300)
            r.raise_for_status()
            if not r.json().get("ok"):
                raise RuntimeError(f"Telegram sendVideo failed: {r.text[:300]}")
        finally:
            if tf:
                tf.close()

    # Also send the full high-resolution standalone thumbnail.jpg as a ready photo/document
    if thumb_path and thumb_path.is_file():
        with thumb_path.open("rb") as pf:
            p_data = {"chat_id": chat_id, "caption": f"🖼️ الصورة المصغّرة عالية الدقة: {title}"[:1000]}
            if reply_to and str(reply_to).isdigit():
                p_data["reply_to_message_id"] = str(reply_to)
            requests.post(f"{base_url}/sendDocument", data=p_data, files={"document": ("thumbnail.jpg", pf, "image/jpeg")}, timeout=120)

    return {"status": "sent_telegram", "video": str(final_mp4), "thumbnail": str(thumb_path) if thumb_path else ""}
