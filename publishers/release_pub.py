#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage MP4 + high-res thumbnail.jpg + metadata.json for GitHub Release / Device download."""
import json
import shutil
from pathlib import Path


def deliver_release(channel: dict, video_path: Path, thumb_path: Path, meta: dict) -> dict:
    dist_dir = Path("out") / channel["id"]
    dist_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = dist_dir / video_path.name
    if video_path.resolve() != out_mp4.resolve():
        shutil.copy2(video_path, out_mp4)
    out_thumb = dist_dir / "thumbnail.jpg"
    if thumb_path and thumb_path.is_file() and thumb_path.resolve() != out_thumb.resolve():
        shutil.copy2(thumb_path, out_thumb)
    meta_out = dist_dir / "metadata.json"
    meta_out.write_text(json.dumps({"channel": channel["id"], **meta}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "staged_for_release", "video": str(out_mp4), "thumbnail": str(out_thumb), "metadata": str(meta_out)}
