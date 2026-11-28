#!/usr/bin/env python3
"""Send a video or a text message to Telegram (standard library only).

  send_telegram.py video  FILE [--caption TXT] [--reply-to ID]
  send_telegram.py text   MESSAGE [--reply-to ID]
Env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
"""
import argparse
import json
import os
import sys
import urllib.request
import uuid
from pathlib import Path

LIMIT = 49 * 1024 * 1024


def multipart(fields, file_field, path):
    b = uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    path = Path(path)
    out.append((f'--{b}\r\nContent-Disposition: form-data; name="{file_field}"; '
                f'filename="{path.name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode())
    out.append(path.read_bytes())
    out.append(f"\r\n--{b}--\r\n".encode())
    return b, b"".join(out)


def call(token, method, data, content_type, timeout=600):
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}",
                                 data=data, headers={"Content-Type": content_type})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        res = json.loads(r.read())
    if not res.get("ok"):
        raise RuntimeError(str(res)[:300])
    return res


def send_text(token, chat, text, reply_to=None):
    p = {"chat_id": chat, "text": text[:4000]}
    if reply_to:
        p["reply_to_message_id"] = reply_to
    return call(token, "sendMessage", json.dumps(p).encode(), "application/json", 60)


def send_video(token, chat, path, caption="", reply_to=None):
    size = Path(path).stat().st_size
    if size > LIMIT:
        raise RuntimeError(f"video is {size/1048576:.1f}MB, above Telegram bot limit (50MB)")
    fields = {"chat_id": chat, "supports_streaming": "true", "caption": caption[:1000]}
    if reply_to:
        fields["reply_to_message_id"] = reply_to
    b, body = multipart(fields, "video", path)
    return call(token, "sendVideo", body, f"multipart/form-data; boundary={b}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["video", "text"])
    ap.add_argument("value")
    ap.add_argument("--caption", default="")
    ap.add_argument("--reply-to", default="")
    a = ap.parse_args()
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        sys.exit("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")
    rt = int(a.reply_to) if a.reply_to.isdigit() else None
    if a.kind == "video":
        send_video(token, chat, a.value, a.caption, rt)
    else:
        send_text(token, chat, a.value, rt)
    print("sent")


if __name__ == "__main__":
    main()
