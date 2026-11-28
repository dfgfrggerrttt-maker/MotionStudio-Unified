#!/usr/bin/env python3
"""
auto_editor_v2.py - automated short-form video editor (FFmpeg + Python)

New in v2
  * Arabic: filler/stopword lists, text normalisation, RTL-safe kinetic captions, Arabic font pick
  * Background music with automatic ducking under speech          (--bgm music.mp3)
  * Face-tracking auto-reframe for landscape -> vertical          (--reframe, needs opencv-python)
  * Hook-first: strongest moment copied to the start              (--hook)
  * Alternating cut zoom to hide jump cuts                        (--cut-zoom 0.05)
  * Colour presets + film grain                                   (--grade cinematic|vibrant|moody|clean|none, --grain)
  * Caption styles                                                (--caption-style highlight|word|phrase)
  * Platform presets (safe zones, bitrate, duration warnings)     (--platform tiktok|reels|shorts|youtube)
  * Fast preview render                                           (--preview)
  * Thumbnails (best frames + big text)                           (--thumbnail)
  * Project file with all cut decisions, re-usable                (--project x.project.json)
  * AI sound effects: --sfx-prompts prints ready prompts, --sfx-dir uses the generated files
  * Batch folders, JSON config, NVENC GPU encoding, environment checks

Added in this revision
  * --dry-run (review cuts, edit the project JSON, then --project), --silence-db auto, snap cuts to word tails
  * --mute-words, --title, --logo/--logo-pos/--logo-opacity, --lut, --caption-style karaoke
  * --srt-out (SRT+VTT), --also-no-captions, --font-file, --denoise arnndn --rnn-model
  * adaptive music ducking, transcript cache, --fast / --model auto, --jobs N for batches,
    HEVC/AV1 encoders, per-file error logs, disk-space + audio-level pre-checks, safe-zone overlay in --preview
  * unit tests: test_auto_editor_v2.py

Requirements: ffmpeg (libass; libvidstab optional), Python 3.8+
Optional    : pip install faster-whisper opencv-python

Examples
  python auto_editor_v2.py in.mp4 -o out.mp4 --lang ar --model medium --hook --platform reels
  python auto_editor_v2.py in.mp4 --bgm music.mp3 --grade cinematic --thumbnail
  python auto_editor_v2.py raw_folder/ -o edited_folder/ --config my.json
  python auto_editor_v2.py in.mp4 --preview            # quick low-res check
  python auto_editor_v2.py in.mp4 --project out.project.json   # re-render saved decisions

words.json (for --words): [{"word": "hello", "start": 0.12, "end": 0.40}, ...]  raw timeline
"""
import argparse
import bisect
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from array import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SR = 48000
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm"}


class FFError(RuntimeError):
    pass


class InputError(RuntimeError):
    pass


class EnvError(RuntimeError):
    pass


CACHE = Path.home() / ".cache" / "auto_editor"

# Binaries: override with env vars FFMPEG / FFPROBE (e.g. /data/data/com.termux/files/usr/bin/ffmpeg)
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = os.environ.get("FFPROBE") or shutil.which("ffprobe") or "ffprobe"
_GRAPH_MODE = None
_GRAPH_LOCK = threading.Lock()


def graph_args(name, cwd):
    """How to hand a filter-graph FILE to this FFmpeg build (detected once, by actually trying it):
         slash  : -/filter_complex FILE        (FFmpeg 7+; the only form left in 8/9)
         script : -filter_complex_script FILE  (FFmpeg <= 6)
         inline : -filter_complex "<text>"     (always works; limited by the OS argument-size limit)"""
    global _GRAPH_MODE
    with _GRAPH_LOCK:
        if _GRAPH_MODE is None:
            d = Path(tempfile.mkdtemp(prefix="ae_probe_"))
            (d / "p.txt").write_text("[0:v]null[v]")
            _GRAPH_MODE = "inline"
            for mode, opt in (("slash", "-/filter_complex"), ("script", "-filter_complex_script")):
                r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                                    "nullsrc=s=64x64:d=0.1", opt, "p.txt", "-map", "[v]", "-f", "null", "-"],
                                   cwd=d, capture_output=True, text=True)
                if r.returncode == 0:
                    _GRAPH_MODE = mode
                    break
            shutil.rmtree(d, ignore_errors=True)
    if _GRAPH_MODE == "slash":
        return ["-/filter_complex", name]
    if _GRAPH_MODE == "script":
        return ["-filter_complex_script", name]
    return ["-filter_complex", (Path(cwd) / name).read_text()]


def ffmpeg_version():
    try:
        return subprocess.run([FFMPEG, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    except Exception:
        return "unknown"


# ----------------------------------------------------------------------------- text / language
_DIAC = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_AR = re.compile(r"[\u0600-\u06FF]")


def norm(w):
    w = _DIAC.sub("", w.lower())
    w = re.sub(r"[أإآٱ]", "ا", w).replace("ى", "ي")
    return re.sub(r"[^\w']", "", w)


def _set(s):
    return {norm(x) for x in s.split()}


BASE_FILLERS = _set("um umm uh uhh uhm er erm ah hmm mm mmm mhm eh  اه اها اهه امم اممم ممم ااا")
CTX_FILLERS = _set("like  يعني طيب ايه بص خلاص كده")          # removed only when isolated by a pause
CTX_BIGRAMS = {(norm(a), norm(b)) for a, b in
               [("you", "know"), ("i", "mean"), ("مش", "عارف"), ("كده", "يعني")]}
STOP = _set("""the a an and or but of to in on at for with is are was were be been it this that these those
i you he she we they my your our their so very just really can will would should could have has had do does
did not no yes if then than as by from about into over out up down there here what when where who why how
which because going gonna want need
في من على الى عن مع هذا هذه ذلك هو هي انا انت نحن هم ان كان كانت لا لم لن ما ماذا كيف اين متى لماذا
هل ثم او لكن قد كل بعض ده دي دا اللي""")

SFX_PROMPTS = {
    "card_in  (file name must contain 'card')": "Soft clean UI card slide-in whoosh followed by a subtle gentle bubble pop, "
        "modern minimalist motion graphics sound effect, crisp, high quality, dry studio recording.",
    "click    (file name must contain 'click' or 'pop')": "Minimalist soft digital UI click, gentle wooden marimba pop for "
        "text appearance, clean interface sound effect, short, crisp, no reverb.",
    "swipe    (file name must contain 'swipe' or 'whoosh')": "Fast smooth paper swipe transition sound, clean modern motion "
        "design swoosh, subtle air movement, crisp and snappy.",
}
SFX_EXT = {".wav", ".mp3", ".ogg", ".m4a", ".flac", ".aac"}

PROMPT_EN = "Umm, uh, so, like, you know, I mean, uh... right."
PROMPT_AR = "اممم، اه، يعني، طيب، يعني يعني، خلاص، بص، كده."

PLATFORMS = {
    "tiktok": dict(size=(1080, 1920), margin=600, maxrate="16M", limit=None),
    "reels": dict(size=(1080, 1920), margin=540, maxrate="20M", limit=90),
    "shorts": dict(size=(1080, 1920), margin=500, maxrate="20M", limit=180),
    "youtube": dict(size=(1920, 1080), margin=110, maxrate="25M", limit=None),
}
GRADES = {
    "clean": "unsharp=5:5:0.9:5:5:0.0,eq=contrast=1.14:saturation=1.10:gamma=0.97,"
             "colorbalance=rs=-0.02:bs=0.03:rh=0.03:bh=-0.02",
    "cinematic": "unsharp=5:5:0.8:5:5:0.0,eq=contrast=1.22:saturation=0.95:gamma=0.95:brightness=-0.02,"
                 "colorbalance=rs=-0.05:gs=-0.01:bs=0.07:rh=0.06:bh=-0.05,vignette=PI/6",
    "vibrant": "unsharp=5:5:1.0:5:5:0.0,eq=contrast=1.12:saturation=1.35",
    "moody": "unsharp=5:5:0.7:5:5:0.0,eq=contrast=1.25:saturation=0.8:brightness=-0.05:gamma=0.92,"
             "colorbalance=bs=0.05:bm=0.03:rh=0.02",
    "none": "null",
}


# ----------------------------------------------------------------------------- ffmpeg helpers
def ff(args, cwd=None, analysis=False):
    cmd = [FFMPEG, "-hide_banner", "-y", "-nostats"] + ([] if analysis else ["-loglevel", "error"])
    cmd += [str(a) for a in args]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise FFError("CMD: " + " ".join(cmd)[:1200] + "\n" + r.stderr[-2500:])
    return r.stderr


_filters = None


def has_filter(name):
    global _filters
    if _filters is None:
        _filters = subprocess.run([FFMPEG, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return re.search(rf"\s{name}\s", _filters) is not None


def check_env(a):
    for tool, path in (("ffmpeg", FFMPEG), ("ffprobe", FFPROBE)):
        if not shutil.which(path):
            raise EnvError(f"{tool} not found ({path}); set the {tool.upper()} environment variable")
    need = ["afftdn", "loudnorm", "acompressor", "alimiter", "equalizer", "unsharp", "eq", "colorbalance", "volume"]
    if not a.no_captions or a.title:
        need.append("ass")
    if a.bgm:
        need.append("sidechaincompress")
    if a.reframe:
        need.append("sendcmd")
    if a.lut:
        need.append("lut3d")
    if a.denoise == "arnndn":
        need.append("arnndn")
    missing = [f for f in need if not has_filter(f)]
    if missing:
        raise EnvError("Your FFmpeg build is missing filters: " + ", ".join(missing))


def probe(path):
    try:
        j = json.loads(subprocess.check_output(
            [FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
            text=True, stderr=subprocess.DEVNULL))
        v = next(s for s in j["streams"] if s["codec_type"] == "video")
    except Exception:
        raise InputError(f"{path}: not a readable video file")
    if not any(s["codec_type"] == "audio" for s in j["streams"]):
        raise InputError(f"{path}: no audio stream")
    return float(j["format"]["duration"]), int(v["width"]), int(v["height"])


def audio_stats(src):
    log = ff(["-i", src, "-vn", "-af", "volumedetect", "-f", "null", "-"], analysis=True)
    m = re.search(r"mean_volume: (-?[\d.]+|-inf)", log)
    x = re.search(r"max_volume: (-?[\d.]+|-inf)", log)
    f = lambda r: float(r.group(1)) if r and r.group(1) != "-inf" else -91.0
    return f(m), f(x)


def check_disk(src, tmp):
    need = os.path.getsize(src) * 6 + 300 * 2 ** 20
    free = shutil.disk_usage(tmp).free
    if free < need:
        raise EnvError(f"low disk space: {free / 2**20:.0f} MB free, ~{need / 2**20:.0f} MB needed")


def pick_encoder(choice):
    enc = subprocess.run([FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout

    def ok(name):
        if name not in enc:
            return False
        if "nvenc" in name:
            t = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                                "color=c=black:s=256x256:d=0.1", "-c:v", name, "-f", "null", "-"],
                               capture_output=True)
            return t.returncode == 0
        return True

    if choice == "auto":
        return "h264_nvenc" if ok("h264_nvenc") else "libx264"
    if ok(choice):
        return choice
    print(f"! encoder {choice} unavailable -> falling back to libx264")
    return "libx264"


def enc_args(enc, a, maxrate):
    if enc in ("h264_nvenc", "hevc_nvenc"):
        return ["-c:v", enc, "-preset", "p5", "-rc", "vbr", "-cq", a.crf + 3, "-b:v", 0,
                "-maxrate", maxrate, "-bufsize", "50M"] + (["-tag:v", "hvc1"] if enc == "hevc_nvenc" else [])
    if enc == "libx265":
        return ["-c:v", "libx265", "-preset", a.preset, "-crf", a.crf + 4, "-tag:v", "hvc1",
                "-x265-params", "log-level=error"]
    if enc == "libsvtav1":
        return ["-c:v", "libsvtav1", "-preset", 8, "-crf", a.crf + 12]
    return ["-c:v", enc, "-preset", a.preset, "-profile:v", "high", "-crf", a.crf,
            "-maxrate", maxrate, "-bufsize", "50M"]


# ----------------------------------------------------------------------------- transcription
def resolve_model(a):
    if a.fast:
        return "tiny"
    if a.preview and a.model in ("small", "auto"):
        return "tiny"
    if a.model == "auto":
        return "medium" if a.lang == "ar" else "small"
    return a.model


def transcribe(src, tmp, a):
    model_name = resolve_model(a)
    key = hashlib.sha1(f"{src}|{os.path.getsize(src)}|{os.path.getmtime(src)}|{model_name}|{a.lang}"
                       .encode()).hexdigest()[:20]
    cf = CACHE / f"{key}.json"
    if cf.exists():
        d = json.loads(cf.read_text(encoding="utf-8"))
        print("   transcript loaded from cache")
        return d["words"], d["lang"]
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("! faster-whisper not installed -> no captions / filler removal (pip install faster-whisper)")
        return None
    wav = tmp / "raw16k.wav"
    ff(["-i", src, "-vn", "-ac", "1", "-ar", "16000", wav])
    model = WhisperModel(model_name, compute_type="auto")
    lang = a.lang
    prompt = PROMPT_AR if lang == "ar" else PROMPT_EN if lang == "en" else PROMPT_EN + " " + PROMPT_AR
    segs, info = model.transcribe(str(wav), word_timestamps=True, language=lang, vad_filter=False,
                                  beam_size=a.beam, initial_prompt=prompt)
    words = [{"word": w.word.strip(), "start": float(w.start), "end": float(w.end)}
             for s in segs for w in (s.words or [])]
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        cf.write_text(json.dumps({"words": words, "lang": info.language}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return words, info.language


# ----------------------------------------------------------------------------- cut decisions
def find_removed_words(words, extra=(), min_gap=0.12):
    n = len(words)
    nm = [norm(w["word"]) for w in words]
    fill = BASE_FILLERS | set(extra)
    removed = set()
    gb = lambda i: words[i]["start"] - words[i - 1]["end"] if i > 0 else 9.9
    ga = lambda i: words[i + 1]["start"] - words[i]["end"] if i + 1 < n else 9.9
    for i, t in enumerate(nm):
        if t in fill:
            removed.add(i)
        elif t in CTX_FILLERS and (gb(i) >= min_gap or ga(i) >= min_gap):
            removed.add(i)
        elif i + 1 < n and (t, nm[i + 1]) in CTX_BIGRAMS and (gb(i) >= min_gap or ga(i + 1) >= min_gap):
            removed.update({i, i + 1})
    for i in range(n):                                   # stutters / immediate repeats / retakes
        for size in (4, 3, 2, 1):
            if i + 2 * size <= n and nm[i] and nm[i:i + size] == nm[i + size:i + 2 * size]:
                removed.update(range(i, i + size))
                break
    return removed


def detect_silence(src, db, min_d, dur):
    log = ff(["-i", src, "-vn", "-af", f"silencedetect=noise={db}dB:d={min_d}", "-f", "null", "-"], analysis=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    if len(starts) > len(ends):
        ends.append(dur)
    return [(max(0.0, s), e) for s, e in zip(starts, ends)]


def snap_silences(silences, words, tail=0.08):
    """Never cut into the tail of a word: push a silence's start past any word that ends inside it."""
    if not words:
        return silences
    ends = sorted(w["end"] for w in words)
    out = []
    for s0, e0 in silences:
        lo, hi = bisect.bisect_right(ends, s0), bisect.bisect_left(ends, e0)
        s1 = max(s0, ends[hi - 1] + tail) if hi > lo else s0
        if e0 - s1 > 0.02:
            out.append((s1, e0))
    return out


def build_keep(dur, silences, word_cuts, pad, min_keep=0.12):
    cuts = sorted([(s + pad, e - pad) for s, e in silences if e - s - 2 * pad > 0.02] +
                  [(max(0.0, s), min(dur, e)) for s, e in word_cuts if e > s])
    merged = []
    for s, e in cuts:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    keep, cur = [], 0.0
    for s, e in merged:
        if s - cur >= min_keep:
            keep.append((cur, s))
        cur = max(cur, e)
    if dur - cur >= min_keep:
        keep.append((cur, dur))
    joined = []
    for s, e in keep:                                      # do not make micro-cuts (< 60 ms)
        if joined and s - joined[-1][1] < 0.06:
            joined[-1] = (joined[-1][0], e)
        else:
            joined.append((s, e))
    return joined or [(0.0, dur)]


def score_word(word, kw):
    t = norm(word)
    if not t:
        return 0
    if t in kw:
        return 100 + len(t)
    if any(c.isdigit() for c in t):
        return 50
    if t in STOP:
        return 0
    if len(t) >= (5 if _AR.search(t) else 7):
        return len(t) + (2 if word.rstrip().endswith(("!", "?", "؟")) else 0)
    return 0


def pick_emphasis(words, kw, min_gap=1.3):
    cands = sorted(((score_word(w["word"], kw), i) for i, w in enumerate(words)), reverse=True)
    chosen = []
    for sc, i in cands:
        if sc > 0 and all(abs(words[i]["start"] - words[j]["start"]) >= min_gap for j in chosen):
            chosen.append(i)
    return sorted(chosen)


def choose_hook(words, removed, keep, kw, length=3.2):
    """Copy the strongest moment to the very start (teaser)."""
    live = [w for i, w in enumerate(words) if i not in removed]
    scored = [(score_word(w["word"], kw), w) for w in live]
    scored = [x for x in scored if x[0] > 0]
    if not scored:
        return None
    w = max(scored, key=lambda x: x[0])[1]
    if w["start"] < 4.0:
        return None                                       # already near the start
    for s, e in keep:
        if s <= w["start"] <= e:
            hs = max(s, w["start"] - 0.8)
            he = min(e, hs + length)
            return (hs, he) if he - hs >= 1.5 else None
    return None


# ----------------------------------------------------------------------------- stage 1: cutting
def render_cut(src, keep, fade, out, tmp):
    n = len(keep)
    parts = []
    if n > 1:
        parts.append("[0:v]split=%d%s;" % (n, "".join(f"[vs{i}]" for i in range(n))))
        parts.append("[0:a]asplit=%d%s;" % (n, "".join(f"[as{i}]" for i in range(n))))
        vin, ain = (lambda i: f"[vs{i}]"), (lambda i: f"[as{i}]")
    else:
        vin, ain = (lambda i: "[0:v]"), (lambda i: "[0:a]")
    for i, (s, e) in enumerate(keep):
        d = e - s
        f = min(fade, d / 2)
        parts.append(f"{vin(i)}trim=start={s:.4f}:end={e:.4f},setpts=PTS-STARTPTS[v{i}];")
        parts.append(f"{ain(i)}atrim=start={s:.4f}:end={e:.4f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:st=0:d={f:.4f},afade=t=out:st={max(0, d - f):.4f}:d={f:.4f}[a{i}];")
    parts.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
    (tmp / "cut.txt").write_text("\n".join(parts))
    ff(["-i", src] + graph_args("cut.txt", tmp) + ["-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-c:a", "pcm_s16le", "-ar", SR, out], cwd=tmp)


def seg_offsets(keep):
    offs, acc = [], 0.0
    for s, e in keep:
        offs.append((acc, acc + e - s))
        acc += e - s
    return offs, acc


def remap_words(words, removed, keep):
    items = sorted(((w["start"] + w["end"]) / 2, i) for i, w in enumerate(words) if i not in removed)
    mids = [m for m, _ in items]
    out, acc = [], 0.0
    for s, e in keep:                                      # duplicates (hook) are handled naturally
        for _, i in items[bisect.bisect_left(mids, s):bisect.bisect_right(mids, e)]:
            w = words[i]
            ns = max(acc, acc + w["start"] - s)
            out.append({"word": w["word"], "start": ns, "end": ns + (w["end"] - w["start"])})
        acc += e - s
    out.sort(key=lambda x: x["start"])
    return out


# ----------------------------------------------------------------------------- stage 2: audio
def clean_audio(cut, out, tmp, a):
    dn = "afftdn=nr=12:nf=-30:nt=w"
    if a.denoise == "arnndn" and a.rnn_model:
        shutil.copy(a.rnn_model, tmp / "rnn.rnnn")
        dn = "arnndn=m=rnn.rnnn"
    chain = (f"highpass=f=80,{dn},"
             "equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2.5,"
             "acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3,alimiter=limit=0.89")
    ff(["-i", cut, "-vn", "-af", chain, "-ar", SR, "-ac", 1, out], cwd=tmp)


def mute_audio(inp, out, intervals, tmp, pad=0.02):
    expr = "+".join(f"between(t,{max(0, s - pad):.3f},{e + pad:.3f})" for s, e in intervals)
    ff(["-i", inp, "-af", f"volume=enable='{expr}':volume=0", "-ar", SR, out], cwd=tmp)


def mix_bgm(voice, bgm, out, dur, db, tmp, ratio=6.0):
    mean_db, _ = audio_stats(voice)                       # threshold follows the voice level
    thr = max(0.004, min(0.1, 10 ** ((mean_db - 6) / 20)))
    fo = max(0.0, dur - 1.5)
    g = ("[0:a]aformat=channel_layouts=stereo,asplit=2[vm][vsc];"
         f"[1:a]aformat=channel_layouts=stereo,atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,volume={db}dB,"
         f"afade=t=in:d=1,afade=t=out:st={fo:.3f}:d=1.5[bg];"
         f"[bg][vsc]sidechaincompress=threshold={thr:.4f}:ratio={ratio}:attack=15:release=350[duck];"
         "[vm][duck]amix=inputs=2:duration=first:dropout_transition=0,volume=2[m]")
    ff(["-i", voice, "-stream_loop", "-1", "-i", bgm, "-filter_complex", g, "-map", "[m]",
        "-t", f"{dur:.3f}", "-ar", SR, out], cwd=tmp)


def load_user_sfx(folder, tmp, max_len=1.5):
    """Load AI-generated SFX from a folder. Slots by file name: card -> title entrance,
    swipe/whoosh -> cuts, click/pop -> emphasised words. Returns {slot: [(samples, peak_seconds), ...]}."""
    slots = {"card": [], "whoosh": [], "pop": []}
    for f in sorted(Path(folder).iterdir()):
        if f.suffix.lower() not in SFX_EXT:
            continue
        n = f.stem.lower()
        slot = ("card" if "card" in n else "whoosh" if ("swipe" in n or "whoosh" in n)
                else "pop" if ("click" in n or "pop" in n) else None)
        if not slot:
            print(f"! sfx-dir: '{f.name}' ignored (name needs card / swipe / whoosh / click / pop)")
            continue
        wav = tmp / f"usfx_{len(slots[slot])}_{slot}.wav"
        ff(["-i", f, "-vn", "-ac", 1, "-ar", SR, "-t", max_len, wav], cwd=tmp)
        with wave.open(str(wav), "rb") as w:
            raw = array("h")
            raw.frombytes(w.readframes(w.getnframes()))
        smp = [v / 32768.0 for v in raw]
        pk = max((abs(v) for v in smp), default=0)
        if pk < 1e-4:
            continue
        smp = [v * 0.9 / pk for v in smp]
        peak_t = min(0.5, max(range(len(smp)), key=lambda i: abs(smp[i])) / SR)
        slots[slot].append((smp, peak_t))
    return {k: v for k, v in slots.items() if v}


def make_whoosh():
    n, y1, y2, out = int(SR * 0.42), 0.0, 0.0, []
    random.seed(7)
    for i in range(n):
        x = i / n
        fc = 250 + 5200 * math.sin(math.pi * x ** 1.4)
        k = 1 - math.exp(-2 * math.pi * fc / SR)
        y1 += k * (random.uniform(-1, 1) - y1)
        y2 += k * (y1 - y2)
        out.append(y2 * 3.2 * math.sin(math.pi * x ** 1.6) ** 2)
    return out


def make_pop():
    n, ph, out = int(SR * 0.14), 0.0, []
    for i in range(n):
        t = i / SR
        ph += 2 * math.pi * (380 + 700 * math.exp(-t * 45)) / SR
        out.append(math.sin(ph) * math.exp(-t * 38) * 0.9 + (0.5 if i < 4 else 0.0) * math.exp(-t * 200))
    return out


def render_sfx_track(dur, whoosh_t, pop_t, out, gw, gp, user=None, card_t=()):
    total = int(dur * SR) + SR
    buf = [0.0] * total
    user = user or {}
    synth = {"whoosh": ([(make_whoosh(), 0.26)], gw), "pop": ([(make_pop(), 0.0)], gp)}
    jobs = [("whoosh", whoosh_t, gw), ("pop", pop_t, gp), ("card", card_t, gp)]
    for slot, times, g in jobs:
        sounds = user.get(slot) or (synth[slot][0] if slot in synth else [])
        if not sounds:
            continue
        for n, t in enumerate(times):
            snd, lead = sounds[n % len(sounds)]                # several files per slot are cycled
            st = int(max(0, t - (lead if slot == "whoosh" else 0.0)) * SR)
            for k, v in enumerate(snd):
                if st + k < total:
                    buf[st + k] += v * g
    pcm = array("h", (max(-32767, min(32767, int(v * 32767))) for v in buf))
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def mix_sfx(voice, sfx, out, tmp):
    ff(["-i", voice, "-i", sfx, "-filter_complex",
        "[0:a]aformat=channel_layouts=stereo[a];[1:a]aformat=channel_layouts=stereo[b];"
        "[a][b]amix=inputs=2:duration=first:dropout_transition=0,volume=2[m]",
        "-map", "[m]", "-ar", SR, out], cwd=tmp)


def loudnorm(inp, out, tmp, target=-14.0, tp=-1.5, lra=11.0):
    base = f"loudnorm=I={target}:TP={tp}:LRA={lra}"
    log = ff(["-i", inp, "-af", base + ":print_format=json", "-f", "null", "-"], cwd=tmp, analysis=True)
    try:
        m = json.loads(re.findall(r"\{[^{}]*\}", log)[-1])
        vals = [m[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")]
        if any(str(v).strip().lower() in ("-inf", "inf", "nan") for v in vals):
            raise ValueError
        second = (base + f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                  f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError, IndexError):
        print("! loudnorm measurement unusable (silence?) -> single-pass fallback")
        second = base
    ff(["-i", inp, "-af", second, "-ar", SR, out], cwd=tmp)


# ----------------------------------------------------------------------------- face reframe
def face_centers(cut, step=0.1):
    try:
        import cv2
    except ImportError:
        print("! opencv-python not installed -> --reframe skipped (pip install opencv-python)")
        return None
    cap = cv2.VideoCapture(str(cut))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    every, n, last, out = max(1, int(round(fps * step))), 0, 0.5, []
    while cap.grab():
        if n % every == 0:
            ok, fr = cap.retrieve()
            if ok:
                small = cv2.resize(fr, (0, 0), fx=0.5, fy=0.5)
                faces = cascade.detectMultiScale(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(40, 40))
                if len(faces):
                    x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
                    last = (x + fw / 2) / small.shape[1]
            out.append((n / fps, last))
        n += 1
    cap.release()
    return out


def write_reframe_cmd(centers, scaled_w, crop_w, path, alpha=0.12, dead=0.03):
    sm, prev, lines, x0 = None, None, [], 0
    for t, c in centers:
        if sm is None:
            sm = c
        elif abs(c - sm) > dead:
            sm += (c - sm) * alpha
        x = int(min(max(sm * scaled_w - crop_w / 2, 0), scaled_w - crop_w))
        x -= x % 2
        if prev is None:
            x0 = x
        if x != prev:
            lines.append(f"{t:.3f} crop@rf x {x};")
            prev = x
    Path(path).write_text("\n".join(lines) + "\n")
    return x0


# ----------------------------------------------------------------------------- captions / zoom
def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def group_phrases(words, max_words=3, max_chars=22, max_gap=0.45):
    phrases, cur = [], []
    for i, w in enumerate(words):
        if cur:
            gap = w["start"] - words[cur[-1]]["end"]
            chars = sum(len(words[j]["word"]) + 1 for j in cur) + len(w["word"])
            if len(cur) >= max_words or gap > max_gap or chars > max_chars or \
                    words[cur[-1]]["word"].endswith((".", "?", "!", ",", "،", "؟", "؛")):
                phrases.append(cur)
                cur = []
        cur.append(i)
    return phrases + ([cur] if cur else [])


def pick_font(requested, arabic):
    if requested:
        return requested
    try:
        fams = {f.strip(): f.strip().lower() for line in
                subprocess.check_output(["fc-list", ":", "family"], text=True).splitlines() for f in line.split(",")}
    except Exception:
        fams = {}
    prefs = (["cairo", "tajawal", "noto sans arabic", "noto naskh arabic", "amiri"] if arabic
             else ["montserrat", "poppins", "inter"]) + ["dejavu sans"]
    for p in prefs:
        for orig, low in fams.items():
            if low == p:
                return orig
    return "Arial" if sys.platform.startswith(("win", "darwin")) else "DejaVu Sans"


def write_ass(words, emphasis, path, font, size, margin_v, W, H, style, arabic, title=""):
    emph = set(emphasis)
    sp, ol, mlr = (0 if arabic else 1), max(3, int(size * 0.077)), int(W * 0.065)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Kinetic,{font},{size},&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,{sp},0,1,{ol},3,2,{mlr},{mlr},{margin_v},1
Style: Karaoke,{font},{size},&H0000D4FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,{sp},0,1,{ol},3,2,{mlr},{mlr},{margin_v},1
Style: Title,{font},{int(size * 0.6)},&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,{max(3, ol - 2)},2,8,{mlr},{mlr},{int(H * 0.12)},1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    SPRING = r"\fscx100\fscy100\t(0,70,\fscx130\fscy130)\t(70,150,\fscx93\fscy93)\t(150,230,\fscx100\fscy100)"
    clean = lambda t: t.replace("{", "(").replace("}", ")").upper().strip(",.;:،؛")
    lines = []

    def add(s, e, txt, st="Kinetic"):
        if e > s:
            lines.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},{st},,0,0,0,,{txt}")

    if title:
        add(0.3, 2.8, r"{\fad(250,250)}" + title.replace("{", "(").replace("}", ")"), "Title")
    if style == "word":
        for i, w in enumerate(words):
            nxt = words[i + 1]["start"] if i + 1 < len(words) and words[i + 1]["start"] - w["end"] < 0.3 else w["end"] + 0.1
            col = r"\c&H76E600&" if i in emph else r"\c&H00D4FF&"
            add(w["start"], nxt, r"{%s\fs%d%s}%s" % (col, int(size * 1.25), SPRING, clean(w["word"])))
    else:
        for ph in group_phrases(words):
            if style == "phrase":
                txt = " ".join((r"{\c&H76E600&}%s{\r}" if j in emph else "%s") % clean(words[j]["word"]) for j in ph)
                add(words[ph[0]]["start"], words[ph[-1]]["end"] + 0.12, r"{\fad(60,0)}" + txt)
            elif style == "karaoke":                       # words fill in sync with the voice (\kf)
                parts = []
                for pos, j in enumerate(ph):
                    end = words[ph[pos + 1]]["start"] if pos + 1 < len(ph) else words[j]["end"]
                    parts.append(r"{\kf%d}%s" % (max(1, round((end - words[j]["start"]) * 100)), clean(words[j]["word"])))
                add(words[ph[0]]["start"], words[ph[-1]]["end"] + 0.12, " ".join(parts), "Karaoke")
            else:                                          # highlight: current word pops
                for pos, k in enumerate(ph):
                    s = words[k]["start"]
                    e = words[ph[pos + 1]]["start"] if pos + 1 < len(ph) else words[k]["end"] + 0.12
                    txt = []
                    for j in ph:
                        raw = clean(words[j]["word"])
                        if j == k and j in emph:
                            txt.append(r"{\c&H76E600&\fs%d%s}%s{\r}" % (int(size * 1.18), SPRING, raw))
                        elif j == k:
                            txt.append(r"{\c&H00D4FF&%s}%s{\r}" % (SPRING, raw))
                        elif j in emph:
                            txt.append(r"{\c&H76E600&}%s{\r}" % raw)
                        else:
                            txt.append(raw)
                    add(s, e, " ".join(txt))
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def write_subs(words, stem):
    """Plain SRT + VTT next to the video (phrases of up to 3 words)."""
    def tc(t, sep):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"
    cues = [(words[p[0]]["start"], words[p[-1]]["end"] + 0.1, " ".join(words[j]["word"] for j in p))
            for p in group_phrases(words)]
    Path(stem + ".srt").write_text("\n".join(f"{n}\n{tc(s, ',')} --> {tc(e, ',')}\n{t}\n"
                                              for n, (s, e, t) in enumerate(cues, 1)), encoding="utf-8")
    Path(stem + ".vtt").write_text("WEBVTT\n\n" + "\n".join(f"{tc(s, '.')} --> {tc(e, '.')}\n{t}\n"
                                                           for s, e, t in cues), encoding="utf-8")


def zoom_expr(words, emphasis, dur, offs, cut_amp, length=1.0):
    amps, terms, last_end = [0.08, 0.12, 0.06, 0.15], [], -1.0
    for n, i in enumerate(emphasis):
        t0 = max(0.0, words[i]["start"] - 0.05)
        if t0 < last_end or t0 + length > dur:
            continue
        # raised-cosine ease: zero velocity at both ends, peak = amp at the middle
        terms.append(f"between(t,{t0:.3f},{t0 + length:.3f})*{amps[n % 4]}*(0.5-0.5*cos(2*PI*(t-{t0:.3f})/{length}))")
        last_end = t0 + length
    if cut_amp > 0:
        terms += [f"between(t,{s:.3f},{e:.3f})*{cut_amp}" for k, (s, e) in enumerate(offs) if k % 2 == 1]
    return ("min(1.15,1+" + "+".join(terms) + ")") if terms else None


def make_thumbs(video, words, emphasis, dur, W, font, stem, count=3):
    items = [(words[i]["start"] + 0.2, words[i]["word"]) for i in emphasis[:count]] or [(dur * 0.3, "")]
    for n, (t, text) in enumerate(items, 1):
        jpg = f"{stem}_thumb{n}.jpg"
        text = re.sub(r"[^\w ]", "", text).upper()
        base = ["-ss", f"{t:.2f}", "-i", video, "-frames:v", 1, "-q:v", 2]
        try:
            if not text:
                raise FFError("no text")
            ff(base + ["-vf", f"drawtext=font='{font}':text='{text}':fontsize={int(W * 0.2)}:fontcolor=white:"
                              f"borderw={int(W * 0.012)}:bordercolor=black:x=(w-text_w)/2:y=h*0.3", jpg])
        except FFError:
            ff(base + [jpg])
        print("   thumbnail ->", jpg)


# ----------------------------------------------------------------------------- one video
def process(src, out, a):
    t0 = time.time()
    tag = Path(src).stem[:14]
    stage = lambda m: print(f"[{tag} {time.time() - t0:5.1f}s] {m}")
    tmpdir = tempfile.TemporaryDirectory(prefix="autoedit_")
    tmp = Path(tmpdir.name)
    dur, _, _ = probe(src)
    check_disk(src, tmp)
    W, H = a.size_w, a.size_h
    k = 0.5 if a.preview else 1
    pw, ph = int(W * k) // 2 * 2, int(H * k) // 2 * 2
    fps = 30 if a.preview else 60
    if a.limit and dur > a.limit * 1.5:
        print(f"! note: source is {dur:.0f}s; {a.platform} limit is {a.limit}s - check the result length")
    kw = {norm(x) for x in a.keywords.split(",") if x.strip()}

    mean_db, peak_db = audio_stats(src)
    if peak_db < -60:
        raise InputError("audio is essentially silent")
    if mean_db < -40:
        print("! very quiet audio - consider re-recording or raising gain")
    db = max(-50.0, min(-28.0, float(round(mean_db - 18)))) if str(a.silence_db) == "auto" else float(a.silence_db)

    # ---- decisions: from a project file, or transcript + silence (run in parallel)
    words, removed, keep, lang = None, set(), None, a.lang
    if a.project:
        P = json.loads(Path(a.project).read_text(encoding="utf-8"))
        words, removed, keep = P["words"], set(P["removed"]), [tuple(x) for x in P["keep"]]
        lang = P.get("lang", lang)
        kw |= {norm(x) for x in P.get("keywords", [])}
        stage("loaded project decisions")
    else:
        with ThreadPoolExecutor(1) as ex:
            silf = ex.submit(detect_silence, src, db, a.silence_min, dur)
            if a.words:
                words = json.loads(Path(a.words).read_text(encoding="utf-8"))
            elif not a.no_transcribe:
                stage("transcribing...")
                res = transcribe(src, tmp, a)
                words, lang = res if res else (None, a.lang)
            sil = silf.result()
        sil = snap_silences(sil, words)
        extra = {norm(x) for x in a.extra_fillers.split(",") if x.strip()}
        removed = find_removed_words(words, extra) if words else set()
        wcuts = [(words[i]["start"], words[i]["end"]) for i in sorted(removed)] if words else []
        keep = build_keep(dur, sil, wcuts, a.keep_pad)
        if a.hook and words:
            hk = choose_hook(words, removed, keep, kw)
            if hk:
                keep = [hk] + keep
                stage(f"hook-first: copied {hk[0]:.1f}-{hk[1]:.1f}s to the start")
        stage(f"{len(removed)} filler/repeat words removed -> {len(keep)} segments (silence {db:.0f} dB)")
        Path(out).with_suffix(".project.json").write_text(json.dumps(
            {"version": 2, "source": src, "lang": lang, "keywords": sorted(kw), "words": words or [],
             "removed": sorted(removed), "keep": keep}, ensure_ascii=False, indent=1), encoding="utf-8")

    offs, new_dur = seg_offsets(keep)
    if a.dry_run:
        for n, (s0, e0) in enumerate(keep, 1):
            print(f"   keep {n:3d}: {s0:7.2f} - {e0:7.2f}  ({e0 - s0:.2f}s)")
        if words:
            print("   removed words:", ", ".join(words[i]["word"] for i in sorted(removed)) or "-")
        print(f"   {dur:.1f}s -> {new_dur:.1f}s | decisions saved to {Path(out).with_suffix('.project.json')}")
        return
    stage(f"{dur:.1f}s -> {new_dur:.1f}s")
    cut = tmp / "cut.mkv"
    render_cut(src, keep, a.fade, cut, tmp)
    cw = remap_words(words, removed, keep) if words else []
    mute = {norm(x) for x in a.mute_words.split(",") if x.strip()}
    mute_iv = []
    for w in cw:
        if mute and norm(w["word"]) in mute:
            mute_iv.append((w["start"], w["end"]))
            w["word"] = "***"
    emphasis = pick_emphasis(cw, kw) if cw else []
    arabic = lang == "ar" or any(_AR.search(w["word"]) for w in cw)

    # ---- audio
    stage("audio: denoise / EQ / compress")
    mixed = tmp / "clean.wav"
    clean_audio(cut, mixed, tmp, a)
    if mute_iv:
        nxt = tmp / "muted.wav"
        mute_audio(mixed, nxt, mute_iv, tmp)
        mixed = nxt
    if a.bgm:
        stage("audio: background music + adaptive ducking")
        nxt = tmp / "bgm_mix.wav"
        mix_bgm(mixed, a.bgm, nxt, new_dur, a.bgm_db, tmp, a.duck_ratio)
        mixed = nxt
    if not a.no_sfx:
        whoosh_t, last = [], -9.0
        for s0, _ in offs[1:]:
            if s0 - last >= 0.8:
                whoosh_t.append(s0)
                last = s0
        pops = [cw[i]["start"] for i in emphasis]
        user_sfx = load_user_sfx(a.sfx_dir, tmp) if a.sfx_dir else {}
        if user_sfx:
            stage("using custom SFX: " + ", ".join(f"{k} x{len(v)}" for k, v in user_sfx.items()))
        card_t = [0.3] if (a.title and "card" in user_sfx) else []
        if whoosh_t or pops or card_t:
            sfx = tmp / "sfx.wav"
            render_sfx_track(new_dur, whoosh_t, pops, sfx, 0.22, 0.30, user_sfx, card_t)
            nxt = tmp / "sfx_mix.wav"
            mix_sfx(mixed, sfx, nxt, tmp)
            mixed = nxt
    final_audio = tmp / "final.wav"
    loudnorm(mixed, final_audio, tmp, a.lufs)

    # ---- video chain
    pre = ""
    if not a.no_stabilize and not a.preview:
        if has_filter("vidstabdetect"):
            stage("video: stabilizing")
            ff(["-i", cut, "-vf", "vidstabdetect=shakiness=5:accuracy=15:result=transforms.trf", "-f", "null", "-"],
               cwd=tmp)
            pre = "vidstabtransform=input=transforms.trf:smoothing=15:zoom=0:optzoom=0,"
        else:
            pre = "deshake=rx=24:ry=24,"
    pre += f"fps={fps},"
    _, sw0, sh0 = probe(cut)
    g = None
    if a.reframe and sw0 / sh0 > (pw / ph) * 1.05:
        stage("video: face tracking")
        centers = face_centers(cut)
        if centers:
            scaled_w = int(round(sw0 * ph / sh0 / 2)) * 2
            x0 = write_reframe_cmd(centers, scaled_w, pw, tmp / "pan.cmd")
            g = (f"[0:v]{pre}scale={scaled_w}:{ph}:flags=lanczos,sendcmd=f=pan.cmd,"
                 f"crop@rf=w={pw}:h={ph}:x={x0}:y=0,")
    if g is None:
        if a.fit == "blur":
            g = (f"[0:v]{pre}split[fa][fb];[fa]scale={pw}:{ph}:force_original_aspect_ratio=increase,"
                 f"crop={pw}:{ph},boxblur=40:6,eq=brightness=-0.12[bg];"
                 f"[fb]scale={pw}:{ph}:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
                 "[bg][fg]overlay=(W-w)/2:(H-h)/2,")
        else:
            g = f"[0:v]{pre}scale={pw}:{ph}:force_original_aspect_ratio=increase:flags=lanczos,crop={pw}:{ph},"
    g += GRADES[a.grade] + ","
    if a.lut:
        shutil.copy(a.lut, tmp / "grade.cube")
        g += "lut3d=file=grade.cube,"
    if a.grain:
        g += "noise=alls=6:allf=t,"
    z = None if (a.no_zoom or not (cw or a.cut_zoom)) else zoom_expr(cw, emphasis, new_dur, offs, a.cut_zoom)
    if z:
        g += (f"scale=w='trunc({pw}*({z})/2)*2':h='trunc({ph}*({z})/2)*2':eval=frame:flags=bicubic,"
              f"crop={pw}:{ph},")

    font, fontsdir = a.font, ""
    if a.font_file:
        (tmp / "fonts").mkdir()
        shutil.copy(a.font_file, tmp / "fonts")
        fontsdir = ":fontsdir=fonts"
        if not font:
            try:
                font = subprocess.check_output(["fc-scan", "--format", "%{family}\n", a.font_file],
                                               text=True).splitlines()[0].split(",")[0]
            except Exception:
                font = Path(a.font_file).stem
    font = pick_font(font, arabic)
    have_ass = bool((cw and not a.no_captions) or a.title)
    if have_ass:
        size = a.font_size or (104 if H > W else 64)
        write_ass(cw if not a.no_captions else [], emphasis if not a.no_captions else [], tmp / "captions.ass",
                  font, size, a.caption_margin, W, H, a.caption_style, arabic, a.title)
    if a.srt_out and cw:
        write_subs(cw, str(Path(out).with_suffix("")))
        stage("wrote .srt / .vtt")

    safe = ""
    if a.preview and a.platform:                          # red = areas covered by the app's UI
        safe = ("drawbox=x=0:y=ih*0.80:w=iw:h=ih*0.20:color=red@0.25:t=fill,"
                "drawbox=x=iw*0.84:y=ih*0.45:w=iw*0.16:h=ih*0.35:color=red@0.25:t=fill,")

    def build_graph(with_subs):
        gg = g + (f"ass=captions.ass{fontsdir}," if (with_subs and have_ass) else "") + safe
        if not a.logo:
            return gg + "format=yuv420p[v]"
        m, lw = int(pw * 0.04), int(pw * a.logo_scale) // 2 * 2
        pos = {"tl": f"{m}:{m}", "tr": f"W-w-{m}:{m}", "bl": f"{m}:H-h-{m}", "br": f"W-w-{m}:H-h-{m}"}[a.logo_pos]
        return (gg + "null[base];" + f"[2:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={a.logo_opacity}[lg];"
                f"[base][lg]overlay={pos}:format=auto,format=yuv420p[v]")

    enc = "libx264" if a.preview else pick_encoder(a.encoder)

    def render(graph, outpath):
        (tmp / "graph.txt").write_text(graph)
        inputs = ["-i", cut, "-i", final_audio] + (["-loop", "1", "-i", a.logo] if a.logo else [])
        ff(inputs + graph_args("graph.txt", tmp) + ["-map", "[v]", "-map", "1:a"]
           + enc_args(enc, a, a.maxrate) + ["-pix_fmt", "yuv420p", "-r", fps, "-c:a", "aac", "-b:a", "256k",
                                            "-ar", SR, "-ac", 2, "-movflags", "+faststart", "-shortest", outpath],
           cwd=tmp)

    stage(f"rendering {pw}x{ph} @ {fps}fps with {enc}...")
    render(build_graph(True), out)
    if a.also_no_captions and have_ass:
        alt = str(Path(out).with_name(Path(out).stem + "_nocap.mp4"))
        stage("rendering caption-free version...")
        render(build_graph(False), alt)
    if a.thumbnail and not a.preview:
        make_thumbs(out, cw, emphasis, new_dur, pw, font, str(Path(out).with_suffix("")))
    stage(f"done -> {out}")
    if a.keep_temp:
        print("   temp kept at", tmp)
        tmpdir._finalizer.detach()


# ----------------------------------------------------------------------------- CLI
def build_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    A = ap.add_argument
    A("input", nargs="?", help="video file or a folder (batch)")
    A("-o", "--output", help="output file (or folder in batch mode)")
    A("--config", help="JSON file with any option, e.g. {\"grade\": \"cinematic\", \"lang\": \"ar\"}")
    A("--platform", choices=list(PLATFORMS))
    A("--size", help="WIDTHxHEIGHT (default 1080x1920)")
    A("--preview", action="store_true", help="fast half-res 30fps draft (tiny Whisper, no stabilisation)")
    A("--dry-run", action="store_true", help="show cut decisions and save the project file, no rendering")
    A("--jobs", type=int, default=1, help="parallel videos in batch mode")
    g = ap.add_argument_group("cutting")
    g.add_argument("--silence-db", default="-35", help="dB threshold or 'auto' (calibrated from the audio)")
    g.add_argument("--silence-min", type=float, default=0.3)
    g.add_argument("--keep-pad", type=float, default=0.05)
    g.add_argument("--fade", type=float, default=0.025, help="per-side; two sides = 0.05s join")
    g.add_argument("--hook", action="store_true", help="copy the strongest moment to the start")
    g.add_argument("--extra-fillers", default="", help="comma-separated extra filler words")
    g.add_argument("--mute-words", default="", help="comma-separated words to silence (captions show ***)")
    g.add_argument("--project", help="reuse saved decisions (<output>.project.json, hand-editable)")
    g = ap.add_argument_group("transcription")
    g.add_argument("--model", default="small", help="tiny|small|medium|large-v3|auto (auto: medium for Arabic)")
    g.add_argument("--fast", action="store_true", help="use the tiny Whisper model")
    g.add_argument("--beam", type=int, default=5)
    g.add_argument("--lang", default=None, help="en, ar ... (default auto)")
    g.add_argument("--words")
    g.add_argument("--no-transcribe", action="store_true")
    g = ap.add_argument_group("audio")
    g.add_argument("--denoise", choices=["afftdn", "arnndn"], default="afftdn")
    g.add_argument("--rnn-model", help=".rnnn model file for --denoise arnndn (RNNoise)")
    g.add_argument("--bgm", help="background music file (auto-ducked under speech)")
    g.add_argument("--bgm-db", type=float, default=-20.0)
    g.add_argument("--duck-ratio", type=float, default=6.0)
    g.add_argument("--no-sfx", action="store_true")
    g.add_argument("--sfx-dir", help="folder with AI-generated SFX (names: card*, swipe*/whoosh*, click*/pop*)")
    g.add_argument("--sfx-prompts", action="store_true", help="print the AI prompts for generating the SFX, then exit")
    g.add_argument("--lufs", type=float, default=-14.0)
    g = ap.add_argument_group("video")
    g.add_argument("--grade", choices=list(GRADES), default="clean")
    g.add_argument("--lut", help=".cube LUT applied after the grade")
    g.add_argument("--grain", action="store_true")
    g.add_argument("--reframe", action="store_true", help="face-tracking crop for landscape sources")
    g.add_argument("--fit", choices=["crop", "blur"], default="crop")
    g.add_argument("--cut-zoom", type=float, default=0.05, help="alternating zoom to hide jump cuts (0=off)")
    g.add_argument("--no-zoom", action="store_true")
    g.add_argument("--no-stabilize", action="store_true")
    g.add_argument("--logo", help="PNG watermark")
    g.add_argument("--logo-pos", choices=["tl", "tr", "bl", "br"], default="br")
    g.add_argument("--logo-opacity", type=float, default=0.8)
    g.add_argument("--logo-scale", type=float, default=0.18, help="logo width as fraction of video width")
    g = ap.add_argument_group("captions")
    g.add_argument("--no-captions", action="store_true")
    g.add_argument("--caption-style", choices=["highlight", "word", "phrase", "karaoke"], default="highlight")
    g.add_argument("--keywords", default="", help="comma-separated words to always emphasise")
    g.add_argument("--title", default="", help="title text shown for the first seconds")
    g.add_argument("--font")
    g.add_argument("--font-file", help="TTF/OTF to use (e.g. Cairo-Bold.ttf)")
    g.add_argument("--font-size", type=int)
    g.add_argument("--caption-margin", type=int)
    g.add_argument("--srt-out", action="store_true", help="also write .srt and .vtt")
    g.add_argument("--also-no-captions", action="store_true", help="also render a caption-free version")
    g = ap.add_argument_group("output")
    g.add_argument("--encoder", default="auto", help="auto | libx264 | libx265 | libsvtav1 | h264_nvenc | hevc_nvenc")
    g.add_argument("--crf", type=int, default=16)
    g.add_argument("--preset", default="medium")
    g.add_argument("--thumbnail", action="store_true")
    g.add_argument("--keep-temp", action="store_true")
    return ap


def main():
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--config")
    known, _ = pre.parse_known_args()
    ap = build_parser()
    if known.config:
        cfg = json.loads(Path(known.config).read_text(encoding="utf-8"))
        ap.set_defaults(**{k.replace("-", "_"): v for k, v in cfg.items()})
    a = ap.parse_args()
    if a.sfx_prompts:
        print("Paste each prompt into ElevenLabs Sound Effects / Stable Audio / Suno, export, name the file as shown,\n"
              "put the files in one folder and run with --sfx-dir FOLDER.\n")
        for k, v in SFX_PROMPTS.items():
            print(f"[{k}]\n  {v}\n")
        sys.exit(0)
    if not a.input:
        ap.error("input is required")

    p = PLATFORMS.get(a.platform or "", {})
    size = a.size or p.get("size") or (1080, 1920)
    if isinstance(size, str):
        size = tuple(int(x) for x in size.lower().split("x"))
    a.size_w, a.size_h = size
    a.caption_margin = a.caption_margin or p.get("margin") or (520 if a.size_h > a.size_w else 110)
    a.maxrate = p.get("maxrate", "25M")
    a.limit = p.get("limit")
    if a.preview:
        a.preset, a.crf = "ultrafast", 28
    for attr in ("bgm", "logo", "lut", "font_file", "rnn_model"):
        if getattr(a, attr):
            setattr(a, attr, str(Path(getattr(a, attr)).resolve()))
    try:
        check_env(a)
    except EnvError as e:
        sys.exit(f"Environment problem: {e}")

    print(f"ffmpeg: {FFMPEG} | {ffmpeg_version()}")
    try:
        graph_args("p.txt", ".")                          # detect the filter-graph option once, up front
    except OSError:
        pass                                              # inline mode: nothing to read yet
    print(f"filter-graph mode: {_GRAPH_MODE}")
    src = Path(a.input)
    jobs = []
    suffix = "_preview" if a.preview else "_edited"
    if src.is_dir():
        outdir = Path(a.output) if a.output else src / "edited"
        outdir.mkdir(parents=True, exist_ok=True)
        jobs = [(f, outdir / (f.stem + suffix + ".mp4")) for f in sorted(src.iterdir())
                if f.suffix.lower() in VIDEO_EXT]
        if a.words or a.project:
            print("! --words/--project are per-video; ignored in batch mode")
            a.words = a.project = None
    elif src.exists():
        o = Path(a.output) if a.output else src.with_name(src.stem + suffix + ".mp4")
        jobs.append((src, o if o.suffix.lower() == ".mp4" else o.with_suffix(".mp4")))
    else:
        sys.exit(f"Input not found: {src}")
    if not jobs:
        sys.exit("No video files found.")

    def run_job(job):
        s, o = job
        print(f"=== {s.name}")
        try:
            process(str(s.resolve()), str(o.resolve()), a)
            return s.name, "ok", str(o)
        except Exception as e:                            # one bad file must not stop the batch
            log = o.with_suffix(".error.log")
            try:
                log.write_text(f"{type(e).__name__}: {e}\n", encoding="utf-8")
            except OSError:
                pass
            return s.name, "FAILED", f"{type(e).__name__}: {str(e)[-300:]} (log: {log})"

    if a.jobs > 1 and len(jobs) > 1:
        with ThreadPoolExecutor(a.jobs) as ex:
            results = list(ex.map(run_job, jobs))
    else:
        results = [run_job(j) for j in jobs]
    print("\n===== summary =====")
    for name, status, info in results:
        print(f"{status:6s} {name} -> {info}")
    sys.exit(1 if any(r[1] != "ok" for r in results) else 0)


if __name__ == "__main__":
    main()
