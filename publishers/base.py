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
