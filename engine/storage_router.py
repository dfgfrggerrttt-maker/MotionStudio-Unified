#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/storage_router.py
========================
Mandatory phone video storage router.
Saves every video cleanly under:
  /storage/emulated/0/Movies/Telegram/
  /storage/emulated/0/Movies/Facebook_Page/
  /storage/emulated/0/Movies/YouTube_Channel/
Automatically determines the folder from channel config or platform name.
"""
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOVIES_ROOT = Path(os.environ.get("MOTIONSTUDIO_MOVIES_ROOT", "/storage/emulated/0/Movies"))

PLATFORM_TO_FOLDER = {
    "telegram": "Telegram",
    "tg": "Telegram",
    "facebook": "Facebook_Page",
    "fb": "Facebook_Page",
    "facebook_page": "Facebook_Page",
    "youtube": "YouTube_Channel",
    "yt": "YouTube_Channel",
    "youtube_channel": "YouTube_Channel",
}


def ensure_platform_dirs(base: Path | None = None) -> dict:
    root = Path(base) if base else MOVIES_ROOT
    dirs = {}
    for key, folder in (("telegram", "Telegram"), ("facebook", "Facebook_Page"), ("youtube", "YouTube_Channel")):
        d = root / folder
        d.mkdir(parents=True, exist_ok=True)
        dirs[key] = d
    return dirs


def detect_platform(channel_or_platform: str, repo_root: Path | None = None) -> str:
    raw = (channel_or_platform or "").strip().lower()
    if raw in PLATFORM_TO_FOLDER:
        if raw in ("tg", "telegram"):
            return "telegram"
        if raw in ("fb", "facebook", "facebook_page"):
            return "facebook"
        return "youtube"

    r = Path(repo_root) if repo_root else ROOT
    ch_file = r / "channels" / f"{channel_or_platform}.json"
    if ch_file.is_file():
        try:
            data = json.loads(ch_file.read_text(encoding="utf-8"))
            plat = str(data.get("platform", "")).strip().lower()
            if plat in PLATFORM_TO_FOLDER:
                return detect_platform(plat, r)
            folder = str(data.get("storage_folder", "")).strip().lower()
            if folder in PLATFORM_TO_FOLDER:
                return detect_platform(folder, r)
        except Exception:
            pass

    if raw.startswith("fb_") or "facebook" in raw or "reel" in raw:
        return "facebook"
    if raw.startswith("tg_") or "telegram" in raw:
        return "telegram"
    return "youtube"


def resolve_movies_dir(channel_or_platform: str, base: Path | None = None, repo_root: Path | None = None) -> Path:
    root = Path(base) if base else MOVIES_ROOT
    plat = detect_platform(channel_or_platform, repo_root=repo_root)
    folder = PLATFORM_TO_FOLDER[plat]
    target = root / folder
    target.mkdir(parents=True, exist_ok=True)
    return target


def route_video_file(src_path: Path, channel_or_platform: str, copy_mode: bool = True, base: Path | None = None) -> Path:
    src = Path(src_path)
    if not src.is_file():
        raise FileNotFoundError(f"Video file not found: {src}")
    dest_dir = resolve_movies_dir(channel_or_platform, base=base)
    dest = dest_dir / src.name
    if src.resolve() == dest.resolve():
        return dest
    if copy_mode:
        shutil.copy2(src, dest)
    else:
        shutil.move(str(src), str(dest))
    return dest
