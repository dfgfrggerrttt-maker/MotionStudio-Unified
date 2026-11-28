#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/run_autopilot_channel.py
================================
Dynamic per-channel runner for .github/workflows/multi_channel_autopilot.yml.
Loads channels/<CHANNEL_ID>.json, maps ONLY that channel's declared GitHub Secret
names from ALL_SECRETS_JSON (without ever printing secret values), and executes
the production pipeline cleanly.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMON_KEYS = [
    "GEMINI_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "OPENAI_API_KEY",
    "GROQ_API_KEY",
]


def build_channel_env(ch: dict, base_env: dict, secrets_json_raw: str = "") -> dict:
    env = dict(base_env)
    env.pop("ALL_SECRETS_JSON", None)

    secrets = {}
    if secrets_json_raw:
        try:
            parsed = json.loads(secrets_json_raw)
            if isinstance(parsed, dict):
                secrets = parsed
        except Exception:
            secrets = {}

    needed_keys = set(COMMON_KEYS)
    creds = ch.get("credentials_env") or {}
    if isinstance(creds, dict):
        for secret_env_name in creds.values():
            if isinstance(secret_env_name, str) and secret_env_name.strip():
                needed_keys.add(secret_env_name.strip())

    for k in needed_keys:
        val = secrets.get(k)
        if val and not env.get(k):
            env[k] = str(val)

    env["CHANNEL_ID"] = ch.get("id", env.get("CHANNEL_ID", ""))
    env.setdefault("AUTO_SILENCE_CUT", "1")
    return env


def main():
    cid = os.environ.get("CHANNEL_ID", "").strip()
    if not cid:
        sys.exit("[autopilot] CHANNEL_ID is required")

    ch_file = ROOT / "channels" / f"{cid}.json"
    if not ch_file.is_file():
        sys.exit(f"[autopilot] Channel config not found: {ch_file}")

    ch = json.loads(ch_file.read_text(encoding="utf-8"))
    if not ch.get("enabled", True) and os.environ.get("FORCE_RUN_DISABLED") != "1":
        print(f"[autopilot] Channel {cid} is disabled; skipping.")
        return

    child_env = build_channel_env(ch, os.environ, os.environ.get("ALL_SECRETS_JSON", ""))
    cmd_str = os.environ.get("AUTOPILOT_PIPELINE_CMD", "").strip()
    if cmd_str:
        print(f"[autopilot] Running channel={cid} via configured pipeline command", flush=True)
        subprocess.run(cmd_str, shell=True, cwd=ROOT, env=child_env, check=True)
    else:
        print(f"[autopilot] Running channel={cid} via pipeline/auto_pipeline.py", flush=True)
        subprocess.run([sys.executable, "pipeline/auto_pipeline.py"], cwd=ROOT, env=child_env, check=True)


if __name__ == "__main__":
    main()
