#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI helper for scripts/termux_cli.sh to route downloaded videos to /storage/emulated/0/Movies/<Platform>/."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.storage_router import resolve_movies_dir, route_video_file


def main():
    if len(sys.argv) < 2:
        print("Usage: route_video.py <channel_or_platform> [dir_or_mp4_to_move]")
        sys.exit(1)
    target_key = sys.argv[1]
    dest_dir = resolve_movies_dir(target_key)
    if len(sys.argv) == 2:
        print(str(dest_dir))
        return

    src = Path(sys.argv[2])
    moved = []
    if src.is_file():
        out = route_video_file(src, target_key, copy_mode=False)
        moved.append(out)
    elif src.is_dir():
        for f in src.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".mp4", ".mov", ".mkv", ".jpg", ".png"):
                out = route_video_file(f, target_key, copy_mode=False)
                moved.append(out)
    print(f"[storage_router] Routed {len(moved)} file(s) -> {dest_dir}")


if __name__ == "__main__":
    main()
