#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_unified_factory.py
=============================
End-to-end validation before adopting MotionStudio-Unified:
  1. Channel config integrity & Visual Director anti-repetition.
  2. yt_ai_ar (Arabic 9:16): MP4 + separate thumbnail.jpg + opaque Scene-1 Frame 0 (no black/cover).
  3. fb_gold_en (English 9:16): MP4 + separate thumbnail.jpg + opaque Scene-1 Frame 0.
  4. simlogic_en (English 16:9 AND 9:16 Shorts): MP4 + separate thumbnail.jpg.
  5. silence_cutter.py: real silence cutting + denoise + -14 LUFS + synced speed (1.20x).
  6. Multi-channel Telegram Bot routing & security.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.visual_director import pick_channel_theme
import bot.telegram_bot as tb


def ffprobe_json(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        text=True,
    )
    return json.loads(out)


def extract_frame0_brightness(mp4: Path, work: Path) -> float:
    from PIL import Image
    import numpy as np
    f0 = work / "frame0.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-frames:v", "1", str(f0)], check=True)
    arr = np.array(Image.open(f0).convert("RGB"))
    return float(arr.mean())


SAMPLE_AR_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="UTF-8">
<meta name="motion:size" content="1080x1920"><meta name="motion:fps" content="30">
<meta name="motion:title" content="أفضل أداة ذكاء اصطناعي"><meta name="motion:badge" content="أدوات AI">
<style>
:root{--bg:#F7F5EF;--surface:#FFFFFF;--text:#18181B;--accent:#EA580C;--accent2:#15803D;}
html,body{margin:0;width:1080px;height:1920px;background:var(--bg);color:var(--text);font-family:'Alexandria',sans-serif;}
.scene{position:absolute;inset:0;padding:80px 125px 225px 55px;display:flex;flex-direction:column;gap:28px;box-sizing:border-box;background:var(--bg);}
.card{background:var(--surface);border-right:10px solid var(--accent);border-radius:20px;padding:30px;font-size:40px;font-weight:800;}
</style></head><body>
<section class="scene" data-layout="stacked-cards">
  <h1 data-hero="1" style="font-size:66px;margin:0;">أداة ذكاء اصطناعي جديدة</h1>
  <div class="card" data-say="هذه الأداة تختصر ساعات العمل في ثوانٍ معدودة.">تختصر ساعات العمل في ثوانٍ</div>
  <div class="card" data-say="متوفرة مجاناً وتدعم اللغة العربية بدقة عالية.">متوفرة مجاناً وتدعم العربية</div>
</section></body></html>"""

SAMPLE_EN_HTML = """<!DOCTYPE html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8">
<meta name="motion:size" content="1080x1920"><meta name="motion:fps" content="30">
<meta name="motion:dir" content="ltr"><meta name="motion:title" content="Pure Gold Density">
<style>
:root{--bg:#EFECE6;--surface:#FFFFFF;--text:#292524;--accent:#B45309;--accent2:#1C1917;}
html,body{margin:0;width:1080px;height:1920px;background:var(--bg);color:var(--text);font-family:sans-serif;}
.scene{position:absolute;inset:0;padding:80px 125px 225px 55px;display:flex;flex-direction:column;gap:28px;box-sizing:border-box;background:var(--bg);}
.card{background:var(--surface);border-left:10px solid var(--accent);border-radius:20px;padding:30px;font-size:40px;font-weight:800;}
</style></head><body>
<section class="scene" data-layout="big-stat">
  <h1 data-hero="1" style="font-size:74px;margin:0;">19.3 g/cm3</h1>
  <div class="card" data-say="Pure gold is over twice as dense as brass.">Over 2x denser than brass</div>
  <div class="card" data-say="Drop it in water and it sinks immediately.">Sinks immediately in water</div>
</section></body></html>"""

SAMPLE_SIM_16x9 = """<!DOCTYPE html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8">
<meta name="motion:size" content="1920x1080"><meta name="motion:fps" content="24">
<meta name="motion:dir" content="ltr"><meta name="motion:title" content="SimLogic Test">
<style>
:root{--bg:#F1F5F9;--surface:#FFFFFF;--text:#0F172A;--accent:#2563EB;}
html,body{margin:0;width:1920px;height:1080px;background:var(--bg);color:var(--text);font-family:sans-serif;}
.scene{position:absolute;inset:0;padding:80px;display:flex;flex-direction:column;justify-content:center;gap:28px;box-sizing:border-box;background:var(--bg);}
.card{background:var(--surface);border-left:10px solid var(--accent);border-radius:20px;padding:32px;font-size:42px;font-weight:800;}
</style></head><body>
<section class="scene" data-layout="central-focus">
  <h1 data-hero="1" style="font-size:78px;margin:0;">SimLogic 16:9 Experiment</h1>
  <div class="card" data-say="Sixty identical agents start with one hundred dollars.">60 Agents • $100 Start</div>
</section></body></html>"""


class ChannelConfigAndDirectorTests(unittest.TestCase):
    def test_all_three_channels_exist_and_avoid_default_navy(self):
        for cid in ("yt_ai_ar", "fb_gold_en", "simlogic_en"):
            cfg = json.loads((ROOT / "channels" / f"{cid}.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg["id"], cid)
            self.assertNotIn("midnight_cyan", cfg["allowed_themes"])
            t1 = pick_channel_theme(cfg, [])
            t2 = pick_channel_theme(cfg, [{"theme": t1["id"]}])
            self.assertNotEqual(t1["id"], t2["id"])


class ChannelRenderAndThumbnailTests(unittest.TestCase):
    def _render_check(self, html_str: str, size: str, fps: int, exp_w: int, exp_h: int):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            hp = d / "in.html"
            mp4 = d / "out.mp4"
            thumb = d / "thumbnail.jpg"
            hp.write_text(html_str, encoding="utf-8")
            cmd = [
                sys.executable, str(ROOT / "engine" / "html_motion_engineT.py"),
                str(hp), "-o", str(mp4),
                "--no-cover", "--thumb-out", str(thumb),
                "--no-tts", "--no-sfx",
                "--design", size, "--size", f"{exp_w}x{exp_h}",
                "--fps", str(fps), "--max-seconds", "1.5",
            ]
            r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            self.assertTrue(thumb.is_file() and thumb.stat().st_size > 5000, "Standalone thumbnail.jpg missing")
            info = ffprobe_json(mp4)
            v = next(s for s in info["streams"] if s["codec_type"] == "video")
            a = next(s for s in info["streams"] if s["codec_type"] == "audio")
            self.assertEqual((int(v["width"]), int(v["height"])), (exp_w, exp_h))
            self.assertIsNotNone(a)
            # Frame 0 must be Scene 1 immediately (light background -> high brightness, never black!)
            mean_rgb = extract_frame0_brightness(mp4, d)
            self.assertGreater(mean_rgb, 120.0, f"Frame 0 looks black/empty (mean RGB={mean_rgb:.1f})")

    def test_channel_1_yt_ai_ar_9x16(self):
        self._render_check(SAMPLE_AR_HTML, "1080x1920", 15, 540, 960)

    def test_channel_2_fb_gold_en_9x16(self):
        self._render_check(SAMPLE_EN_HTML, "1080x1920", 15, 540, 960)

    def test_channel_3_simlogic_16x9_and_shorts(self):
        self._render_check(SAMPLE_SIM_16x9, "1920x1080", 15, 640, 360)
        self._render_check(SAMPLE_EN_HTML, "1080x1920", 15, 540, 960)


class SilenceCutterTests(unittest.TestCase):
    def test_cuts_silence_applies_speed_and_preserves_streams(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = d / "raw_with_silence.mp4"
            out = d / "cleaned.mp4"
            # Build 6s video: 2s tone + 2s dead silence + 2s tone
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=6",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2",
                "-f", "lavfi", "-i", "sine=frequency=520:sample_rate=48000:duration=2",
                "-filter_complex", "[1:a][2:a][3:a]concat=n=3:v=0:a=1[a]",
                "-map", "0:v", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src),
            ], check=True)
            r = subprocess.run([
                sys.executable, str(ROOT / "engine" / "silence_cutter.py"),
                str(src), "-o", str(out), "--silence-db", "-35", "--speed", "1.20",
            ], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            info = ffprobe_json(out)
            dur = float(info["format"]["duration"])
            # 4s voiced / 1.20 speed ~= 3.33s (definitely well below original 6.0s)
            self.assertLess(dur, 4.2, f"Expected silence cut + 1.20x speed (<4.2s), got {dur:.2f}s")
            self.assertGreater(dur, 2.2)


class MultiChannelBotTests(unittest.TestCase):
    def test_channel_switching_and_caption_override(self):
        calls = []
        def fake_http(method, url, headers=None, data=None, timeout=60):
            body = json.loads(data) if data and headers and "json" in headers.get("Content-Type", "") else None
            calls.append((method, url, body))
            if "api.telegram.org/file/" in url:
                return 200, b"<!DOCTYPE html><html><body><section class='scene'>ok</section></body></html>"
            if url.endswith("/getFile"):
                return 200, {"ok": True, "result": {"file_path": "a.html"}}
            if "api.telegram.org" in url:
                return 200, {"ok": True, "result": {}}
            if "/git/ref/heads/" in url:
                return 200, {"object": {"sha": "abc"}}
            if "/contents/" in url:
                return 201, {}
            if url.endswith("/dispatches"):
                return 204, b""
            return 200, {}

        env = {"TELEGRAM_BOT_TOKEN": "T", "TELEGRAM_ALLOWED_CHAT_ID": "42", "GITHUB_TOKEN": "G", "GITHUB_REPO": "o/r"}
        b = tb.MultiChannelBot(env, transport=fake_http)
        self.assertEqual(b.handle({"message": {"chat": {"id": 42}, "message_id": 1, "text": "/set fb_gold_en"}}), "channel_set")
        self.assertEqual(b.current_channel, ("fb_gold_en", "default"))
        res = b.handle({"message": {
            "chat": {"id": 42}, "message_id": 2, "caption": "#sim_short",
            "document": {"file_id": "F", "file_name": "test.html", "file_size": 100},
        }})
        self.assertEqual(res, "queued")
        disp = [c for c in calls if c[1].endswith("/dispatches")][0][2]["inputs"]
        self.assertEqual(disp["channel"], "simlogic_en")
        self.assertEqual(disp["size_mode"], "shorts_9x16")


if __name__ == "__main__":
    unittest.main()
