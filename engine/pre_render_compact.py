#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
engine/pre_render_compact.py
============================
Pre-Render Timeline Compaction & Smart Breath Intelligence (EP100 + EP102):
  * Trims dead silence from TTS WAV segments BEFORE Chromium renders frames.
  * Preserves 85-120ms natural breath padding and 140ms before dramatic beats.
  * Safely falls back without crashing when ffmpeg is unavailable locally.
"""
import re
import shutil
import subprocess
from pathlib import Path

DRAMATIC_PATTERN = re.compile(r"(\?|!|\$|%|\d{2,}|سر|صدمة|لكن|why|shocking|secret)", re.I)


def recommended_breath_ms(sentence_text: str) -> int:
    """Return smart post-sentence breath padding in milliseconds (85-140ms)."""
    txt = (sentence_text or "").strip()
    if DRAMATIC_PATTERN.search(txt):
        return 140
    if len(txt.split()) <= 5:
        return 85
    return 110


def compact_wav_silence(in_wav: Path, out_wav: Path, breath_ms: int = 110, silence_db: float = -38.0) -> dict:
    """Trim dead silence in a WAV file via ffmpeg while keeping natural breath padding."""
    src, dst = Path(in_wav), Path(out_wav)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not src.is_file():
        return {"status": "missing", "path": str(src)}

    ff = shutil.which("ffmpeg")
    if not ff:
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        return {"status": "fallback_no_ffmpeg", "path": str(dst), "breath_ms": breath_ms}

    pad_s = max(0.05, breath_ms / 1000.0)
    af = (
        f"silenceremove=start_periods=1:start_silence=0.05:start_threshold={silence_db}dB"
        f":stop_periods=-1:stop_duration={pad_s:.3f}:stop_threshold={silence_db}dB,"
        f"apad=pad_dur={pad_s:.3f}"
    )
    cmd = [ff, "-y", "-loglevel", "error", "-i", str(src), "-af", af, str(dst)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not dst.is_file() or dst.stat().st_size < 100:
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        return {"status": "fallback_error", "path": str(dst), "breath_ms": breath_ms}
    return {"status": "compacted", "path": str(dst), "breath_ms": breath_ms}


def compact_tts_segments(wav_paths: list[Path], texts: list[str] | None = None, execute_trim: bool = False, out_dir: Path | None = None) -> dict:
    """Build or execute pre-render compaction plan for a list of TTS WAV files."""
    texts = texts or [""] * len(wav_paths)
    plan = []
    for idx, (p, t) in enumerate(zip(wav_paths, texts)):
        b_ms = recommended_breath_ms(t)
        entry = {"wav": str(p), "breath_ms": b_ms}
        if execute_trim and out_dir is not None:
            out_wav = Path(out_dir) / f"compact_{idx:03d}_{Path(p).name}"
            entry["trim_result"] = compact_wav_silence(Path(p), out_wav, breath_ms=b_ms)
        plan.append(entry)

    has_audio_pro_hook = False
    try:
        from engine import audio_pro
        has_audio_pro_hook = hasattr(audio_pro, "trim_tts_and_remap")
    except Exception:
        pass
    return {"audio_pro_trim_available": has_audio_pro_hook, "segments": plan}
