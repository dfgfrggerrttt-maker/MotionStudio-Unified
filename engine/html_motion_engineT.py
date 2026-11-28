#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
html_motion_engineT.py (v3.2)
=============================
Standalone HTML -> MP4 motion-graphics engine (Termux / Linux / GitHub Actions).

  * Instant Frame-0 Cover / Thumbnail: renders a rich, 100% opaque branded cover
    card at t=0.00s (never a black/blank first frame!), exports a high-res
    cover.jpg for Telegram/YouTube thumbnails, then transitions cleanly into Scene 1.
  * Comprehensive Arabic TTS Pronunciation Engine: naturally pronounces tech
    brands, models, resolutions, FPS, hardware units (GB/TB/mAh/MP/nm/Hz/W),
    decimals, percentages, and shorthand currency while keeping exact English
    tokens on screen.
  * Balanced voice pace (+6% natural clarity) with gentle dead-air trimming
    (max_gap=0.28s, breath pad=75ms) and exact WordBoundary remapping.
  * Ultra-snappy 0.24s directional card entrances (right/left/top/bottom/pop/
    slam/tilt), instant [data-hero] emblem reveal, and active-beat spotlight.
  * Procedural bubble/pop/whoosh/impact/kaching SFX + -14 LUFS mastering.
"""
import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = ENGINE_DIR.parent
for _p in (str(ENGINE_DIR), str(PROJECT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import audio_pro
except Exception:
    audio_pro = None

try:
    import xtts_voice
except Exception:
    xtts_voice = None

IS_ANDROID = (
    sys.platform == "android"
    or "com.termux" in os.environ.get("PREFIX", "")
    or Path("/storage/emulated/0").exists()
)

if IS_ANDROID:
    TEMPLATE_HTML = Path("/storage/emulated/0/MotionStudio/sample_template.html")
    OUTPUT_DIR = Path("/storage/emulated/0/MotionStudio/sample")
else:
    TEMPLATE_HTML = PROJECT_DIR / "sample_template.html"
    OUTPUT_DIR = PROJECT_DIR / "output"

WORK_DIR = PROJECT_DIR / "work"

DEF_VOICE = "en-US-GuyNeural"
DEF_EN_VOICE = "en-US-GuyNeural"
DEF_RATE = "+6%"
DEF_HOLD = 0.18
DEF_COVER_SECONDS = 0.48   # Frame-0 cover hold + smooth transition into Scene 1
DEF_TRIM_GAP = 0.28
DEF_TRIM_PAD = 0.075
DEF_SCENE_SECONDS = 3.0
DEF_FPS = 30
DEF_SIZE = (1080, 1920)
DEF_DESIGN = (1080, 1920)

CHROMIUM_ARGS = [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-gpu",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--force-color-profile=srgb",
    "--font-render-hinting=none",
]

SCENE_SELECTOR = ".scene, [data-scene]"
NARRATION_SELECTOR = ".narration, [data-role='narration'], narration"

# --------------------------------------------------------------------------
# Comprehensive Arabic TTS Pronunciation Normalizer (Audio ONLY, not screen)
# --------------------------------------------------------------------------
_AR_TTS_REPLACEMENTS = [
    # Currency shorthand: $3.79B+ / $250M / $999
    (r"\$(\d+)\.(\d+)\s*[Bb]\+?", r"\1 فاصلة \2 مليار دولار"),
    (r"\$(\d+)\s*[Bb]\+?", r"\1 مليار دولار"),
    (r"\$(\d+)\.(\d+)\s*[Mm]\+?", r"\1 فاصلة \2 مليون دولار"),
    (r"\$(\d+)\s*[Mm]\+?", r"\1 مليون دولار"),
    (r"\$(\d+(?:,\d+)*)\+?", r"\1 دولار"),

    # Resolutions, frame rates & hardware units
    (r"\b8K\b", "إيت كيه"),
    (r"\b6K\b", "سيكس كيه"),
    (r"\b5K\b", "فايف كيه"),
    (r"\b4K\b", "فور كيه"),
    (r"\b2K\b", "تو كيه"),
    (r"\b1080[pP]\b", "ألف وثمانين بي"),
    (r"\b1440[pP]\b", "ألف وأربعمئة وأربعين بي"),
    (r"\b720[pP]\b", "سبعمئة وعشرين بي"),
    (r"\b(\d+)\s*[fF][pP][sS]\b", r"\1 إطار في الثانية"),
    (r"\bFPS\b", "إطار في الثانية"),
    (r"\b(\d+(?:\.\d+)?)\s*GHz\b", r"\1 جيجاهيرتز"),
    (r"\b(\d+(?:\.\d+)?)\s*MHz\b", r"\1 ميجاهيرتز"),
    (r"\b(\d+)\s*Hz\b", r"\1 هيرتز"),
    (r"\b(\d+(?:\.\d+)?)\s*TB\b", r"\1 تيرابايت"),
    (r"\b(\d+(?:\.\d+)?)\s*GB\b", r"\1 جيجابايت"),
    (r"\b(\d+(?:\.\d+)?)\s*MB\b", r"\1 ميجابايت"),
    (r"\b(\d+)\s*mAh\b", r"\1 مللي أمبير"),
    (r"\b(\d+)\s*MP\b", r"\1 ميجابكسل"),
    (r"\b(\d+)\s*nm\b", r"\1 نانومتر"),
    (r"\b(\d+)\s*ms\b", r"\1 مللي ثانية"),
    (r"\b(\d+)\s*W\b", r"\1 واط"),
    (r"\b(\d+)\s*[xX]\b", r"\1 أضعاف"),
    (r"(\d+(?:\.\d+)?)\s*[%٪]", r"\1 بالمئة"),
    (r"(\d+)\.(\d+)", r"\1 فاصلة \2"),

    # Gaming & consoles
    (r"\bGTA\s*(?:VI|6)\b", "جي تي إيه ستة"),
    (r"\bGTA\s*(?:V|5)\b", "جي تي إيه خمسة"),
    (r"\bGTA\b", "جي تي إيه"),
    (r"\bRDR\s*2\b", "ريد ديد ريدمبشن اثنين"),
    (r"\bPS5\s*Pro\b", "بلايستيشن خمسة برو"),
    (r"\bPS5\b", "بلايستيشن خمسة"),
    (r"\bPS4\b", "بلايستيشن أربعة"),
    (r"\bPlayStation\b", "بلايستيشن"),
    (r"\bXbox\b", "إكس بوكس"),
    (r"\bNintendo\s*Switch\b", "نينتندو سويتش"),
    (r"\bSteam\b", "ستيم"),
    (r"\bUnreal\s*Engine\b", "أنريل إنجن"),
    (r"\bRockstar\b", "روكستار"),
    (r"\bRay\s*Tracing\b", "تتبع الأشعة"),
    (r"\bFrame\s*Generation\b", "توليد الإطارات"),
    (r"\bUltra\s*Settings\b", "أعلى الإعدادات"),
    (r"\bPC\b", "الكمبيوتر"),

    # Mobile, OS, UI & Tech Brands
    (r"\bDynamic\s+Island\b", "دايناميك آيلاند"),
    (r"\bNow\s+Bar\b", "ناو بار"),
    (r"\bLive\s+Activities\b", "الأنشطة المباشرة"),
    (r"\bAlways[- ]On\b", "الشاشة الدائمة"),
    (r"\bOne\s+UI\b", "ون يو آي"),
    (r"\bGalaxy\s+AI\b", "جالاكسي إيه آي"),
    (r"\bApple\s+Intelligence\b", "ذكاء آبل"),
    (r"\bProMotion\b", "بروموشن"),
    (r"\bMagSafe\b", "ماج سيف"),
    (r"\bFace\s*ID\b", "فيس آي دي"),
    (r"\bTouch\s*ID\b", "تاتش آي دي"),
    (r"\bSamsung\b", "سامسونج"),
    (r"\bApple\b", "آبل"),
    (r"\bGoogle\b", "جوجل"),
    (r"\bMicrosoft\b", "مايكروسوفت"),
    (r"\bNvidia\b", "إنفيديا"),
    (r"\bQualcomm\b", "كوالكوم"),
    (r"\bSnapdragon\b", "سناب دراجون"),
    (r"\bIntel\b", "إنتل"),
    (r"\bAMD\b", "إيه إم دي"),
    (r"\bPanasonic\b", "باناسونيك"),
    (r"\bLUMIX\b", "لوميكس"),
    (r"\bSony\b", "سوني"),
    (r"\bHuawei\b", "هواوي"),
    (r"\bXiaomi\b", "شاومي"),
    (r"\bHonor\b", "هونر"),
    (r"\bOnePlus\b", "ون بلس"),
    (r"\bPixel\b", "بكسل"),
    (r"\bMacBook\b", "ماك بوك"),
    (r"\bWindows\b", "ويندوز"),
    (r"\bLinux\b", "لينكس"),
    (r"\bYouTube\b", "يوتيوب"),
    (r"\bTikTok\b", "تيك توك"),
    (r"\bInstagram\b", "إنستجرام"),
    (r"\bWhatsApp\b", "واتساب"),
    (r"\bTelegram\b", "تيليجرام"),
    (r"\bUI\b", "واجهة المستخدم"),
    (r"\bUX\b", "تجربة المستخدم"),
    (r"\biOS\b", "آي أو إس"),
    (r"\biPhone\b", "آيفون"),
    (r"\biPad\b", "آيباد"),
    (r"\bAndroid\b", "أندرويد"),
    (r"\bGalaxy\b", "جالاكسي"),

    # AI Models & Hardware Acronyms
    (r"\bOpenAI\b", "أوبن إيه آي"),
    (r"\bChatGPT\b", "تشات جي بي تي"),
    (r"\bDeepSeek\b", "ديب سيك"),
    (r"\bGemini\b", "جيميناي"),
    (r"\bClaude\b", "كلود"),
    (r"\bCopilot\b", "كوبايلوت"),
    (r"\bMidjourney\b", "ميدجورني"),
    (r"\bSora\b", "سورا"),
    (r"\bGrok\b", "جروك"),
    (r"\bGPT\b", "جي بي تي"),
    (r"\bLLM\b", "النماذج اللغوية"),
    (r"\bAI\b", "الذكاء الاصطناعي"),
    (r"\bDLSS\b", "دي إل إس إس"),
    (r"\bRTX\b", "آر تي إكس"),
    (r"\bGPU\b", "معالج الرسوميات"),
    (r"\bCPU\b", "المعالج"),
    (r"\bNPU\b", "المعالج العصبي"),
    (r"\bRAM\b", "الذاكرة العشوائية"),
    (r"\bSSD\b", "إس إس دي"),
    (r"\bOLED\b", "أوليد"),
    (r"\bAMOLED\b", "أموليد"),
    (r"\bHDR\b", "إتش دي آر"),
    (r"\bUSB[- ]?C\b", "يو إس بي سي"),
    (r"\bWi[- ]?Fi\b", "واي فاي"),
    (r"\bBluetooth\b", "بلوتوث"),
    (r"\b5G\b", "الجيل الخامس"),
    (r"\b6G\b", "الجيل السادس"),
    (r"\bAPI\b", "إيه بي آي"),
    (r"\bVR\b", "الواقع الافتراضي"),
    (r"\bAR\b", "الواقع المعزز"),
    (r"\bEV\b", "السيارات الكهربائية"),
    (r"\bCEO\b", "الرئيس التنفيذي"),
    (r"\bBeta\b", "بيتا"),
    (r"\bUltra\b", "ألترا"),
    (r"\bPro\b", "برو"),
    (r"\bMax\b", "ماكس"),
    (r"\bPlus\b", "بلس"),
    (r"\bMini\b", "ميني"),
    (r"\bFold\b", "فولد"),
    (r"\bFlip\b", "فليب"),
    (r"\bStudio\b", "ستوديو"),

    # Frequently mispronounced unvowelized Arabic tech words (supports و/ب/ف/ل/ك prefixes)
    (r"(?<!\w)([وبفلك]?)ميزة(?!\w)", r"\1مِيزة"),
    (r"(?<!\w)([وبفلك]?)ميزات(?!\w)", r"\1مِيزات"),
    (r"(?<!\w)([وبفلك]?)نسخة(?!\w)", r"\1نُسخة"),
    (r"(?<!\w)([وبفلك]?)النسخة(?!\w)", r"\1النُّسخة"),
    (r"(?<!\w)([وبفلك]?)تجربة(?!\w)", r"\1تَجرِبة"),
    (r"(?<!\w)([وف]?)تطلق(?!\w)", r"\1تُطلِق"),
    (r"(?<!\w)([وف]?)تختبر(?!\w)", r"\1تَختَبِر"),
    (r"(?<!\w)([وبفلك]?)مستشعر(?!\w)", r"\1مُستَشعِر"),
    (r"(?<!\w)([وبفلك]?)مدمجة(?!\w)", r"\1مُدمَجة"),
    (r"(?<!\w)([وبفلك]?)محدثة(?!\w)", r"\1مُحدَّثة"),
    (r"(?<!\w)([وبفلك]?)مخصص(?!\w)", r"\1مُخصَّص"),
    (r"(?<!\w)([وبفلك]?)مخصصة(?!\w)", r"\1مُخصَّصة"),
    (r"(?<!\w)([وبفلك]?)مطور(?!\w)", r"\1مُطوَّر"),
    (r"(?<!\w)([وبفلك]?)مطورة(?!\w)", r"\1مُطوَّرة"),
    (r"(?<!\w)([وبفلك]?)منافس(?!\w)", r"\1مُنافِس"),
    (r"(?<!\w)([وبفلك]?)منافسة(?!\w)", r"\1مُنافَسة"),
    (r"(?<!\w)([وبفلك]?)مقارنة(?!\w)", r"\1مُقارَنة"),
    (r"(?<!\w)([وبفلك]?)قفزة(?!\w)", r"\1قَفزة"),
    (r"(?<!\w)([وبفلك]?)نقلة(?!\w)", r"\1نَقلة"),
    (r"(?<!\w)([وبفلك]?)دقة(?!\w)", r"\1دِقّة"),
    (r"(?<!\w)([وبفلك]?)تغيير(?!\w)", r"\1تَغيير"),
    (r"(?<!\w)([وبفلك]?)تطوير(?!\w)", r"\1تَطوير"),
    (r"(?<!\w)([وبفلك]?)تحسين(?!\w)", r"\1تَحسين"),
    (r"(?<!\w)([وبفلك]?)تحديث(?!\w)", r"\1تَحديث"),
    (r"(?<!\w)([وبفلك]?)إشعارات(?!\w)", r"\1إِشعارات"),
    (r"(?<!\w)([وبفلك]?)المستخدم(?!\w)", r"\1المُستَخدِم"),
    (r"(?<!\w)([وبفلك]?)المستخدمين(?!\w)", r"\1المُستَخدِمين"),
    (r"(?<!\w)للمستخدمين(?!\w)", "لِلمُستَخدِمين"),
]
_COMPILED_AR_TTS = [(re.compile(pat, re.IGNORECASE), rep) for pat, rep in _AR_TTS_REPLACEMENTS]

# Strip emojis / decorative symbols before sending to TTS
_TTS_NOISE_RE = re.compile(r"[#*_~`•▪▸►◆★☆✨🔥🚀⚡🎬📱💻🎮📷🏆💡🔔✅❌⚠️]+")


def prepare_tts_text(text, voice=""):
    """Make Arabic TTS pronounce technical terms, units, and ambiguous Arabic words naturally."""
    s = re.sub(r"\s+", " ", (text or "").strip())
    if not s:
        return s
    s = re.sub(r"<[^>]+>", " ", s)
    s = _TTS_NOISE_RE.sub(" ", s)
    s = re.sub(r"\s*[|—–]\s*", "، ", s)
    s = re.sub(r"\s*/\s*", " أو ", s)

    is_ar = (voice or "").lower().startswith("ar") or bool(re.search(r"[\u0600-\u06FF]", s))
    if not is_ar:
        return re.sub(r"\s+", " ", s).strip()

    if str(voice or "").lower().startswith("en"):
        return re.sub(r"\s+", " ", s).strip()
    for rx, rep in _COMPILED_AR_TTS:
        s = rx.sub(rep, s)
    s = re.sub(r"دولار\s+دولار", "دولار", s)
    return re.sub(r"\s+", " ", s).strip()


def log(msg=""):
    print(msg, flush=True)


def die(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(code)


def parse_size(s, what="size"):
    m = re.fullmatch(r"(\d+)[xX](\d+)", s.strip())
    if not m:
        die(f"bad {what} '{s}', expected WIDTHxHEIGHT e.g. 1080x1920")
    return int(m.group(1)), int(m.group(2))


def parse_bool(v, default=True):
    if v is None or v == "":
        return default
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() not in ("0", "false", "no", "off")


ANDROID_NODE_PATCH = """Object.defineProperty(process, 'platform', {value: 'linux'});
try { require('os').platform = () => 'linux'; } catch (e) {}
"""


def setup_env():
    if "PLAYWRIGHT_NODEJS_PATH" not in os.environ:
        node = shutil.which("node")
        if node and "com.termux" in node:
            os.environ["PLAYWRIGHT_NODEJS_PATH"] = node

    if IS_ANDROID:
        patch = PROJECT_DIR / "_node_android_patch.js"
        if not patch.exists():
            patch.write_text(ANDROID_NODE_PATCH, encoding="utf-8")
        opts = os.environ.get("NODE_OPTIONS", "")
        if str(patch) not in opts:
            os.environ["NODE_OPTIONS"] = f"{opts} --require {patch}".strip()


def find_chromium(cli_path=None):
    if os.environ.get("USE_PLAYWRIGHT_CHROMIUM") == "1" and not cli_path:
        return None

    cands = [cli_path, os.environ.get("CHROMIUM_PATH")]
    for n in ("chromium", "chromium-browser", "google-chrome",
              "google-chrome-stable", "chrome"):
        cands.append(shutil.which(n))
    prefix = os.environ.get("PREFIX", "")
    if prefix:
        cands += [f"{prefix}/bin/chromium", f"{prefix}/lib/chromium/chrome",
                  f"{prefix}/lib/chromium/chromium"]
    for c in cands:
        if c and Path(c).exists() and os.access(c, os.X_OK):
            return str(c)
    return None


def need_tool(name):
    if not shutil.which(name):
        die(f"'{name}' not found in PATH. Install it (Ubuntu: sudo apt install ffmpeg | Termux: pkg install ffmpeg).")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise RuntimeError(f"ffprobe could not read duration of {path}: {r.stderr}")


def resolve_html(arg):
    if not arg:
        p = TEMPLATE_HTML
    else:
        arg = arg.strip().strip("'\\\"")
        p = Path(os.path.expanduser(arg))
        if p.is_dir():
            p = p / "index.html"

    if not p.is_file():
        die(f"HTML file not found: {p}")
    return p.resolve()


def unique_path(p):
    p = Path(p)
    if not p.exists():
        return p
    i = 2
    while True:
        q = p.with_name(f"{p.stem}_{i}{p.suffix}")
        if not q.exists():
            return q
        i += 1


async def launch(pw, exe):
    kw = {"headless": True, "args": CHROMIUM_ARGS}
    if exe:
        kw["executable_path"] = exe
    return await pw.chromium.launch(**kw)


def _norm_words(text):
    clean = re.sub(r"[\u064B-\u065F\u0670]", "", text or "")
    clean = re.sub(r"[^\w\u0600-\u06FF]+", " ", clean).strip().lower()
    return clean.split()


def join_beat_texts(beats):
    parts = []
    for raw in beats:
        s = re.sub(r"\s+", " ", (raw or "").strip())
        if not s:
            continue
        if s[-1] not in ".!?؟،؛:":
            s += "."
        parts.append(s)
    return " ".join(parts)


def compute_beat_times(beats, speech_dur, boundaries):
    """Compute exact reveal timestamp (in seconds) for each [data-say] beat."""
    n = len(beats)
    if n == 0:
        return []
    if n == 1:
        return [0.0]

    if boundaries:
        word_events = []
        for offset_sec, btext in boundaries:
            bwords = _norm_words(btext)
            if not bwords:
                continue
            for idx, w in enumerate(bwords):
                word_events.append((offset_sec + idx * 0.22, w))

        beat_word_counts = [max(1, len(_norm_words(b))) for b in beats]
        total_beat_words = sum(beat_word_counts)

        if len(word_events) >= max(2, int(total_beat_words * 0.50)):
            times = [0.0]
            cum_words = 0
            scale = len(word_events) / max(1, total_beat_words)
            for b_idx in range(1, n):
                cum_words += beat_word_counts[b_idx - 1]
                target_ev_idx = min(len(word_events) - 1, int(round(cum_words * scale)))
                first_w = (_norm_words(beats[b_idx]) or [""])[0]
                chosen_t = word_events[target_ev_idx][0]
                if first_w:
                    lo = max(0, target_ev_idx - 4)
                    hi = min(len(word_events), target_ev_idx + 5)
                    for k in range(lo, hi):
                        if word_events[k][1] == first_w:
                            chosen_t = word_events[k][0]
                            break
                t_val = max(times[-1] + 0.30, chosen_t - 0.09)
                t_val = min(t_val, max(0.40, speech_dur - 0.30))
                times.append(round(t_val, 3))
            return times

    weights = [max(6, len(re.sub(r"\s+", "", b or ""))) for b in beats]
    total_w = sum(weights) or 1
    times = [0.0]
    acc = 0
    for b_idx in range(1, n):
        acc += weights[b_idx - 1]
        t_val = (acc / total_w) * speech_dur - 0.08
        t_val = max(times[-1] + 0.30, t_val)
        t_val = min(t_val, max(0.40, speech_dur - 0.30))
        times.append(round(t_val, 3))
    return times


META_JS = """() => {
  const o = {};
  document.querySelectorAll('meta[name^="motion:"]').forEach(m => {
    o[m.getAttribute('name').slice(7)] = m.getAttribute('content');
  });
  return o;
}"""

SCENES_JS = """([sel, nsel]) => {
  const nodes = [...document.querySelectorAll(sel)];
  return nodes.map((el, i) => {
    const beatEls = [...el.querySelectorAll('[data-say]')];
    const beats = [];
    const beatSfx = [];
    const beatAnim = [];
    beatEls.forEach(b => {
      const txt = (b.getAttribute('data-say') || '').replace(/\\s+/g, ' ').trim();
      if (txt) {
        beats.push(txt);
        beatSfx.push((b.getAttribute('data-sfx') || '').trim());
        beatAnim.push((b.getAttribute('data-anim') || '').trim());
      }
    });
    let narr = el.getAttribute('data-narration');
    if (narr === null) {
      const n = el.querySelector(nsel);
      narr = n ? n.textContent : '';
    }
    const num = v => (v === undefined || v === '' ? null : parseFloat(v));
    return {
      index: i,
      beats,
      beatSfx,
      beatAnim,
      sceneSfx: (el.getAttribute('data-sfx') || '').trim(),
      narration: (narr || '').replace(/\\s+/g, ' ').trim(),
      minDuration: num(el.dataset.minDuration),
      duration: num(el.dataset.duration),
      hold: num(el.dataset.hold),
      voice: el.dataset.voice || '',
      rate: el.dataset.rate || '',
      lang: el.getAttribute('lang') || el.dataset.lang || ''
    };
  });
}"""

INSTALL_JS = """([sel]) => {
  const cl = p => Math.max(0, Math.min(1, p));
  const easeOut = p => 1 - Math.pow(1 - cl(p), 3);
  const outBack = (p, s = 1.65) => {
    const x = cl(p) - 1;
    return 1 + (s + 1) * x * x * x + s * x * x;
  };

  const AUTO_ANIMS = ['top', 'right', 'left', 'bottom', 'pop', 'tilt'];

  const applyEntrance = (el, raw, kind, settledScale = 1.0, settledOpacity = 1.0) => {
    const k = (kind || 'bottom').toLowerCase();
    if (raw <= 0) {
      el.style.opacity = '0';
      if (k === 'right') el.style.transform = 'translateX(130px) rotate(3deg) scale(0.92)';
      else if (k === 'left') el.style.transform = 'translateX(-130px) rotate(-3deg) scale(0.92)';
      else if (k === 'top') el.style.transform = 'translateY(-68px) scale(0.90)';
      else if (k === 'pop') el.style.transform = 'scale(0.62)';
      else if (k === 'slam') el.style.transform = 'scale(1.30)';
      else if (k === 'tilt') el.style.transform = 'perspective(900px) rotateX(20deg) translateY(36px) scale(0.90)';
      else el.style.transform = 'translateY(52px) scale(0.88)';
      return;
    }
    if (raw >= 1) {
      el.style.opacity = String(settledOpacity);
      el.style.transform = Math.abs(settledScale - 1.0) > 0.002 ? `scale(${settledScale.toFixed(4)})` : 'none';
      return;
    }

    const op = easeOut(Math.min(1, raw * 1.6)) * settledOpacity;
    el.style.opacity = String(op);

    if (k === 'right') {
      const p = outBack(raw, 1.45);
      el.style.transform = `translateX(${((1 - p) * 130).toFixed(2)}px) rotate(${((1 - p) * 3).toFixed(2)}deg) scale(${(0.92 + (settledScale - 0.92) * p).toFixed(4)})`;
    } else if (k === 'left') {
      const p = outBack(raw, 1.45);
      el.style.transform = `translateX(${(-(1 - p) * 130).toFixed(2)}px) rotate(${(-(1 - p) * 3).toFixed(2)}deg) scale(${(0.92 + (settledScale - 0.92) * p).toFixed(4)})`;
    } else if (k === 'top') {
      const p = outBack(raw, 1.5);
      el.style.transform = `translateY(${(-(1 - p) * 68).toFixed(2)}px) scale(${(0.90 + (settledScale - 0.90) * p).toFixed(4)})`;
    } else if (k === 'pop') {
      const p = outBack(raw, 1.9);
      el.style.transform = `scale(${(0.62 + (settledScale - 0.62) * p).toFixed(4)})`;
    } else if (k === 'slam') {
      const p = easeOut(Math.min(1, raw * 1.4));
      let sc = 1.30 - (1.30 - settledScale) * p;
      if (raw > 0.70) {
        const dt = (raw - 0.70) / 0.30;
        sc = settledScale + 0.04 * Math.exp(-dt * 4) * Math.cos(dt * Math.PI * 2);
      }
      el.style.transform = `scale(${sc.toFixed(4)})`;
    } else if (k === 'tilt') {
      const p = outBack(raw, 1.35);
      el.style.transform = `perspective(900px) rotateX(${((1 - p) * 20).toFixed(2)}deg) translateY(${((1 - p) * 36).toFixed(2)}px) scale(${(0.90 + (settledScale - 0.90) * p).toFixed(4)})`;
    } else {
      const p = outBack(raw, 1.65);
      el.style.transform = `translateY(${((1 - p) * 52).toFixed(2)}px) scale(${(0.88 + (settledScale - 0.88) * p).toFixed(4)})`;
    }
  };

  // Build an instant, 100%-opaque Frame-0 Cover Thumbnail card inheriting the page theme
  window.__mSetupCover = (coverTitle, coverBadge, coverSub, coverDir = 'rtl') => {
    const existing = document.getElementById('__m-cover-overlay');
    if (existing) existing.remove();

    const firstScene = document.querySelector(sel);
    const h1Text = firstScene && firstScene.querySelector('h1')
      ? firstScene.querySelector('h1').textContent.trim()
      : '';
    const titleText = (coverTitle || h1Text || document.title || 'ملخص تقني سريع').trim();
    const badgeText = (coverBadge || 'ملخص سريع').trim();
    const subText = (coverSub || 'شاهد التفاصيل الكاملة في دقيقة').trim();

    // Clone the first scene's hero visual (<svg> or <img>) for instant topic recognition
    let visualNode = null;
    if (firstScene) {
      const hero = firstScene.querySelector('[data-hero] svg, [data-hero] img, .hero-visual svg, .hero-visual img, svg, img');
      if (hero) {
        visualNode = hero.cloneNode(true);
        visualNode.style.opacity = '1';
        visualNode.style.transform = 'none';
        if (visualNode.tagName.toLowerCase() === 'svg') {
          visualNode.style.width = '240px';
          visualNode.style.height = '240px';
          visualNode.style.maxWidth = '260px';
          visualNode.style.maxHeight = '260px';
        } else {
          visualNode.style.width = '180px';
          visualNode.style.height = '180px';
          visualNode.style.objectFit = 'contain';
        }
      }
    }

    const overlay = document.createElement('div');
    overlay.id = '__m-cover-overlay';
    overlay.setAttribute('dir', coverDir || 'rtl');
    if (window.innerWidth > window.innerHeight) overlay.classList.add('__m-cover-land');
    overlay.innerHTML = `
      <div class="__m-cover-glow"></div>
      <div class="__m-cover-card">
        <div class="__m-cover-badge"></div>
        <div class="__m-cover-visual"></div>
        <h1 class="__m-cover-title"></h1>
        <div class="__m-cover-divider"></div>
        <div class="__m-cover-sub"></div>
      </div>
    `;
    overlay.querySelector('.__m-cover-badge').textContent = badgeText;
    overlay.querySelector('.__m-cover-title').textContent = titleText;
    overlay.querySelector('.__m-cover-sub').textContent = subText;
    const visBox = overlay.querySelector('.__m-cover-visual');
    if (visualNode) {
      visBox.appendChild(visualNode);
    } else {
      visBox.innerHTML = '<div class="__m-cover-play">▶</div>';
    }
    document.body.appendChild(overlay);
    window.__mCoverEl = overlay;
    return true;
  };

  window.__mCoverSeek = (t, dur) => {
    const el = window.__mCoverEl;
    if (!el) return false;
    if (t >= dur) {
      el.style.display = 'none';
      return false;
    }
    el.style.display = 'flex';
    const fadeDur = Math.min(0.16, dur * 0.35);
    const holdEnd = dur - fadeDur;
    if (t <= holdEnd) {
      el.style.opacity = '1';
      el.style.transform = 'scale(1)';
      return t === 0; // Frame 0 renders once, remaining hold frames reuse static frame!
    }
    const p = easeOut((t - holdEnd) / Math.max(0.01, fadeDur));
    el.style.opacity = String((1 - p).toFixed(4));
    el.style.transform = `scale(${(1 + 0.06 * p).toFixed(4)})`;
    return true;
  };

  window.__mScene = (i, dur, beatTimes) => {
    if (window.__mCoverEl) {
      window.__mCoverEl.style.display = 'none';
    }
    window.__mDur = dur;
    window.__mSceneIdx = i;
    window.__mBeatTimes = Array.isArray(beatTimes) ? beatTimes : [];
    document.documentElement.style.setProperty('--scene-dur', String(dur));
    let activeEl = null;
    document.querySelectorAll(sel).forEach((el, k) => {
      if (k === i) {
        el.removeAttribute('data-m-off');
        activeEl = el;
      } else {
        el.setAttribute('data-m-off', '1');
      }
    });
    window.__mActiveEl = activeEl;
    window.__mBeatEls = activeEl ? [...activeEl.querySelectorAll('[data-say]')] : [];
    window.__mHeroEls = activeEl
      ? [...activeEl.querySelectorAll('[data-hero], .hero-visual, .scene-emblem')].filter(el => !el.hasAttribute('data-say'))
      : [];
    return new Promise(r => requestAnimationFrame(() =>
      requestAnimationFrame(() => r(true))));
  };

  window.__mSeek = (t, i) => {
    let busy = false;
    const dur = window.__mDur || 8.0;
    const scIdx = typeof window.__mSceneIdx === 'number' ? window.__mSceneIdx : i;
    const activeEl = window.__mActiveEl;
    const beatEls = window.__mBeatEls || [];
    const heroEls = window.__mHeroEls || [];
    const beatTimes = window.__mBeatTimes || [];

    for (const a of document.getAnimations()) {
      try {
        a.pause();
        a.currentTime = t * 1000;
        const end = a.effect ? a.effect.getComputedTiming().endTime : 0;
        if (end !== Infinity && end > t * 1000) busy = true;
      } catch (e) {}
    }

    if (beatEls.length > 0 && beatTimes.length === beatEls.length && activeEl) {
      const exitDur = 0.18;
      if (t >= dur - exitDur) {
        const ep = easeOut((t - (dur - exitDur)) / exitDur);
        activeEl.style.opacity = String(1 - ep);
        const mode = scIdx % 4;
        if (mode === 1) {
          activeEl.style.transform = `translateX(${(-ep * 70).toFixed(2)}px) scale(${(1 - 0.02 * ep).toFixed(4)})`;
        } else if (mode === 2) {
          activeEl.style.transform = `translateX(${(ep * 70).toFixed(2)}px) scale(${(1 - 0.02 * ep).toFixed(4)})`;
        } else if (mode === 3) {
          activeEl.style.transform = `scale(${(1 + 0.035 * ep).toFixed(4)})`;
        } else {
          activeEl.style.transform = `translateY(${(-ep * 28).toFixed(2)}px) scale(${(1 - 0.02 * ep).toFixed(4)})`;
        }
        busy = true;
      } else {
        activeEl.style.opacity = '1';
        activeEl.style.transform = 'none';
      }

      const heroDur = 0.26;
      heroEls.forEach((hel, hIdx) => {
        const ht = 0.04 + hIdx * 0.06;
        const hAnim = hel.getAttribute('data-anim') || (hIdx % 2 === 0 ? 'pop' : 'top');
        if (scIdx === 0 && t <= 0.001) {
          applyEntrance(hel, 1, hAnim);
        } else if (t < ht) {
          applyEntrance(hel, 0, hAnim);
          busy = true;
        } else if (t <= ht + heroDur) {
          applyEntrance(hel, (t - ht) / heroDur, hAnim);
          busy = true;
        } else {
          applyEntrance(hel, 1, hAnim);
        }
      });

      let curBeatIdx = 0;
      for (let b = 0; b < beatTimes.length; b++) {
        if (t >= beatTimes[b]) curBeatIdx = b;
      }

      const animDur = 0.24;
      const subDelay = 0.06;
      const subDur = 0.20;

      beatEls.forEach((el, idx) => {
        const bt = beatTimes[idx] || 0;
        const explicitAnim = (el.getAttribute('data-anim') || '').trim();
        const kind = explicitAnim || (idx === 0 ? (scIdx % 2 === 0 ? 'top' : 'pop') : AUTO_ANIMS[(scIdx * 2 + idx) % AUTO_ANIMS.length]);
        const isCurrent = (idx === curBeatIdx);
        const isPast = (idx < curBeatIdx);

        const tag = (el.tagName || '').toLowerCase();
        const isHeading = (idx === 0) || tag === 'h1' || tag === 'h2' || tag === 'h3' || tag === 'header' || el.classList.contains('scene-header') || el.classList.contains('header');

        if (!isHeading && isCurrent && t >= bt) {
          el.classList.add('m-beat-active');
          el.classList.remove('m-beat-past');
        } else if (!isHeading && isPast) {
          el.classList.remove('m-beat-active');
          el.classList.add('m-beat-past');
        } else {
          el.classList.remove('m-beat-active', 'm-beat-past');
        }

        const targetScale = isHeading ? 1.0 : (isCurrent ? 1.022 : 0.992);
        const targetOp = isHeading ? 1.0 : (isCurrent ? 1.0 : 0.88);

        if (scIdx === 0 && idx === 0 && t <= 0.001) {
          applyEntrance(el, 1, kind, targetScale, targetOp);
        } else if (t < bt) {
          applyEntrance(el, 0, kind, targetScale, targetOp);
        } else if (t <= bt + animDur) {
          applyEntrance(el, (t - bt) / animDur, kind, targetScale, targetOp);
          busy = true;
        } else {
          const nextBt = beatTimes[idx + 1];
          if (!isHeading && nextBt !== undefined && t >= nextBt && t <= nextBt + animDur) {
            const sp = easeOut((t - nextBt) / animDur);
            const sc = 1.022 + (0.992 - 1.022) * sp;
            const op = 1.0 + (0.88 - 1.0) * sp;
            el.style.opacity = String(op.toFixed(4));
            el.style.transform = `scale(${sc.toFixed(4)})`;
            busy = true;
          } else {
            applyEntrance(el, 1, kind, targetScale, targetOp);
          }
        }

        const subs = el.querySelectorAll('.beat-sub, .seq-svg-part');
        subs.forEach((sub, sIdx) => {
          const st = bt + subDelay + sIdx * 0.07;
          const sAnim = (sub.getAttribute('data-anim') || (sIdx % 2 === 0 ? 'right' : 'bottom')).trim();
          if (t < st) {
            applyEntrance(sub, 0, sAnim);
          } else if (t <= st + subDur) {
            applyEntrance(sub, (t - st) / subDur, sAnim);
            busy = true;
          } else {
            applyEntrance(sub, 1, sAnim);
          }
        });
      });

      if (typeof window.__simSeek === 'function') {
        try {
          const simBusy = window.__simSeek(t, scIdx, dur, beatTimes);
          if (simBusy !== false) busy = true;
        } catch (e) {}
      }
      return busy;
    }

    if (typeof window.motionSeek === 'function') {
      const mBusy = window.motionSeek(t, i, dur);
      if (mBusy !== false) busy = true;
    }
    return busy;
  };
  return true;
}"""

ENGINE_CSS = """
[data-m-off]{display:none !important}
.narration,[data-role='narration'],narration{display:none !important}
html,body{margin:0;overflow:hidden !important}
.scene,[data-scene]{overflow:hidden !important;will-change:transform,opacity}
[data-say],[data-hero],.hero-visual,.scene-emblem{will-change:transform,opacity}
.ltr,.ltr-num,[dir="ltr"]{direction:ltr !important;unicode-bidi:isolate !important;display:inline-block}
[data-say].m-beat-active{box-shadow:0 14px 34px rgba(0,0,0,0.24) !important}
h1[data-say].m-beat-active,h2[data-say].m-beat-active,h3[data-say].m-beat-active,header[data-say].m-beat-active,.scene-header[data-say].m-beat-active,.header[data-say].m-beat-active{box-shadow:none !important}

#__m-cover-overlay{
  position:fixed;inset:0;width:100vw;height:100vh;z-index:99999;
  display:flex;align-items:center;justify-content:center;
  padding:90px 85px 210px 85px;box-sizing:border-box;
  background:var(--bg, #0b1220);color:var(--text, #ffffff);
  font-family:'Alexandria','IBM Plex Sans Arabic','Noto Sans Arabic',sans-serif;
  overflow:hidden;will-change:transform,opacity;
}
.__m-cover-glow{
  position:absolute;width:820px;height:820px;border-radius:50%;
  background:radial-gradient(circle, var(--accent, #e26834) 0%, transparent 70%);
  opacity:0.20;top:50%;left:50%;transform:translate(-50%,-52%);pointer-events:none;
}
.__m-cover-card{
  position:relative;z-index:2;width:100%;
  background:var(--surface, #161f33);
  border:3px solid var(--accent, #e26834);
  border-radius:42px;padding:64px 52px;box-sizing:border-box;
  display:flex;flex-direction:column;align-items:center;text-align:center;gap:38px;
  box-shadow:0 32px 80px rgba(0,0,0,0.32);
}
.__m-cover-badge{
  display:inline-flex;align-items:center;justify-content:center;
  background:var(--accent, #e26834);color:#ffffff;
  font-size:34px;font-weight:800;padding:14px 40px;border-radius:999px;
  letter-spacing:0.3px;box-shadow:0 10px 26px rgba(0,0,0,0.22);
}
.__m-cover-visual{
  display:flex;align-items:center;justify-content:center;
  width:290px;height:290px;border-radius:36px;
  background:var(--surface2, rgba(255,255,255,0.06));
  border:2px solid var(--border, rgba(255,255,255,0.14));
  padding:20px;box-sizing:border-box;
}
.__m-cover-play{
  font-size:110px;color:var(--accent, #e26834);line-height:1;
}
.__m-cover-title{
  margin:0;font-size:66px;font-weight:900;line-height:1.28;
  color:var(--text, #ffffff);word-wrap:break-word;
}
.__m-cover-divider{
  width:160px;height:8px;border-radius:999px;
  background:linear-gradient(90deg, var(--accent, #e26834), var(--accent2, #2563eb));
}
.__m-cover-sub{
  font-size:32px;font-weight:600;color:var(--muted, #94a3b8);line-height:1.4;
}
#__m-cover-overlay.__m-cover-land{padding:56px 110px;}
#__m-cover-overlay.__m-cover-land .__m-cover-card{max-width:1360px;padding:48px 64px;gap:24px;}
#__m-cover-overlay.__m-cover-land .__m-cover-visual{width:190px;height:190px;}
#__m-cover-overlay.__m-cover-land .__m-cover-title{font-size:56px;}
"""


async def read_html(html_uri, exe, design):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await launch(pw, exe)
        page = await browser.new_page(
            viewport={"width": design[0], "height": design[1]})
        await page.goto(html_uri, wait_until="load")
        meta = await page.evaluate(META_JS)
        scenes = await page.evaluate(SCENES_JS, [SCENE_SELECTOR, NARRATION_SELECTOR])
        await browser.close()
    return meta, scenes


def pick_voice(sc, cfg):
    if sc["voice"]:
        return sc["voice"]
    lang = sc["lang"].lower()
    if lang.startswith("en"):
        return cfg["en_voice"]
    if lang.startswith("ar"):
        return cfg["voice"]
    text = sc["narration"] or " ".join(sc.get("beats") or [])
    ar = len(re.findall(r"[\u0600-\u06FF]", text))
    la = len(re.findall(r"[A-Za-z]", text))
    return cfg["en_voice"] if la > ar else cfg["voice"]


async def synth(text, voice, rate, out, retries=3, fallback_voice=None):
    try:
        import edge_tts
    except ImportError:
        raise RuntimeError("python module 'edge-tts' is missing. "
                           "Run: pip install edge-tts")

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if fallback_voice is None:
        if str(voice or "").lower().startswith("en"):
            fb_list = ["en-US-ChristopherNeural", "en-US-EricNeural", "en-US-AriaNeural"]
        else:
            fb_list = ["ar-IQ-RanaNeural"]
    else:
        fb_list = [fallback_voice]
    voices = [voice] + [v for v in fb_list if v and v != voice]

    errors = []
    for voice_index, candidate in enumerate(voices):
        attempts = retries if voice_index == 0 else max(2, min(retries, 3))
        if voice_index:
            log(f"  TTS fallback: {voice} unavailable; trying {candidate}")

        for attempt in range(attempts):
            temp_out = out.with_name(
                out.stem + f".attempt{voice_index}_{attempt + 1}" + out.suffix
            )
            temp_out.unlink(missing_ok=True)
            boundaries = []
            try:
                comm = edge_tts.Communicate(text, candidate, rate=rate)
                with temp_out.open("wb") as f:
                    async for chunk in comm.stream():
                        ctype = chunk.get("type")
                        if ctype == "audio":
                            f.write(chunk["data"])
                        elif ctype in ("WordBoundary", "SentenceBoundary"):
                            off = chunk.get("offset")
                            if off is not None:
                                boundaries.append((off / 1e7, chunk.get("text", "")))

                if not temp_out.is_file() or temp_out.stat().st_size <= 1000:
                    raise RuntimeError("empty or incomplete audio returned")

                duration = probe_duration(temp_out)
                if duration <= 0.1:
                    raise RuntimeError(f"invalid audio duration: {duration}")

                temp_out.replace(out)

                if candidate != voice:
                    log(f"  TTS voice switched: {voice} -> {candidate}")
                return candidate, boundaries

            except Exception as e:
                errors.append(
                    f"{candidate} attempt {attempt + 1}/{attempts}: {e}"
                )
                temp_out.unlink(missing_ok=True)
                if attempt + 1 < attempts:
                    await asyncio.sleep(min(8.0, 1.5 * (attempt + 1)))

    raise RuntimeError(
        "edge-tts failed for all voices: " + " | ".join(errors)
    )


def make_silence(dur, out):
    r = run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
             "anullsrc=r=48000:cl=stereo", "-t", f"{dur:.4f}", str(out)])
    if r.returncode:
        raise RuntimeError(r.stderr)


def fit_audio(src, dur, out):
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", "apad",
             "-ar", "48000", "-ac", "2", "-t", f"{dur:.4f}", str(out)])
    if r.returncode:
        raise RuntimeError(r.stderr)


async def build_plan(scenes, cfg, work, no_tts, max_seconds):
    fps = cfg["fps"]
    plan = []
    for sc in scenes:
        item = dict(sc)
        beats = sc.get("beats") or []
        item["narration"] = join_beat_texts(beats) if beats else sc["narration"]
        item["voice_used"] = pick_voice(item, cfg)
        item["rate_used"] = sc["rate"] or cfg["rate"]

        tts_beats = [prepare_tts_text(b, item["voice_used"]) for b in beats] if beats else []
        spoken_text = (
            join_beat_texts(tts_beats)
            if tts_beats
            else prepare_tts_text(sc["narration"], item["voice_used"])
        )

        hold = cfg["hold"] if sc["hold"] is None else sc["hold"]
        floor = max(sc["minDuration"] or 0, sc["duration"] or 0)
        audio_src = None
        boundaries = []

        xtts_beat_times = None
        if spoken_text:
            if no_tts:
                speech = max(1.5, len(spoken_text) / 14.0)
            else:
                used_xtts = False
                speaker_wav = cfg.get("speaker_wav")
                if speaker_wav and xtts_voice is not None:
                    xtts_wav = work / f"scene_{sc['index']:03d}_xtts.wav"
                    try:
                        xtts_lang = "en" if item["voice_used"].lower().startswith("en") else "ar"
                        beats_for_xtts = tts_beats if tts_beats else [spoken_text]
                        log(
                            f"  XTTS-v2 scene {sc['index'] + 1}: {Path(speaker_wav).name} "
                            f"(lang={xtts_lang}, speed={cfg.get('xtts_speed', 1.08)}x, {len(beats_for_xtts)} beats)"
                        )
                        speech, xtts_beat_times = xtts_voice.synth_scene_xtts(
                            beats=beats_for_xtts,
                            speaker_wav=Path(speaker_wav),
                            out_wav=xtts_wav,
                            work_dir=work,
                            scene_idx=sc["index"],
                            language=xtts_lang,
                            speed=cfg.get("xtts_speed", 1.08),
                        )
                        audio_src = xtts_wav
                        item["voice_used"] = f"xtts:{Path(speaker_wav).name}"
                        used_xtts = True
                    except Exception as e:
                        import traceback; log(f"  XTTS-v2 warning ({type(e).__name__}): {e}\n" + traceback.format_exc())

                if not used_xtts:
                    mp3 = work / f"scene_{sc['index']:03d}.mp3"
                    log(
                        f"  TTS scene {sc['index'] + 1}: {item['voice_used']} "
                        f"(rate={item['rate_used']}, {len(beats)} beats)"
                        if beats else
                        f"  TTS scene {sc['index'] + 1}: {item['voice_used']} (rate={item['rate_used']})"
                    )
                    item["voice_used"], boundaries = await synth(
                        spoken_text, item["voice_used"],
                        item["rate_used"], mp3)
                    raw_speech = probe_duration(mp3)
                    audio_src = mp3
                    speech = raw_speech

                    if cfg["trim"] and audio_pro is not None:
                        trimmed_wav = work / f"scene_{sc['index']:03d}_trim.wav"
                        try:
                            new_speech, remapped = audio_pro.trim_tts_and_remap(
                                mp3, trimmed_wav, boundaries=boundaries,
                                max_gap=cfg["trim_gap"], pad=DEF_TRIM_PAD, speed=1.0,
                            )
                            if new_speech > 0.3:
                                audio_src = trimmed_wav
                                speech = new_speech
                                boundaries = remapped
                                saved = max(0.0, raw_speech - new_speech)
                                if saved >= 0.15:
                                    log(f"      dead-air trimmed: {raw_speech:.2f}s -> {new_speech:.2f}s (-{saved:.2f}s)")
                        except Exception as e:
                            log(f"      trim warning (using raw TTS): {e}")

            raw = max(speech + hold, floor)
        else:
            speech = 0.0
            raw = floor or cfg["default_scene"]

        if xtts_beat_times is not None and tts_beats:
            beat_times = xtts_beat_times
        else:
            beat_times = compute_beat_times(tts_beats, speech, boundaries) if tts_beats else []
        if beat_times:
            log(f"      beat sync times: {beat_times}s (speech {speech:.2f}s)")

        frames = max(1, math.ceil(raw * fps - 1e-9))
        item.update(mp3=audio_src, frames=frames, dur=frames / fps, beat_times=beat_times)
        plan.append(item)

    if max_seconds:
        cap = int(max_seconds * fps)
        out, used = [], 0
        for it in plan:
            if used >= cap:
                break
            it["frames"] = min(it["frames"], cap - used)
            it["dur"] = it["frames"] / fps
            used += it["frames"]
            out.append(it)
        plan = out
    return plan


def build_audio(plan, work, cfg, cover_dur=0.0):
    parts = []
    cues = []
    offset = 0.0

    # Prepend crisp cover intro silence + subtle opening whoosh into Scene 1
    if cover_dur > 0.0:
        cover_wav = work / "scene_cover.wav"
        make_silence(cover_dur, cover_wav)
        parts.append(cover_wav)
        if cfg["sfx"] and audio_pro is not None:
            cues.append((max(0.0, cover_dur - 0.14), "whoosh", -15.0))
        offset += cover_dur

    for sc_pos, it in enumerate(plan):
        wav = work / f"scene_{it['index']:03d}.wav"
        if it["mp3"]:
            fit_audio(it["mp3"], it["dur"], wav)
        else:
            make_silence(it["dur"], wav)
        parts.append(wav)

        if cfg["sfx"] and audio_pro is not None:
            if sc_pos > 0:
                sc_sfx = (it.get("sceneSfx") or "").strip().lower()
                if sc_sfx not in ("none", "off", "false", "0"):
                    trans_name = sc_sfx if sc_sfx else ("whoosh" if sc_pos % 2 == 1 else "swipe")
                    cues.append((max(0.0, offset - 0.05), trans_name, -15.5))

            beats = it.get("beats") or []
            beat_sfx = it.get("beatSfx") or []
            beat_anim = it.get("beatAnim") or []
            beat_times = it.get("beat_times") or []
            for b_idx, bt in enumerate(beat_times):
                b_txt = beats[b_idx] if b_idx < len(beats) else ""
                b_ex = beat_sfx[b_idx] if b_idx < len(beat_sfx) else ""
                b_an = beat_anim[b_idx] if b_idx < len(beat_anim) else ""
                picked = audio_pro.pick_beat_sfx(
                    b_idx, sc_pos, text=b_txt, explicit_sfx=b_ex,
                    anim=b_an, total_beats=len(beat_times)
                )
                if picked:
                    name, db = picked
                    t_cue = offset + bt + (0.05 if (sc_pos > 0 and b_idx == 0 and bt < 0.05) else 0.0)
                    cues.append((t_cue, name, db))

        offset += it["dur"]

    lst = work / "audio_list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    voice_raw = work / "audio_voice.wav"
    r = run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", str(lst), "-c", "copy", str(voice_raw)])
    if r.returncode:
        raise RuntimeError(r.stderr)

    if cfg["sfx"] and audio_pro is not None:
        final = work / "audio_master.wav"
        try:
            music_path = cfg.get("music")
            n_mixed = audio_pro.mix_sfx_and_master(
                voice_raw, cues, final,
                sfx_db=cfg.get("sfx_db", 0.0),
                music_path=music_path,
            )
            log(f"      audio_pro: mixed {n_mixed} SFX cues (bubble/pop/whoosh/impact) + loudnorm -14 LUFS")
            return final
        except Exception as e:
            log(f"      audio_pro mix warning (falling back to raw voice): {e}")

    return voice_raw


async def capture(html_uri, plan, audio, out_mp4, cfg, exe, work, cover_frames=0, cover_out=None):
    from playwright.async_api import async_playwright
    W, H = cfg["size"]
    dw, dh = cfg["design"]
    fps = cfg["fps"]
    total = cover_frames + sum(p["frames"] for p in plan)
    ff_log = open(work / "ffmpeg.log", "w")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
         "-i", str(audio), "-map", "0:v", "-map", "1:a",
         "-vf", f"scale={W}:{H}:flags=lanczos,setsar=1",
         "-c:v", "libx264", "-preset", cfg["preset"], "-crf", str(cfg["crf"]),
         "-pix_fmt", "yuv420p", "-r", str(fps),
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4)],
        stdin=subprocess.PIPE, stderr=ff_log)

    t0 = time.time()
    done = 0
    reused = 0
    prev_bytes, prev_busy = None, True
    try:
        async with async_playwright() as pw:
            browser = await launch(pw, exe)
            ctx = await browser.new_context(
                viewport={"width": dw, "height": dh},
                device_scale_factor=W / dw)
            page = await ctx.new_page()
            await page.goto(html_uri, wait_until="load")
            await page.add_style_tag(content=ENGINE_CSS)
            await page.evaluate(INSTALL_JS, [SCENE_SELECTOR])
            await page.evaluate(
                "Promise.all([document.fonts.ready, ...[...document.images]"
                ".map(i => i.decode ? i.decode().catch(() => {}) : 0)])")

            # v3.4 Rolling Slot Replacement + Title-First + Ken Burns hook
            await page.evaluate('\n() => {\n  if (window.__mV34Patched) return;\n  window.__mV34Patched = true;\n\n  const origScene = window.__mScene;\n  const origSeek = window.__mSeek;\n  let activeState = { sc: null, dur: 1, slots: [] };\n\n  const ease = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);\n\n  function applyExit(el, ep, dir) {\n    const k = ease(Math.max(0, Math.min(1, ep)));\n    let tx = 0, ty = 0, sc = 1 - 0.08 * k;\n    if (dir === \'left\') tx = -115 * k;\n    else if (dir === \'right\') tx = 115 * k;\n    else if (dir === \'up\') ty = -95 * k;\n    else if (dir === \'down\') ty = 95 * k;\n    else sc = 1 - 0.25 * k;\n    el.style.opacity = String(Math.max(0, 1 - k * 1.15));\n    el.style.transform = `translate3d(${tx}%, ${ty}%, 0) scale(${sc})`;\n  }\n\n  window.__mScene = (i, dur, beatTimes) => {\n    const res = origScene ? origScene(i, dur, beatTimes) : undefined;\n    const scenes = Array.from(document.querySelectorAll(\'.scene, [data-scene]\'));\n    const sc = scenes[i] || null;\n    const slots = [];\n    if (sc) {\n      const beats = Array.from(sc.querySelectorAll(\'[data-say]\'));\n      const groups = new Map();\n      beats.forEach((el, idx) => {\n        const sid = el.getAttribute(\'data-slot\');\n        if (!sid) return;\n        const bt = Array.isArray(beatTimes) && beatTimes[idx] != null ? beatTimes[idx] : 0;\n        if (!groups.has(sid)) groups.set(sid, []);\n        groups.get(sid).push({ el, bt, exitDir: el.getAttribute(\'data-exit\') || \'left\' });\n      });\n      groups.forEach((items) => {\n        for (let k = 0; k < items.length; k++) {\n          const next = items[k + 1];\n          slots.push({\n            el: items[k].el,\n            bt: items[k].bt,\n            exitAt: next ? next.bt : null,\n            exitDir: items[k].exitDir,\n          });\n        }\n      });\n    }\n    activeState = { sc, dur: Math.max(0.5, dur || 1), slots };\n    return res;\n  };\n\n  window.__mSeek = (t, i) => {\n    const res = origSeek ? origSeek(t, i) : undefined;\n    const { sc, dur, slots } = activeState;\n    if (!sc) return res;\n\n    // 1) Guarantee title / hero is immediately visible on Frame 0 of EVERY scene\n    sc.querySelectorAll(\'[data-hero="1"]\').forEach((h) => {\n      if (t <= 0.05) {\n        h.style.opacity = \'1\';\n        h.style.transform = \'none\';\n      }\n    });\n\n    // 2) Rolling Slot Replacement: when next card in same slot starts speaking, old card swipes out smoothly\n    const exitDur = 0.36;\n    for (const item of slots) {\n      if (item.exitAt !== null && t >= item.exitAt) {\n        const ep = (t - item.exitAt) / exitDur;\n        applyExit(item.el, ep, item.exitDir);\n      }\n    }\n\n    // 2.5) Drive MSVFX (Word Sync, 2.5D Camera, Charts) & Counters on every frame
    if (window.MSVFX && typeof window.MSVFX.seek === 'function') {
      try { window.MSVFX.seek(t, dur); } catch (_) {}
    }
    if (typeof window.__msChartForceSeek === 'function') {
      try { window.__msChartForceSeek(t); } catch (_) {}
    }

    // 3) Smooth deterministic Ken Burns zoom on automatic cinematic backgrounds\n    const p = Math.max(0, Math.min(1, t / dur));\n    sc.querySelectorAll(\'.ken-burns\').forEach((img) => {\n      const s = 1.10 + 0.08 * p;\n      const dy = -1.5 * p;\n      img.style.transform = `scale(${s.toFixed(4)}) translate3d(0, ${dy.toFixed(2)}%, 0)`;\n    });\n\n    return res;\n  };\n}\n')

            # Standalone high-res thumbnail.jpg (ZERO cover frames injected into MP4!)
            if cover_out and cover_frames == 0 and plan:
                first_sc = plan[0]
                await page.evaluate(
                    "([i, d, bt]) => window.__mScene(i, d, bt)",
                    [first_sc["index"], first_sc["dur"], first_sc.get("beat_times", [])],
                )
                await page.evaluate("([t, i]) => window.__mSeek(t, i)", [0.0, first_sc["index"]])
                t_dir = "ltr" if str(cfg.get("cover_dir") or "").lower() == "ltr" else "rtl"
                await page.evaluate(
                    "([title, badge, sub, cdir]) => window.__mSetupCover(title, badge, sub, cdir)",
                    [cfg.get("cover_title", ""), cfg.get("cover_badge", ""), cfg.get("cover_sub", ""), t_dir],
                )
                await page.evaluate("window.__mCoverSeek(0, 1.0)")
                thumb_bytes = await page.screenshot(type="jpeg", quality=94)
                Path(cover_out).parent.mkdir(parents=True, exist_ok=True)
                Path(cover_out).write_bytes(thumb_bytes)
                log(f"      saved standalone thumbnail: {cover_out}")
                await page.evaluate("() => { const e = document.getElementById('__m-cover-overlay'); if (e) e.remove(); }")

            # Optional in-video Frame-0 Cover (disabled when --no-cover is used)
            if cover_frames > 0 and plan:
                first_sc = plan[0]
                await page.evaluate(
                    "([i, d, bt]) => window.__mScene(i, d, bt)",
                    [first_sc["index"], first_sc["dur"], first_sc.get("beat_times", [])],
                )
                # Pre-set Scene 1 at t=0.25 underneath so the cover fades into a ready scene
                await page.evaluate("([t, i]) => window.__mSeek(t, i)", [0.25, first_sc["index"]])
                await page.evaluate(
                    "([title, badge, sub]) => window.__mSetupCover(title, badge, sub)",
                    [cfg.get("cover_title", ""), cfg.get("cover_badge", ""), cfg.get("cover_sub", "")],
                )
                cover_dur = cover_frames / fps
                prev_busy = True
                for k in range(cover_frames):
                    busy = await page.evaluate(
                        "([t, d]) => window.__mCoverSeek(t, d)", [k / fps, cover_dur]
                    )
                    if (not busy) and (not prev_busy) and prev_bytes:
                        data = prev_bytes
                        reused += 1
                    else:
                        data = await page.screenshot(type="jpeg", quality=92)
                    if k == 0 and cover_out:
                        Path(cover_out).parent.mkdir(parents=True, exist_ok=True)
                        Path(cover_out).write_bytes(data)
                        log(f"      saved cover thumbnail: {cover_out}")
                    prev_bytes, prev_busy = data, busy
                    ff.stdin.write(data)
                    done += 1

            for it in plan:
                await page.evaluate(
                    "([i, d, bt]) => window.__mScene(i, d, bt)",
                    [it["index"], it["dur"], it.get("beat_times", [])],
                )
                prev_busy = True
                for k in range(it["frames"]):
                    busy = await page.evaluate(
                        "([t, i]) => window.__mSeek(t, i)", [k / fps, it["index"]])
                    if (not busy) and (not prev_busy) and prev_bytes:
                        data = prev_bytes
                        reused += 1
                    else:
                        data = await page.screenshot(type="jpeg", quality=92)
                    prev_bytes, prev_busy = data, busy
                    ff.stdin.write(data)
                    done += 1
                    if done % fps == 0 or done == total:
                        el = time.time() - t0
                        eta = el / done * (total - done)
                        if IS_ANDROID:
                            print(f"\r  frames {done}/{total} "
                                  f"scene {it['index'] + 1}  ETA {eta:5.0f}s   ",
                                  end="", flush=True)
                        else:
                            print(f"  frames {done}/{total} "
                                  f"(scene {it['index'] + 1}, ETA {eta:.0f}s)",
                                  flush=True)
            await browser.close()
        if IS_ANDROID:
            print()
        if total > 0:
            pct = (reused / total) * 100.0
            log(f"      static-frame optimization: reused {reused}/{total} frames ({pct:.0f}% screenshots skipped)")
        ff.stdin.close()
        rc = ff.wait()
    except BaseException:
        try:
            ff.stdin.close()
        except Exception:
            pass
        ff.kill()
        raise
    finally:
        ff_log.close()
    if rc != 0:
        raise RuntimeError("ffmpeg failed:\n" + (work / "ffmpeg.log").read_text())


def verify(mp4, cfg, expected_dur):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
             "-of", "json", str(mp4)])
    if r.returncode:
        return False, [f"ffprobe failed: {r.stderr}"]
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    msgs, ok = [], True

    def chk(cond, text):
        nonlocal ok
        ok &= bool(cond)
        msgs.append(("PASS " if cond else "FAIL ") + text)

    chk(v, "video stream present")
    chk(a, "audio stream present")
    if v:
        W, H = cfg["size"]
        chk((v["width"], v["height"]) == (W, H),
            f"resolution {v['width']}x{v['height']} (expected {W}x{H})")
        num, den = v["r_frame_rate"].split("/")
        fps = float(num) / float(den)
        chk(abs(fps - cfg["fps"]) < 0.01, f"fps {fps:g} (expected {cfg['fps']})")
        chk(v["codec_name"] == "h264", f"codec {v['codec_name']}")
    dur = float(j["format"]["duration"])
    chk(abs(dur - expected_dur) < 0.35,
        f"duration {dur:.2f}s (expected ~{expected_dur:.2f}s)")
    return ok, msgs


def doctor(args):
    setup_env()
    ok = True

    def line(good, text):
        nonlocal ok
        ok &= good
        log(("[ OK ] " if good else "[FAIL] ") + text)

    line(sys.version_info >= (3, 9), f"python {sys.version.split()[0]} (android={IS_ANDROID})")
    for t in ("ffmpeg", "ffprobe"):
        line(bool(shutil.which(t)), f"{t}: {shutil.which(t)}")
    if shutil.which("ffmpeg"):
        enc = run(["ffmpeg", "-hide_banner", "-encoders"]).stdout
        line("libx264" in enc, "ffmpeg encoder libx264")
        line(" aac " in enc, "ffmpeg encoder aac")
    try:
        import playwright  # noqa
        line(True, "python module: playwright")
    except ImportError:
        line(False, "python module: playwright  (pip install playwright)")
    try:
        import edge_tts  # noqa
        line(True, "python module: edge_tts")
    except ImportError:
        line(False, "python module: edge_tts  (pip install edge-tts)")
        if not args.no_tts:
            ok = False
    log(f"       audio_pro SFX/trim: {'enabled' if audio_pro is not None else 'not available (optional)'}")
    exe = find_chromium(args.chromium)
    log(f"       chromium: {exe or '(Playwright bundled)'}")
    try:
        async def t():
            from playwright.async_api import async_playwright
            async with async_playwright() as pw:
                b = await launch(pw, exe)
                pg = await b.new_page(viewport={"width": 300, "height": 200})
                await pg.set_content("<h1 dir=rtl>مرحبا Hello</h1>")
                png = await pg.screenshot()
                await b.close()
                return len(png)
        n = asyncio.run(t())
        line(n > 500, f"chromium launch + screenshot ({n} bytes)")
    except Exception as e:
        line(False, f"chromium launch failed: {e}")
    if not args.no_tts:
        try:
            tmp = WORK_DIR / "_doctor.mp3"
            WORK_DIR.mkdir(parents=True, exist_ok=True)
            asyncio.run(synth("مرحبا بكم", args.voice or DEF_VOICE, DEF_RATE, tmp))
            d = probe_duration(tmp)
            tmp.unlink(missing_ok=True)
            line(d > 0.25, f"edge-tts {args.voice or DEF_VOICE}: {d:.2f}s audio")
        except Exception as e:
            line(False, f"edge-tts synth failed (internet needed): {e}")
    log("\nRESULT: " + ("all good" if ok else "problems found"))
    return 0 if ok else 1


def parse_args():
    ap = argparse.ArgumentParser(
        description="Convert a designed HTML file into a vertical MP4 video.")
    ap.add_argument("html", nargs="?", help="path to the HTML file")
    ap.add_argument("-o", "--out", help="output mp4 path (never overwrites)")
    ap.add_argument("--cover-out", "--thumb-out", dest="cover_out", help="path to export standalone high-res thumbnail JPEG")
    ap.add_argument("--no-cover", action="store_true", help="disable Frame-0 cover thumbnail card")
    ap.add_argument("--voice", help=f"Arabic voice (default {DEF_VOICE})")
    ap.add_argument("--speaker-wav", help="path to reference WAV for XTTS-v2 voice cloning")
    ap.add_argument("--xtts-speed", type=float, default=1.08, help="XTTS-v2 speech speed (default 1.08)")
    ap.add_argument("--en-voice", dest="en_voice",
                    help=f"voice for English scenes (default {DEF_EN_VOICE})")
    ap.add_argument("--rate", help=f"speech rate e.g. +6%% (default {DEF_RATE.replace('%', '%%')})")
    ap.add_argument("--hold", type=float, help=f"post-scene pause seconds (default {DEF_HOLD})")
    ap.add_argument("--no-trim", action="store_true", help="disable dead-air silence trimming")
    ap.add_argument("--no-sfx", action="store_true", help="disable procedural bubble/whoosh SFX")
    ap.add_argument("--sfx-db", type=float, default=0.0, help="SFX gain offset in dB")
    ap.add_argument("--music", help="optional background music audio file")
    ap.add_argument("--fps", type=int)
    ap.add_argument("--size", help="output size WxH (default 1080x1920)")
    ap.add_argument("--design", help="viewport the HTML was designed for "
                                     "(default 1080x1920)")
    ap.add_argument("--preview", action="store_true",
                    help="fast test render: 540x960 @ 15fps")
    ap.add_argument("--max-seconds", type=float, help="render only first N seconds")
    ap.add_argument("--preset", default="veryfast", help="x264 preset")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--chromium", help="path to chromium executable")
    ap.add_argument("--plan", action="store_true",
                    help="only print the scene plan (no TTS, no render)")
    ap.add_argument("--no-tts", action="store_true",
                    help="TEST ONLY: skip edge-tts, use silent audio")
    ap.add_argument("--keep", action="store_true", help="keep temp work folder")
    ap.add_argument("--check", action="store_true", help="environment check")
    return ap.parse_args()


def _resolve_speaker_wav(cli_val=None):
    if os.environ.get("USE_XTTS", "1").strip().lower() in ("0", "false", "no", "off"):
        return None
    cand = cli_val or os.environ.get("XTTS_SPEAKER_WAV", "").strip()
    if cand:
        p = Path(cand)
        if not p.is_absolute():
            p = PROJECT_DIR / p
        return str(p) if p.is_file() else None
    default_wav = PROJECT_DIR / "assets" / "my_voice.wav"
    return str(default_wav) if default_wav.is_file() else None


def main():
    args = parse_args()
    if args.check:
        sys.exit(doctor(args))
    setup_env()
    need_tool("ffmpeg")
    need_tool("ffprobe")
    html = resolve_html(args.html)
    exe = find_chromium(args.chromium)
    uri = html.as_uri()

    design = parse_size(args.design, "design") if args.design else DEF_DESIGN
    log(f"HTML : {html}")
    log(f"Chromium: {exe or '(Playwright bundled)'}")
    try:
        meta, scenes = asyncio.run(read_html(uri, exe, design))
    except Exception as e:
        die(f"could not open the HTML in Chromium: {e}")
    if not scenes:
        die("no scenes found. Mark each scene with class=\"scene\" "
            "(or a data-scene attribute).")

    def pick(cli, key, default, cast=str):
        v = cli if cli is not None else meta.get(key)
        return cast(v) if v not in (None, "") else default

    size = parse_size(args.size or meta.get("size", "1080x1920"), "size")
    fps = pick(args.fps, "fps", DEF_FPS, int)
    if args.preview:
        size, fps = (540, 960), 15

    meta_rate = (meta.get("rate") or "").strip()
    if args.rate is not None:
        eff_rate = args.rate
    elif meta_rate and meta_rate not in ("+0%", "0%", "+14%", "+15%", "+20%"):
        eff_rate = meta_rate
    else:
        eff_rate = DEF_RATE

    meta_hold = meta.get("hold")
    if args.hold is not None:
        eff_hold = args.hold
    elif meta_hold not in (None, ""):
        eff_hold = min(float(meta_hold), 0.25)
    else:
        eff_hold = DEF_HOLD

    cover_enabled = (not args.no_cover) and parse_bool(meta.get("cover"), True)
    cover_sec = pick(None, "cover-duration", DEF_COVER_SECONDS, float) if cover_enabled else 0.0
    cover_frames = max(0, int(round(cover_sec * fps))) if cover_enabled else 0
    cover_dur = cover_frames / fps

    cfg = dict(
        voice=pick(args.voice, "voice", DEF_VOICE),
        en_voice=pick(args.en_voice, "en-voice", DEF_EN_VOICE),
        rate=eff_rate,
        hold=eff_hold,
        trim=(not args.no_trim) and parse_bool(meta.get("trim"), True),
        trim_gap=pick(None, "trim-gap", DEF_TRIM_GAP, float),
        sfx=(not args.no_sfx) and parse_bool(meta.get("sfx"), True),
        sfx_db=args.sfx_db,
        music=args.music or meta.get("music") or None,
        cover_title=meta.get("title", ""),
        cover_badge=meta.get("badge", "GOLD MARKET TREND" if os.environ.get("XTTS_LANG", "").lower() == "en" else "ملخص تقني سريع"),
        cover_sub=meta.get("subtitle", ""),
        cover_dir=("ltr" if (meta.get("dir", "").lower() == "ltr" or str(pick(args.voice, "voice", DEF_VOICE)).lower().startswith("en")) else "rtl"),
        default_scene=pick(None, "default-duration", DEF_SCENE_SECONDS, float),
        fps=fps, size=size, design=design,
        speaker_wav=_resolve_speaker_wav(args.speaker_wav),
        xtts_speed=float(os.environ.get("XTTS_SPEED", args.xtts_speed)),
        preset=args.preset, crf=args.crf)

    if args.plan:
        log(f"\n{len(scenes)} scene(s) found | voice={cfg['voice']} "
            f"| en={cfg['en_voice']} | rate={cfg['rate']} | cover={cover_dur:.2f}s | trim={cfg['trim']} | sfx={cfg['sfx']}")
        for sc in scenes:
            txt = join_beat_texts(sc["beats"]) if sc.get("beats") else sc["narration"]
            log(f"  [{sc['index'] + 1}] beats={len(sc.get('beats') or [])} "
                f"voice={pick_voice(sc, cfg)} text={txt[:70]!r}")
        return

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    if not args.out:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = WORK_DIR / f"{html.stem}_{stamp}"
    work.mkdir(parents=True, exist_ok=True)
    out = unique_path(Path(os.path.expanduser(args.out))
                      if args.out else OUTPUT_DIR / f"{html.stem}_{stamp}.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)

    cover_out = Path(os.path.expanduser(args.cover_out)) if args.cover_out else out.with_name(out.stem + "_cover.jpg")

    t0 = time.time()
    try:
        log(f"\n[1/4] Narration ({len(scenes)} scenes | rate={cfg['rate']} | hold={cfg['hold']}s | cover={cover_dur:.2f}s)")
        plan = asyncio.run(build_plan(scenes, cfg, work, args.no_tts,
                                      args.max_seconds))
        total_frames = cover_frames + sum(p["frames"] for p in plan)
        log(f"      total {total_frames / cfg['fps']:.2f}s = {total_frames} frames")
        log("[2/4] Audio track + SFX mastering")
        audio = build_audio(plan, work, cfg, cover_dur=cover_dur)
        log(f"[3/4] Rendering {cfg['size'][0]}x{cfg['size'][1]} @ {cfg['fps']}fps")
        asyncio.run(capture(
            uri, plan, audio, out, cfg, exe, work,
            cover_frames=cover_frames,
            cover_out=cover_out if (args.cover_out or cover_frames > 0) else None,
        ))
        log("[4/4] Verifying output")
        ok, msgs = verify(out, cfg, total_frames / cfg["fps"])
        for m in msgs:
            log("      " + m)
    except KeyboardInterrupt:
        die("interrupted", 130)
    except Exception as e:
        log(f"\nFAILED: {e}")
        log(f"(work files kept in {work})")
        sys.exit(1)

    if not args.keep and ok:
        shutil.rmtree(work, ignore_errors=True)
    elif not ok:
        log(f"Temporary files retained for diagnosis: {work}")

    log(f"\n{'DONE' if ok else 'DONE WITH WARNINGS'} in {time.time() - t0:.0f}s")
    log(f"VIDEO: {out}")
    if (args.cover_out or cover_frames > 0) and cover_out.exists():
        log(f"COVER: {cover_out}")
    sys.exit(0 if ok else 2)



def _v34_auto_hydrate_argv():
    try:
        _root = str(Path(__file__).resolve().parent.parent)
        if _root not in sys.path:
            sys.path.insert(0, _root)
        from pipeline.auto_visuals import hydrate_html
        for _idx in range(1, len(sys.argv)):
            _arg = sys.argv[_idx]
            if _arg.lower().endswith((".html", ".htm")) and Path(_arg).is_file():
                _src_p = Path(_arg).resolve()
                from engine.style_system_30 import inject_style_system_into_html
                _styled_html = inject_style_system_into_html(_src_p.read_text(encoding='utf-8'), html_path=_src_p)
                _styled_p = Path(_root) / 'work' / f'{_src_p.stem}_styled30.html'
                _styled_p.parent.mkdir(parents=True, exist_ok=True)
                _styled_p.write_text(_styled_html, encoding='utf-8')
                _new_p = _styled_p
                sys.argv[_idx] = str(_new_p)
                print(f"[auto_visuals] Active HTML -> {_new_p}", flush=True)
                break
    except Exception as _ve:
        print(f"[auto_visuals] warning: {_ve}", flush=True)

if __name__ == "__main__":
    _v34_auto_hydrate_argv()
    main()
