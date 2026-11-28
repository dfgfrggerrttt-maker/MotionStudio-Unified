#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bot/telegram_bot.py
===================
Multi-channel Telegram -> GitHub Actions -> MP4 + thumbnail.jpg bot (stdlib only).
Supports selecting the target channel via:
  * /set yt_ai_ar  |  /set fb_gold_en  |  /set simlogic_en  |  /set simlogic_short
  * OR putting #ai / #gold / #sim / #sim_short in the HTML document's caption.
No secrets are stored in code; configure via environment or local .env (git-ignored).
"""
import base64
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_HTML_BYTES = 5 * 1024 * 1024
HTML_RE = re.compile(r"\.html?$", re.I)

CHANNEL_ALIASES = {
    "yt_ai_ar": ("yt_ai_ar", "default"),
    "ai": ("yt_ai_ar", "default"),
    "fb_gold_en": ("fb_gold_en", "default"),
    "gold": ("fb_gold_en", "default"),
    "simlogic_en": ("simlogic_en", "default"),
    "sim": ("simlogic_en", "default"),
    "simlogic_short": ("simlogic_en", "shorts_9x16"),
    "sim_short": ("simlogic_en", "shorts_9x16"),
}


def load_env(path=None):
    path = Path(path or ROOT / ".env")
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def http(method, url, headers=None, data=None, timeout=60):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body, status = r.read(), r.status
    except urllib.error.HTTPError as e:
        body, status = e.read(), e.code
    try:
        return status, json.loads(body)
    except ValueError:
        return status, body


def new_job_id(now=None):
    now = now or datetime.now(timezone.utc)
    return now.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(3)


def resolve_channel_from_caption(caption: str, default_pair: tuple) -> tuple:
    low = (caption or "").lower()
    for tag, pair in (("#sim_short", ("simlogic_en", "shorts_9x16")), ("#gold", ("fb_gold_en", "default")),
                      ("#sim", ("simlogic_en", "default")), ("#ai", ("yt_ai_ar", "default"))):
        if tag in low:
            return pair
    return default_pair


class MultiChannelBot:
    def __init__(self, env=None, transport=None, sleep=time.sleep):
        e = env if env is not None else os.environ
        self.token = e.get("TELEGRAM_BOT_TOKEN", "")
        self.allowed = str(e.get("TELEGRAM_ALLOWED_CHAT_ID", e.get("TELEGRAM_CHAT_ID", ""))).strip()
        self.gh_token = e.get("GITHUB_TOKEN", "")
        self.repo = e.get("GITHUB_REPO", "")
        self.workflow = e.get("GITHUB_WORKFLOW", "render_html.yml")
        self.ref = e.get("GITHUB_REF", "main")
        self.jobs_branch = e.get("GITHUB_JOBS_BRANCH", "render-jobs")
        self.http = transport or http
        self.sleep = sleep
        self.current_channel = ("yt_ai_ar", "default")

        missing = [k for k, v in (("TELEGRAM_BOT_TOKEN", self.token), ("TELEGRAM_ALLOWED_CHAT_ID", self.allowed),
                                  ("GITHUB_TOKEN", self.gh_token), ("GITHUB_REPO", self.repo)) if not v]
        if missing:
            raise SystemExit("missing settings: " + ", ".join(missing))

    def tg(self, method, payload=None, timeout=60):
        _, body = self.http("POST", f"https://api.telegram.org/bot{self.token}/{method}",
                            {"Content-Type": "application/json"}, json.dumps(payload or {}).encode(), timeout)
        if not isinstance(body, dict) or not body.get("ok"):
            raise RuntimeError(f"telegram {method} failed: {str(body)[:200]}")
        return body["result"]

    def say(self, chat_id, text, reply_to=None):
        p = {"chat_id": chat_id, "text": text}
        if reply_to:
            p["reply_to_message_id"] = reply_to
        try:
            self.tg("sendMessage", p)
        except Exception as e:
            print("sendMessage error:", e, file=sys.stderr)

    def gh(self, method, path, payload=None):
        headers = {"Authorization": f"Bearer {self.gh_token}", "Accept": "application/vnd.github+json",
                   "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"}
        data = json.dumps(payload).encode() if payload is not None else None
        return self.http(method, f"https://api.github.com/repos/{self.repo}{path}", headers, data, 60)

    def ensure_jobs_branch(self):
        if self.gh("GET", f"/git/ref/heads/{self.jobs_branch}")[0] == 200:
            return
        st, body = self.gh("GET", f"/git/ref/heads/{self.ref}")
        if st != 200:
            raise RuntimeError(f"base branch '{self.ref}' not found")
        st, body = self.gh("POST", "/git/refs", {"ref": f"refs/heads/{self.jobs_branch}", "sha": body["object"]["sha"]})
        if st not in (200, 201):
            raise RuntimeError(f"cannot create jobs branch: {st}")

    def submit_html(self, raw: bytes, job_id: str, channel_id: str, size_mode: str, reply_to=None):
        self.ensure_jobs_branch()
        st, _ = self.gh("PUT", f"/contents/jobs/{job_id}/input.html", {
            "message": f"job {job_id}: {channel_id} html",
            "content": base64.b64encode(raw).decode(),
            "branch": self.jobs_branch,
        })
        if st not in (200, 201):
            raise RuntimeError(f"upload failed (HTTP {st})")
        inputs = {
            "channel": channel_id,
            "job_id": job_id,
            "jobs_branch": self.jobs_branch,
            "size_mode": size_mode,
            "reply_to": str(reply_to or ""),
        }
        st, _ = self.gh("POST", f"/actions/workflows/{self.workflow}/dispatches", {"ref": self.ref, "inputs": inputs})
        if st != 204:
            raise RuntimeError(f"dispatch failed (HTTP {st})")

    def handle(self, update):
        msg = update.get("message") or update.get("edited_message")
        if not msg:
            return "ignored"
        chat_id = str(msg.get("chat", {}).get("id"))
        if chat_id != self.allowed:
            return "unauthorized"

        text = (msg.get("text") or "").strip()
        if text.startswith("/set"):
            parts = text.split()
            key = parts[1].lower() if len(parts) > 1 else ""
            if key in CHANNEL_ALIASES:
                self.current_channel = CHANNEL_ALIASES[key]
                self.say(chat_id, f"✅ القناة الحالية: {self.current_channel[0]} ({self.current_channel[1]})", msg.get("message_id"))
                return "channel_set"
            self.say(chat_id, "اختر قناة صالحة:\n/set yt_ai_ar\n/set fb_gold_en\n/set simlogic_en\n/set simlogic_short", msg.get("message_id"))
            return "bad_channel"

        doc = msg.get("document")
        if not doc:
            self.say(
                chat_id,
                f"القناة النشطة الآن: {self.current_channel[0]} ({self.current_channel[1]})\n"
                "أرسل ملف .html كمستند (أو غيّر القناة بأمر /set أو اكتب #ai أو #gold أو #sim في وصف الملف).",
            )
            return "no_document"

        if not HTML_RE.search(doc.get("file_name") or ""):
            self.say(chat_id, "أرسل ملفاً بامتداد .html فقط.", msg.get("message_id"))
            return "bad_type"
        if doc.get("file_size", 0) > MAX_HTML_BYTES:
            self.say(chat_id, "الملف أكبر من 5MB.", msg.get("message_id"))
            return "too_big"

        ch_id, sz_mode = resolve_channel_from_caption(msg.get("caption") or "", self.current_channel)
        try:
            info = self.tg("getFile", {"file_id": doc["file_id"]})
            st, raw = self.http("GET", f"https://api.telegram.org/file/bot{self.token}/{info['file_path']}", timeout=120)
            if st != 200 or not isinstance(raw, (bytes, bytearray)) or b"<" not in bytes(raw)[:4096]:
                raise RuntimeError("invalid HTML content")
            job_id = new_job_id()
            self.submit_html(bytes(raw), job_id, ch_id, sz_mode, msg.get("message_id"))
        except Exception as e:
            self.say(chat_id, f"تعذّر بدء الرندر: {e}", msg.get("message_id"))
            return "error"

        self.say(chat_id, f"✅ تم استلام HTML لقناة {ch_id} ({sz_mode}). رقم العملية: {job_id}", msg.get("message_id"))
        return "queued"

    def run(self):
        offset, backoff = None, 1
        print("MotionStudio-Unified multi-channel bot started...", flush=True)
        while True:
            try:
                p = {"timeout": 50, "allowed_updates": ["message"]}
                if offset is not None:
                    p["offset"] = offset
                for u in self.tg("getUpdates", p, timeout=70):
                    offset = u["update_id"] + 1
                    self.handle(u)
                backoff = 1
            except KeyboardInterrupt:
                return
            except Exception as e:
                print("poll error:", e, file=sys.stderr, flush=True)
                self.sleep(backoff)
                backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    load_env()
    MultiChannelBot().run()
