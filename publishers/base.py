#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pluggable publisher router (Telegram, GitHub Release, and future YouTube/Facebook APIs)."""
from pathlib import Path


def publish(channel: dict, video_path: Path, thumb_path: Path, meta: dict, reply_to: str = "") -> dict:
    mode = (channel.get("delivery") or "release").strip().lower()
    if mode == "telegram":
        from publishers.telegram_pub import deliver_telegram
        return deliver_telegram(channel, video_path, thumb_path, meta, reply_to=reply_to)
    from publishers.release_pub import deliver_release
    return deliver_release(channel, video_path, thumb_path, meta)
