
def _lock_voice_seed(seed=42):
    import random
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except Exception:
        pass
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xtts_voice.py
=============
Local open-source Arabic voice cloning via Coqui XTTS-v2 (CPU/GPU).
Synthesizes each [data-say] beat individually using the user's clean
reference sample (assets/en_voice_girl.wav), giving 100% exact beat_times
synchronization with zero API cost.
"""
import os
import re
import subprocess
from pathlib import Path

# Prevent interactive Coqui TOS prompt & PyTorch 2.6+ weights_only load crash
os.environ.setdefault("COQUI_TOS_AGREED", "1")
os.environ.setdefault("TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD", "1")

_TTS_INSTANCE = None


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _probe_duration(path: Path) -> float:
    r = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(path),
    ])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _get_tts():
    global _TTS_INSTANCE
    if _TTS_INSTANCE is not None:
        return _TTS_INSTANCE

    import torch, torchaudio, soundfile as sf
    def _sf_load(filepath, *args, **kwargs):
        data, sr = sf.read(str(filepath), dtype="float32", always_2d=True)
        return torch.from_numpy(data.T.copy()), sr
    torchaudio.load = _sf_load
    from TTS.api import TTS

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"  [XTTS-v2] Loading multilingual XTTS-v2 model on {device}...", flush=True)
    _TTS_INSTANCE = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    return _TTS_INSTANCE


def _clean_for_xtts(text: str) -> str:
    s = re.sub(r"<[^>]+>", " ", text or "")
    s = re.sub(r"\s+", " ", s).strip()
    if s and s[-1] not in ".!?؟،؛:":
        s += "."
    return s


def _trim_silence_and_speed(src_wav: Path, dst_wav: Path, speed: float = 1.05) -> float:
    """Trim leading/trailing silence and apply subtle pace boost for Reels energy."""
    af_parts = [
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB",
        "areverse",
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB",
        "areverse",
    ]
    if abs(speed - 1.0) > 0.01:
        sp = max(0.75, min(1.35, float(speed)))
        af_parts.append(f"atempo={sp:.3f}")
    af_parts.append("aresample=24000")

    r = _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(src_wav),
        "-af", ",".join(af_parts),
        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le",
        str(dst_wav),
    ])
    if r.returncode != 0 or not dst_wav.exists() or dst_wav.stat().st_size < 1000:
        # Fallback: copy raw without filter
        _run(["ffmpeg", "-y", "-v", "error", "-i", str(src_wav),
              "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst_wav)])
    return _probe_duration(dst_wav)


def _make_gap(dur: float, out_wav: Path):
    _run([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", "anullsrc=r=24000:cl=mono", "-t", f"{dur:.4f}",
        "-c:a", "pcm_s16le", str(out_wav),
    ])


def synth_scene_xtts(
    beats: list,
    speaker_wav: Path,
    out_wav: Path,
    work_dir: Path,
    scene_idx: int,
    language: str = os.environ.get("XTTS_LANG", "ar"),
    speed: float = 1.05,
    beat_gap: float = 0.11,
) -> tuple:
    """
    Synthesize all beats of a scene with XTTS-v2 using speaker_wav.
    Returns (total_speech_duration, exact_beat_times).
    """
    env_lang = os.environ.get("XTTS_LANG", "").strip().lower()
    if env_lang:
        language = env_lang
    speaker_wav = Path(speaker_wav)
    if not speaker_wav.is_file():
        voices_dir = Path(__file__).resolve().parent.parent / "assets" / "voices"
        fname = "en_voice_girl.wav" if language.startswith("en") else "ar_voice_girl.wav"
        cand = voices_dir / fname
        if cand.is_file():
            speaker_wav = cand
    print(f"  [XTTS-v2] Using speaker sample ({language}): {speaker_wav}", flush=True)
    if not speaker_wav.is_file():
        raise FileNotFoundError(f"XTTS speaker sample not found: {speaker_wav}")

    tts = _get_tts()
    work_dir.mkdir(parents=True, exist_ok=True)

    gap_wav = work_dir / f"_xtts_gap_{scene_idx:03d}.wav"
    _make_gap(beat_gap, gap_wav)

    concat_parts = []
    beat_times = []
    cursor = 0.0

    for b_idx, raw_beat in enumerate(beats):
        txt = _clean_for_xtts(raw_beat)
        if not txt:
            beat_times.append(round(cursor, 3))
            continue

        raw_wav = work_dir / f"xtts_s{scene_idx:03d}_b{b_idx:02d}_raw.wav"
        clean_wav = work_dir / f"xtts_s{scene_idx:03d}_b{b_idx:02d}.wav"

        _lock_voice_seed(42)


        tts.tts_to_file(
            text=txt,
            speaker_wav=str(speaker_wav),
            language=language,
            file_path=str(raw_wav),
            split_sentences=False,
        )
        dur = _trim_silence_and_speed(raw_wav, clean_wav, speed=speed)
        raw_wav.unlink(missing_ok=True)

        beat_times.append(round(cursor, 3))
        concat_parts.append(clean_wav)
        cursor += dur

        if b_idx < len(beats) - 1:
            concat_parts.append(gap_wav)
            cursor += beat_gap

    if not concat_parts:
        _make_gap(1.0, out_wav)
        return 1.0, [0.0]

    lst = work_dir / f"xtts_concat_{scene_idx:03d}.txt"
    lst.write_text(
        "".join(f"file '{p.resolve()}'\n" for p in concat_parts),
        encoding="utf-8",
    )
    r = _run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
        "-i", str(lst), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ])
    if r.returncode != 0:
        raise RuntimeError(f"XTTS concat ffmpeg error: {r.stderr}")

    total_dur = _probe_duration(out_wav)
    return total_dur, beat_times
