#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
publishers/facebook_pub.py
==========================
Multi-page Facebook Reels Graph API publisher.
Reads page_id & page_access_token dynamically from channel['credentials_env']
so unlimited Facebook Pages can publish independently.
"""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH_VERSION = os.environ.get("FB_GRAPH_VERSION", "v20.0")


def _get_secret(ch: dict, key: str, fallback_env: str) -> str:
    env_name = (ch.get("credentials_env") or {}).get(key, fallback_env)
    return os.environ.get(env_name, "").strip() or os.environ.get(fallback_env, "").strip()


def publish_facebook_reel(ch: dict, video_path: Path, caption: str = "") -> dict:
    if not ch.get("auto_publish", False) and os.environ.get("FORCE_AUTO_PUBLISH") != "1":
        return {"platform": "facebook", "status": "skipped", "reason": "auto_publish_disabled"}

    page_id = _get_secret(ch, "facebook_page_id", "FB_PAGE_ID")
    page_token = _get_secret(ch, "facebook_page_token", "FB_PAGE_TOKEN")
    if not (page_id and page_token):
        return {"platform": "facebook", "status": "skipped", "reason": "missing_facebook_secrets"}

    mp4 = Path(video_path)
    if not mp4.is_file():
        return {"platform": "facebook", "status": "error", "reason": f"missing_file:{mp4}"}

    # Step 1: Initialize upload session
    start_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{page_id}/video_reels"
    start_data = urllib.parse.urlencode({"upload_phase": "start", "access_token": page_token}).encode("utf-8")
    with urllib.request.urlopen(urllib.request.Request(start_url, data=start_data, method="POST"), timeout=30) as r1:
        s1 = json.loads(r1.read().decode("utf-8"))
    video_id = s1["video_id"]
    upload_url = s1["upload_url"]

    # Step 2: Upload binary MP4
    raw = mp4.read_bytes()
    up_req = urllib.request.Request(
        upload_url,
        data=raw,
        headers={
            "Authorization": f"OAuth {page_token}",
            "offset": "0",
            "file_size": str(len(raw)),
        },
        method="POST",
    )
    with urllib.request.urlopen(up_req, timeout=300) as r2:
        _ = r2.read()

    # Step 3: Finish & publish Reel
    fin_data = urllib.parse.urlencode({
        "upload_phase": "finish",
        "video_id": video_id,
        "video_state": "PUBLISHED",
        "description": caption or mp4.stem,
        "access_token": page_token,
    }).encode("utf-8")
    with urllib.request.urlopen(urllib.request.Request(start_url, data=fin_data, method="POST"), timeout=60) as r3:
        s3 = json.loads(r3.read().decode("utf-8"))
    return {"platform": "facebook", "status": "published", "video_id": video_id, "response": s3}
