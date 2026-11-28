#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
publishers/youtube_pub.py
=========================
Multi-channel YouTube Data API v3 publisher (OAuth2 refresh token per channel).
Reads secret names dynamically from channel['credentials_env'] so unlimited
YouTube channels can publish independently without colliding.
Skips cleanly if auto_publish is disabled or secrets are not yet configured.
"""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path


def _get_secret(ch: dict, key: str, fallback_env: str) -> str:
    env_name = (ch.get("credentials_env") or {}).get(key, fallback_env)
    return os.environ.get(env_name, "").strip() or os.environ.get(fallback_env, "").strip()


def _refresh_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    payload = urllib.parse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))["access_token"]


def publish_youtube(ch: dict, video_path: Path, title: str = "", description: str = "", tags: list | None = None) -> dict:
    if not ch.get("auto_publish", False) and os.environ.get("FORCE_AUTO_PUBLISH") != "1":
        return {"platform": "youtube", "status": "skipped", "reason": "auto_publish_disabled"}

    cid = _get_secret(ch, "youtube_client_id", "YT_CLIENT_ID")
    csec = _get_secret(ch, "youtube_client_secret", "YT_CLIENT_SECRET")
    rtok = _get_secret(ch, "youtube_refresh_token", "YT_REFRESH_TOKEN")
    if not (cid and csec and rtok):
        return {"platform": "youtube", "status": "skipped", "reason": "missing_youtube_secrets"}

    mp4 = Path(video_path)
    if not mp4.is_file():
        return {"platform": "youtube", "status": "error", "reason": f"missing_file:{mp4}"}

    token = _refresh_access_token(cid, csec, rtok)
    meta = {
        "snippet": {
            "title": (title or mp4.stem)[:95],
            "description": description or "",
            "tags": tags or [],
            "categoryId": str(ch.get("youtube_category_id", "28")),
        },
        "status": {
            "privacyStatus": ch.get("youtube_privacy", "public"),
            "selfDeclaredMadeForKids": False,
        },
    }

    init_url = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
    init_req = urllib.request.Request(
        init_url,
        data=json.dumps(meta).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(mp4.stat().st_size),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    with urllib.request.urlopen(init_req, timeout=30) as init_resp:
        upload_url = init_resp.headers.get("Location")

    up_req = urllib.request.Request(
        upload_url,
        data=mp4.read_bytes(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"},
        method="PUT",
    )
    with urllib.request.urlopen(up_req, timeout=300) as up_resp:
        res = json.loads(up_resp.read().decode("utf-8"))
        vid = res.get("id", "")
        return {"platform": "youtube", "status": "published", "video_id": vid, "url": f"https://youtu.be/{vid}"}
