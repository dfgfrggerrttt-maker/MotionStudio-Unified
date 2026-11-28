#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/silence_cutter.py
========================
Focused, zero-montage video utility:
  * Automatic silence removal (--silence-db auto | -35, --silence-min, --keep-pad)
  * Noise reduction (afftdn) + voice cleanup + broadcast loudness (-14 LUFS)
  * Synced video & audio speed control (--speed 1.0..2.0, e.g. 1.12 for crisp pacing)
  * Optional filler-word removal via faster-whisper (--remove-fillers, OFF by default)
  * STRICTLY NO montage effects (no zoom, no stabilization, no color grade, no SFX, no captions)
"""
import argparse
import bisect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SR = 48000
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = os.environ.get("FFPROBE") or shutil.which("ffprobe") or "ffprobe"
_GRAPH_MODE = None

_DIAC = re.compile(r"[\u064B-\u065F\u0670\u0640]")


def norm(w: str) -> str:
    w = _DIAC.sub("", (w or "").lower())
    w = re.sub(r"[أإآٱ]", "ا", w).replace("ى", "ي")
    return re.sub(r"[^\w']", "", w)


BASE_FILLERS = {norm(x) for x in "um umm uh uhh uhm er erm ah hmm mm mmm mhm eh اه اها اهه امم اممم ممم ااا".split()}
CTX_FILLERS = {norm(x) for x in "like يعني طيب ايه بص خلاص كده".split()}
CTX_BIGRAMS = {(norm(a), norm(b)) for a, b in [("you", "know"), ("i", "mean"), ("مش", "عارف"), ("كده", "يعني")]}


def ff(args, cwd=None, analysis=False):
    cmd = [FFMPEG, "-hide_banner", "-y", "-nostats"] + ([] if analysis else ["-loglevel", "error"])
    cmd += [str(a) for a in args]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\nCMD: {' '.join(cmd)[:800]}\n{r.stderr[-1500:]}")
    return r.stderr


def graph_args(name: str, cwd: Path):
    global _GRAPH_MODE
    if _GRAPH_MODE is None:
        d = Path(tempfile.mkdtemp(prefix="sc_probe_"))
        (d / "p.txt").write_text("[0:v]null[v]", encoding="utf-8")
        _GRAPH_MODE = "inline"
        for mode, opt in (("slash", "-/filter_complex"), ("script", "-filter_complex_script")):
            r = subprocess.run(
                [FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                 "nullsrc=s=64x64:d=0.1", opt, "p.txt", "-map", "[v]", "-f", "null", "-"],
                cwd=d, capture_output=True, text=True,
            )
            if r.returncode == 0:
                _GRAPH_MODE = mode
                break
        shutil.rmtree(d, ignore_errors=True)
    if _GRAPH_MODE == "slash":
        return ["-/filter_complex", name]
    if _GRAPH_MODE == "script":
        return ["-filter_complex_script", name]
    return ["-filter_complex", (cwd / name).read_text(encoding="utf-8")]


def probe_video(path: Path):
    out = subprocess.check_output(
        [FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        text=True,
    )
    j = json.loads(out)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    if not v or not a:
        raise RuntimeError(f"Input must contain both video and audio streams: {path}")
    return float(j["format"]["duration"]), int(v["width"]), int(v["height"])


def audio_stats(src: Path):
    log = ff(["-i", src, "-vn", "-af", "volumedetect", "-f", "null", "-"], analysis=True)
    m = re.search(r"mean_volume: (-?[\d.]+|-inf)", log)
    x = re.search(r"max_volume: (-?[\d.]+|-inf)", log)
    val = lambda r: float(r.group(1)) if r and r.group(1) != "-inf" else -91.0
    return val(m), val(x)


def detect_silence(src: Path, db: float, min_d: float, dur: float):
    log = ff(["-i", src, "-vn", "-af", f"silencedetect=noise={db}dB:d={min_d}", "-f", "null", "-"], analysis=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    if len(starts) > len(ends):
        ends.append(dur)
    return [(max(0.0, s), e) for s, e in zip(starts, ends)]


def transcribe_for_fillers(src: Path, tmp: Path, model_name: str, lang: str = None):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("! faster-whisper not installed; skipping filler removal (install requirements-optional.txt)")
        return None
    wav = tmp / "raw16k.wav"
    ff(["-i", src, "-vn", "-ac", "1", "-ar", "16000", wav])
    model = WhisperModel(model_name, compute_type="auto")
    prompt = "اممم، اه، يعني، طيب، خلاص." if lang == "ar" else "Umm, uh, like, you know, I mean."
    segs, _ = model.transcribe(str(wav), word_timestamps=True, language=lang, vad_filter=False, initial_prompt=prompt)
    return [{"word": w.word.strip(), "start": float(w.start), "end": float(w.end)} for s in segs for w in (s.words or [])]


def find_filler_cuts(words, extra=(), min_gap=0.12):
    if not words:
        return []
    n = len(words)
    nm = [norm(w["word"]) for w in words]
    fill = BASE_FILLERS | set(extra)
    rem = set()
    gb = lambda i: words[i]["start"] - words[i - 1]["end"] if i > 0 else 9.9
    ga = lambda i: words[i + 1]["start"] - words[i]["end"] if i + 1 < n else 9.9
    for i, t in enumerate(nm):
        if t in fill:
            rem.add(i)
        elif t in CTX_FILLERS and (gb(i) >= min_gap or ga(i) >= min_gap):
            rem.add(i)
        elif i + 1 < n and (t, nm[i + 1]) in CTX_BIGRAMS and (gb(i) >= min_gap or ga(i + 1) >= min_gap):
            rem.update({i, i + 1})
    return [(words[i]["start"], words[i]["end"]) for i in sorted(rem)]


def snap_silences(silences, words, tail=0.07):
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


def build_keep(dur: float, silences, word_cuts, pad: float, min_keep: float = 0.12):
    cuts = sorted(
        [(s + pad, e - pad) for s, e in silences if e - s - 2 * pad > 0.02]
        + [(max(0.0, s), min(dur, e)) for s, e in word_cuts if e > s]
    )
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
    for s, e in keep:
        if joined and s - joined[-1][1] < 0.06:
            joined[-1] = (joined[-1][0], e)
        else:
            joined.append((s, e))
    return joined or [(0.0, dur)]


def atempo_chain(speed: float) -> str:
    """Build valid FFmpeg atempo chain for any speed in [0.5, 4.0]."""
    sp = max(0.5, min(4.0, float(speed)))
    parts = []
    while sp > 2.0:
        parts.append("atempo=2.0")
        sp /= 2.0
    while sp < 0.5:
        parts.append("atempo=0.5")
        sp /= 0.5
    parts.append(f"atempo={sp:.5f}")
    return ",".join(parts)


def loudnorm_two_pass(inp: Path, out: Path, tmp: Path, target=-14.0, tp=-1.5, lra=11.0):
    base = f"loudnorm=I={target}:TP={tp}:LRA={lra}"
    log = ff(["-i", inp, "-af", base + ":print_format=json", "-f", "null", "-"], cwd=tmp, analysis=True)
    try:
        m = json.loads(re.findall(r"\{[^{}]*\}", log)[-1])
        vals = [m[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")]
        if any(str(v).strip().lower() in ("-inf", "inf", "nan") for v in vals):
            raise ValueError
        second = (
            f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
            f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
            f":offset={m['target_offset']}:linear=true"
        )
    except Exception:
        second = base
    ff(["-i", inp, "-af", second, "-ar", SR, "-ac", "2", out], cwd=tmp)


def process_video(src: Path, out: Path, args):
    t0 = time.time()
    dur, w, h = probe_video(src)
    mean_db, peak_db = audio_stats(src)
    if peak_db < -65:
        raise RuntimeError("Input audio is completely silent.")

    db = max(-50.0, min(-26.0, float(round(mean_db - 18)))) if str(args.silence_db) == "auto" else float(args.silence_db)

    with tempfile.TemporaryDirectory(prefix="silence_cut_") as td:
        tmp = Path(td)
        silences = detect_silence(src, db, args.silence_min, dur)
        words = None
        wcuts = []
        if args.remove_fillers:
            print(f"[silence_cutter] Running optional Whisper ({args.model}) for filler detection...", flush=True)
            words = transcribe_for_fillers(src, tmp, args.model, args.lang)
            extra = {norm(x) for x in (args.extra_fillers or "").split(",") if x.strip()}
            wcuts = find_filler_cuts(words, extra)
            silences = snap_silences(silences, words)

        keep = build_keep(dur, silences, wcuts, args.keep_pad)
        kept_dur = sum(e - s for s, e in keep)
        speed = max(0.5, min(2.5, float(args.speed)))
        est_final = kept_dur / speed
        print(
            f"[silence_cutter] {dur:.2f}s -> {kept_dur:.2f}s ({len(keep)} segs, silence={db:.0f}dB, "
            f"fillers={len(wcuts)}) | speed={speed:.2f}x -> ~{est_final:.2f}s",
            flush=True,
        )

        # Stage 1: Exact cut + fade joins
        n = len(keep)
        parts = []
        if n > 1:
            parts.append(f"[0:v]split={n}" + "".join(f"[vs{i}]" for i in range(n)) + ";")
            parts.append(f"[0:a]asplit={n}" + "".join(f"[as{i}]" for i in range(n)) + ";")
            vin, ain = (lambda i: f"[vs{i}]"), (lambda i: f"[as{i}]")
        else:
            vin, ain = (lambda i: "[0:v]"), (lambda i: "[0:a]")

        for i, (s, e) in enumerate(keep):
            seg_d = e - s
            f = min(args.fade, seg_d / 2.0)
            parts.append(f"{vin(i)}trim=start={s:.4f}:end={e:.4f},setpts=PTS-STARTPTS[v{i}];")
            parts.append(
                f"{ain(i)}atrim=start={s:.4f}:end={e:.4f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={f:.4f},afade=t=out:st={max(0.0, seg_d - f):.4f}:d={f:.4f}[a{i}];"
            )
        parts.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
        (tmp / "cut.txt").write_text("\n".join(parts), encoding="utf-8")

        cut_mkv = tmp / "cut.mkv"
        ff(
            ["-i", src] + graph_args("cut.txt", tmp) + [
                "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                "-c:a", "pcm_s16le", "-ar", SR, cut_mkv,
            ],
            cwd=tmp,
        )

        # Stage 2: Audio denoise + cleanup + optional speed + -14 LUFS loudnorm
        clean_wav = tmp / "clean.wav"
        a_filters = [
            "highpass=f=80",
            "afftdn=nr=12:nf=-30:nt=w",
            "equalizer=f=250:t=q:w=1:g=-1.8",
            "equalizer=f=3400:t=q:w=1:g=2.0",
            "acompressor=threshold=-20dB:ratio=2.8:attack=5:release=80:makeup=2.5",
            "alimiter=limit=0.89",
        ]
        if abs(speed - 1.0) > 0.005:
            a_filters.append(atempo_chain(speed))
        ff(["-i", cut_mkv, "-vn", "-af", ",".join(a_filters), "-ar", SR, "-ac", "1", clean_wav], cwd=tmp)

        final_wav = tmp / "final.wav"
        loudnorm_two_pass(clean_wav, final_wav, tmp, target=args.lufs)

        # Stage 3: Final encode (strictly zero montage; optional synced video speed)
        v_filters = []
        if abs(speed - 1.0) > 0.005:
            v_filters.append(f"setpts=PTS/{speed:.5f}")
        v_filters.append("format=yuv420p")

        out.parent.mkdir(parents=True, exist_ok=True)
        ff(
            [
                "-i", cut_mkv, "-i", final_wav,
                "-map", "0:v", "-map", "1:a",
                "-vf", ",".join(v_filters),
                "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", SR, "-ac", "2",
                "-movflags", "+faststart", "-shortest", out,
            ],
            cwd=tmp,
        )

    final_dur, _, _ = probe_video(out)
    print(f"[silence_cutter] DONE in {time.time() - t0:.1f}s -> {out} ({final_dur:.2f}s)", flush=True)


def main():
    ap = argparse.ArgumentParser(description="Fast silence cutter + audio denoise + -14 LUFS + synced video speed (no montage).")
    ap.add_argument("input", help="Input video file")
    ap.add_argument("-o", "--output", required=True, help="Output MP4 path")
    ap.add_argument("--silence-db", default="auto", help="Silence threshold in dB or 'auto' (default: auto)")
    ap.add_argument("--silence-min", type=float, default=0.30, help="Minimum silence duration in seconds (default: 0.30)")
    ap.add_argument("--keep-pad", type=float, default=0.05, help="Natural breath padding kept around cuts (default: 0.05)")
    ap.add_argument("--fade", type=float, default=0.02, help="Micro audio cross-fade per edge (default: 0.02)")
    ap.add_argument("--speed", type=float, default=1.0, help="Synced video & audio speed multiplier (e.g. 1.12, default: 1.0)")
    ap.add_argument("--lufs", type=float, default=-14.0, help="Target loudness in LUFS (default: -14.0)")
    ap.add_argument("--remove-fillers", action="store_true", help="Optional: use faster-whisper to cut filler words")
    ap.add_argument("--model", default="small", help="Whisper model when --remove-fillers is enabled (default: small)")
    ap.add_argument("--lang", default=None, help="Language hint for Whisper (ar / en)")
    ap.add_argument("--extra-fillers", default="", help="Comma-separated extra filler words")
    ap.add_argument("--preset", default="fast", help="x264 preset (default: fast)")
    ap.add_argument("--crf", type=int, default=19, help="x264 CRF quality (default: 19)")
    args = ap.parse_args()
    process_video(Path(args.input).resolve(), Path(args.output).resolve(), args)


if __name__ == "__main__":
    main()
