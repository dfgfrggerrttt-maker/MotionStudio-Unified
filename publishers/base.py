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

# === EP101_MULTI_PLATFORM_DISPATCH ===
def dispatch_multi_platform(ch: dict, video_path, title: str = "", caption: str = "", tags: list | None = None) -> list:
    """Normalized Multi-Channel & Multi-Page publisher dispatcher + Phone Movies auto-router."""
    from pathlib import Path
    from engine.storage_router import detect_platform, route_video_file

    results = []
    mp4 = Path(video_path)
    ch_id = str(ch.get("id") or "")
    raw_plat = str(ch.get("platform") or ch_id)
    plat = detect_platform(raw_plat)
    if ch_id and plat == "youtube" and ("fb" in ch_id.lower() or "facebook" in raw_plat.lower()):
        plat = "facebook"

    # 1) Route local copy into /storage/emulated/0/Movies/<Platform>/ on Android
    try:
        if Path("/storage/emulated/0").is_dir() and mp4.is_file():
            saved = route_video_file(mp4, ch_id or plat, copy_mode=True)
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
        else:
            results.append({"platform": plat, "status": "handled_by_primary"})
    except Exception as exc:
        results.append({"platform": plat, "status": "error", "reason": str(exc)})

    return results


if "publish" in globals() and not getattr(publish, "_ep101_wrapped", False):
    _ep101_orig_publish = publish

    def publish(*args, **kwargs):
        res = _ep101_orig_publish(*args, **kwargs)
        try:
            ch = args[0] if len(args) > 0 else (kwargs.get("ch") or kwargs.get("channel"))
            vp = args[1] if len(args) > 1 else (kwargs.get("video_path") or kwargs.get("mp4"))
            if isinstance(ch, dict) and vp:
                title = kwargs.get("title", "") or (args[2] if len(args) > 2 and isinstance(args[2], str) else "")
                caption = kwargs.get("caption", "") or kwargs.get("description", "") or title
                tags = kwargs.get("tags")
                mp_res = dispatch_multi_platform(ch, vp, title=title, caption=caption, tags=tags)
                print(f"[multi_pub] {mp_res}", flush=True)
        except Exception as _mpe:
            print(f"[multi_pub] skipped ({_mpe})", flush=True)
        return res

    publish._ep101_wrapped = True
