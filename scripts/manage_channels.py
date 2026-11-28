#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/manage_channels.py
==========================
Add, list, enable, or disable unlimited YouTube channels, Facebook pages,
and Telegram channels in MotionStudio-Unified without editing code.

Examples:
  python3 scripts/manage_channels.py list
  python3 scripts/manage_channels.py add yt_tech_ar --platform youtube --lang ar --label "Tech Pulse AR"
  python3 scripts/manage_channels.py add fb_finance_en --platform facebook --lang en --label "Smart Money Reels"
  python3 scripts/manage_channels.py toggle fb_finance_en --auto-publish on
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNELS_DIR = ROOT / "channels"
REGISTRY_FILE = CHANNELS_DIR / "registry.json"

PLATFORM_FOLDERS = {
    "youtube": "YouTube_Channel",
    "facebook": "Facebook_Page",
    "telegram": "Telegram",
}


def load_registry() -> dict:
    if REGISTRY_FILE.is_file():
        return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    return {"version": "2.0", "channels": []}


def save_registry(reg: dict):
    CHANNELS_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY_FILE.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_list(_args):
    reg = load_registry()
    print(f"Registered Channels/Pages ({len(reg.get('channels', []))}):")
    for ch in reg.get("channels", []):
        status = "ENABLED" if ch.get("enabled", True) else "DISABLED"
        pub = "AUTO-PUB" if ch.get("auto_publish", False) else "MANUAL"
        print(f"  - {ch['id']:18s} | {ch['platform']:8s} -> Movies/{ch['storage_folder']:15s} | {status} | {pub}")


def cmd_add(args):
    cid = args.channel_id.strip().lower().replace(" ", "_")
    plat = args.platform.strip().lower()
    folder = PLATFORM_FOLDERS[plat]
    upper = cid.upper()

    if plat == "youtube":
        creds = {
            "youtube_client_id": f"YT_CLIENT_ID_{upper}",
            "youtube_client_secret": f"YT_CLIENT_SECRET_{upper}",
            "youtube_refresh_token": f"YT_REFRESH_TOKEN_{upper}",
            "telegram_bot_token": "TELEGRAM_BOT_TOKEN",
            "telegram_chat_id": "TELEGRAM_CHAT_ID",
        }
    elif plat == "facebook":
        creds = {
            "facebook_page_id": f"FB_PAGE_ID_{upper}",
            "facebook_page_token": f"FB_PAGE_TOKEN_{upper}",
            "telegram_bot_token": "TELEGRAM_BOT_TOKEN",
            "telegram_chat_id": "TELEGRAM_CHAT_ID",
        }
    else:
        creds = {
            "telegram_bot_token": f"TELEGRAM_BOT_TOKEN_{upper}",
            "telegram_chat_id": f"TELEGRAM_CHAT_ID_{upper}",
        }

    voice = "ar-KW-NouraNeural" if args.lang == "ar" else "en-US-AndrewNeural"
    direction = "rtl" if args.lang == "ar" else "ltr"
    font = "Alexandria" if args.lang == "ar" else "Inter"

    ch_cfg = {
        "id": cid,
        "name": args.label or cid,
        "platform": plat,
        "storage_folder": folder,
        "language": args.lang,
        "dir": direction,
        "voice": voice,
        "aspect": args.aspect,
        "size": "1080x1920" if args.aspect == "9:16" else ("1920x1080" if args.aspect == "16:9" else "1080x1350"),
        "fps": 30,
        "enabled": True,
        "auto_publish": False,
        "vfx_tier": "lite",
        "allowed_themes": ["pastel-premium", "vibrant-pop", "gradient-glass", "data-dashboard", "timeline-cards", "split-cards"],
        "safe_zones": {"top": 110, "right": 120, "bottom": 220, "left": 56} if args.aspect == "9:16" else {"top": 56, "right": 72, "bottom": 84, "left": 72},
        "credentials_env": creds,
        "brand_dna": {
            "channel_label": args.label or cid,
            "primary_color": args.color,
            "secondary_color": "#2563EB",
            "font_family": font,
            "progress_bar": True,
            "corner_badge": True,
            "outro_sting_sec": 1.5,
        },
        "topics_file": f"data/topics_{cid}.txt",
        "history_file": f"data/history_{cid}.json",
    }

    ch_file = CHANNELS_DIR / f"{cid}.json"
    ch_file.write_text(json.dumps(ch_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Ensure data files exist
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    tf = ROOT / ch_cfg["topics_file"]
    if not tf.is_file():
        tf.write_text(f"# Add one topic per line for {cid}\n", encoding="utf-8")
    hf = ROOT / ch_cfg["history_file"]
    if not hf.is_file():
        hf.write_text("[]\n", encoding="utf-8")

    reg = load_registry()
    entries = [x for x in reg.get("channels", []) if x.get("id") != cid]
    entries.append({
        "id": cid,
        "name": ch_cfg["name"],
        "platform": plat,
        "storage_folder": folder,
        "config": f"channels/{cid}.json",
        "enabled": True,
        "auto_publish": False,
    })
    reg["channels"] = entries
    save_registry(reg)
    print(f"[OK] Added {cid} ({plat}) -> {ch_file}")
    print(f"[INFO] Required GitHub Secrets for auto-publish: {list(creds.values())}")


def cmd_toggle(args):
    cid = args.channel_id.strip()
    ch_file = CHANNELS_DIR / f"{cid}.json"
    if not ch_file.is_file():
        sys.exit(f"Channel config not found: {ch_file}")
    data = json.loads(ch_file.read_text(encoding="utf-8"))
    if args.enabled is not None:
        data["enabled"] = args.enabled == "on"
    if args.auto_publish is not None:
        data["auto_publish"] = args.auto_publish == "on"
    if args.vfx_tier is not None:
        data["vfx_tier"] = args.vfx_tier
    ch_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    reg = load_registry()
    for item in reg.get("channels", []):
        if item.get("id") == cid:
            item["enabled"] = data.get("enabled", True)
            item["auto_publish"] = data.get("auto_publish", False)
    save_registry(reg)
    print(f"[OK] Updated {cid}: enabled={data.get('enabled')}, auto_publish={data.get('auto_publish')}, vfx_tier={data.get('vfx_tier')}")


def main():
    ap = argparse.ArgumentParser(description="MotionStudio-Unified Multi-Channel & Page Manager")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list").set_defaults(func=cmd_list)

    p_add = sub.add_parser("add")
    p_add.add_argument("channel_id")
    p_add.add_argument("--platform", choices=["youtube", "facebook", "telegram"], required=True)
    p_add.add_argument("--lang", choices=["ar", "en"], default="ar")
    p_add.add_argument("--aspect", choices=["9:16", "16:9", "4:5"], default="9:16")
    p_add.add_argument("--label", default="")
    p_add.add_argument("--color", default="#FF6B35")
    p_add.set_defaults(func=cmd_add)

    p_tog = sub.add_parser("toggle")
    p_tog.add_argument("channel_id")
    p_tog.add_argument("--enabled", choices=["on", "off"], default=None)
    p_tog.add_argument("--auto-publish", choices=["on", "off"], default=None)
    p_tog.add_argument("--vfx-tier", choices=["off", "lite", "full"], default=None)
    p_tog.set_defaults(func=cmd_toggle)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
