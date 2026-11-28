#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pluggable publisher router (Telegram, GitHub Release, and future YouTube/Facebook APIs)."""
from pathlib import Path


def publish(channel: dict, video_path: Path, thumb_path: Path, meta: dict, reply_to: str = "") -> dict:
    import os as _os
    if _os.environ.get("AUTO_SILENCE_CUT") == "1":
        import subprocess as _sp, sys as _sys
        from pathlib import Path as _Path
        try:
            _mp4 = _Path(video_path)
            if _mp4.is_file():
                _cut = _mp4.with_name(f"{_mp4.stem}_cut{_mp4.suffix}")
                _root = _Path(__file__).resolve().parent.parent
                _sp.run(
                    [_sys.executable, str(_root / "engine" / "silence_cutter.py"), str(_mp4),
                     "-o", str(_cut), "--silence-db", "auto", "--speed", "1.04"],
                    check=True,
                )
                if _cut.is_file() and _cut.stat().st_size > 50000:
                    _cut.replace(_mp4)
                    print(f"[auto_cut] Trimmed silence pauses -> {_mp4}", flush=True)
        except Exception as _ce:
            print(f"[auto_cut] Skipped ({_ce}); keeping original render.", flush=True)
    mode = (channel.get("delivery") or "release").strip().lower()
    if mode == "telegram":
        from publishers.telegram_pub import deliver_telegram
        return deliver_telegram(channel, video_path, thumb_path, meta, reply_to=reply_to)
    from publishers.release_pub import deliver_release
    return deliver_release(channel, video_path, thumb_path, meta)


def dispatch_multi_platform(ch: dict, video_path, title: str = "", caption: str = "", tags: list | None = None) -> list:
    """EP100 Multi-Channel & Multi-Page publisher dispatcher + Phone Movies auto-router."""
    from pathlib import Path
    results = []
    mp4 = Path(video_path)
    plat = str(ch.get("platform", "")).lower()

    # 1) Route local copy into /storage/emulated/0/Movies/<Platform>/ when running on Android
    try:
        if Path("/storage/emulated/0").is_dir() and mp4.is_file():
            from engine.storage_router import route_video_file
            saved = route_video_file(mp4, ch.get("id") or plat, copy_mode=True)
            results.append({"platform": "local_movies", "status": "saved", "path": str(saved)})
    except Exception as exc:
        results.append({"platform": "local_movies", "status": "warn", "reason": str(exc)})

    # 2) Dispatch to target platform API if enabled & secrets exist
    try:
        if plat == "youtube":
            from publishers.youtube_pub import publish_youtube
            results.append(publish_youtube(ch, mp4, title=title, description=caption, tags=tags))
        elif plat == "facebook":
            from publishers.facebook_pub import publish_facebook_reel
            results.append(publish_facebook_reel(ch, mp4, caption=caption or title))
    except Exception as exc:
        results.append({"platform": plat or "unknown", "status": "error", "reason": str(exc)})

    return results
