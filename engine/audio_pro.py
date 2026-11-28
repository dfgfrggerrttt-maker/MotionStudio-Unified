#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audio_pro.py (v3)
=================
Balanced Reels/Shorts audio engine:
  * Gentle dead-air trimming (keeps natural breaths, removes long pauses)
    with exact WordBoundary/SentenceBoundary timestamp remapping.
  * Direction- & content-aware procedural SFX mixing (bubble / pop /
    whoosh / swipe / ding / kaching / impact / sparkle).
  * Broadcast loudness mastering (-14 LUFS).
"""
import os
import re
import subprocess
try:
    import numpy as np
except ImportError:
    np = None
try:
    import soundfile as sf
except ImportError:
    sf = None
try:
    import sfx
except ImportError:
    try:
        from engine import sfx
    except ImportError:
        sfx = None

SR = sfx.SR  # 48000 Hz

_MONEY_RE = re.compile(r"(\$|€|£|دولار|مليار|مليون|أرباح|مبيعات|إيرادات|استثمار|سعر|تكلفة|ريال|دينار)")
_NUM_RE = re.compile(r"(\d+%|\d{2,}|٪|\d+[kKmMbBpP])")


def _remap_timestamp(t_old, kept_segs, speed=1.0):
    """Map a timestamp from original audio to the silence-trimmed + sped-up audio."""
    acc = 0.0
    for s0, s1 in kept_segs:
        if t_old <= s0:
            return round(acc / speed, 4)
        if t_old <= s1:
            return round((acc + (t_old - s0)) / speed, 4)
        acc += (s1 - s0)
    return round(acc / speed, 4)


def trim_tts_and_remap(
    input_audio,
    output_wav,
    boundaries=None,
    max_gap=0.28,
    pad=0.075,
    speed=1.0,
    ffmpeg="ffmpeg",
):
    """
    Trim long awkward dead-air pauses (> max_gap) from edge-tts audio while
    preserving natural breath padding (pad=75ms), and accurately remap
    WordBoundary/SentenceBoundary timestamps.
    """
    boundaries = list(boundaries or [])
    input_audio = str(input_audio)
    output_wav = str(output_wav)
    raw_wav = output_wav + ".raw.wav"
    trim_wav = output_wav + ".trim.wav"

    subprocess.run(
        [ffmpeg, "-v", "error", "-y", "-i", input_audio, "-vn", "-ac", "1", "-ar", str(SR), raw_wav],
        check=True,
    )

    try:
        a, _ = sf.read(raw_wav, dtype="float32")
        if a.ndim > 1:
            a = a.mean(1)
        dur = len(a) / SR
        hop = int(0.01 * SR)

        if len(a) <= hop * 6:
            sf.write(output_wav, a, SR)
            return dur, boundaries

        n_frames = (len(a) - hop) // hop
        if n_frames < 4:
            sf.write(output_wav, a, SR)
            return dur, boundaries

        frames = np.lib.stride_tricks.as_strided(
            a, shape=(n_frames, hop), strides=(a.strides[0] * hop, a.strides[0])
        )
        rms = np.sqrt(np.mean(frames * frames, axis=1))
        db = 20.0 * np.log10(rms + 1e-9)
        voiced_mask = db > (np.percentile(db, 97) - 25.0)

        segs = []
        i = 0
        while i < len(voiced_mask):
            if voiced_mask[i]:
                j = i
                while j < len(voiced_mask) and voiced_mask[j]:
                    j += 1
                segs.append([i * 0.01, j * 0.01])
                i = j
            else:
                i += 1

        merged = []
        for s in segs:
            if merged and s[0] - merged[-1][1] < max_gap:
                merged[-1][1] = s[1]
            else:
                merged.append(s)
        merged = [s for s in merged if (s[1] - s[0]) > 0.05]

        if not merged:
            sf.write(output_wav, a, SR)
            return dur, boundaries

        kept = []
        for s0, s1 in merged:
            p0 = max(0.0, s0 - pad)
            p1 = min(dur, s1 + pad * 1.4)
            if kept and p0 <= kept[-1][1] + 0.02:
                kept[-1][1] = max(kept[-1][1], p1)
            else:
                kept.append([p0, p1])

        fade_n = int(0.012 * SR)
        pieces = []
        actual_kept = []
        for p0, p1 in kept:
            i0 = int(round(p0 * SR))
            i1 = int(round(p1 * SR))
            chunk = a[i0:i1].copy()
            if len(chunk) == 0:
                continue
            if len(chunk) > fade_n * 2:
                chunk[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
                chunk[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
            pieces.append(chunk)
            actual_kept.append((i0 / SR, i1 / SR))

        if not pieces:
            sf.write(output_wav, a, SR)
            return dur, boundaries

        trimmed = np.concatenate(pieces)
        sf.write(trim_wav, trimmed, SR)

        if abs(speed - 1.0) > 0.01:
            subprocess.run(
                [
                    ffmpeg, "-v", "error", "-y", "-i", trim_wav,
                    "-af", f"atempo={speed:.4f}",
                    "-ar", str(SR), "-ac", "1", output_wav,
                ],
                check=True,
            )
            final_a, _ = sf.read(output_wav, dtype="float32")
            new_dur = len(final_a) / SR
        else:
            os.replace(trim_wav, output_wav)
            new_dur = len(trimmed) / SR

        remapped = [
            (_remap_timestamp(off, actual_kept, speed), txt)
            for off, txt in boundaries
        ]
        return new_dur, remapped
    finally:
        for tmp in (raw_wav, trim_wav):
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def pick_beat_sfx(beat_idx, scene_idx, text="", explicit_sfx="", anim="", total_beats=4):
    """Choose a tasteful procedural sound effect (name, gain_db) synced to motion + content."""
    ex = (explicit_sfx or "").strip().lower()
    if ex in ("none", "off", "false", "0"):
        return None
    if ex and ex in sfx.LIB:
        db = -14.5 if ex in ("kaching", "impact", "party", "sparkle") else -12.5
        return (ex, db)

    an = (anim or "").strip().lower()
    if beat_idx == 0:
        return ("pop", -13.5) if scene_idx == 0 else ("bubble", -14.0)

    if an == "slam":
        return ("impact", -14.0)
    if _MONEY_RE.search(text or ""):
        return ("kaching", -15.5)
    if _NUM_RE.search(text or "") and beat_idx == 1:
        return ("ding", -15.5)
    if an in ("left", "right") and (beat_idx % 2 == 1):
        return ("bubble", -12.0)
    if an == "top":
        return ("pop", -12.5)

    if beat_idx == total_beats - 1 and total_beats >= 3:
        return ("pop", -12.5)
    return ("bubble", -12.0)


def mix_sfx_and_master(
    voice_wav,
    cues,
    output_wav,
    sfx_db=0.0,
    music_path=None,
    music_db=-26.0,
    ffmpeg="ffmpeg",
):
    """
    Normalize voice to -19 dB RMS, mix procedural SFX cues (and optional ducked
    background music), and master to -14 LUFS stereo WAV via FFmpeg.
    """
    voice_wav = str(voice_wav)
    output_wav = str(output_wav)
    v, sr = sf.read(voice_wav, dtype="float32")
    if v.ndim > 1:
        v = v.mean(1)
    if sr != SR:
        resamp = output_wav + ".rs.wav"
        subprocess.run(
            [ffmpeg, "-v", "error", "-y", "-i", voice_wav, "-ac", "1", "-ar", str(SR), resamp],
            check=True,
        )
        v, _ = sf.read(resamp, dtype="float32")
        os.remove(resamp)

    n = len(v)
    hop = int(0.02 * SR)
    if n > hop * 4:
        e = np.sqrt(np.convolve(v * v, np.ones(hop, dtype=np.float32) / hop, "same"))
        voiced_e = e[e > 0.3 * np.percentile(e, 95)] if np.any(e > 0) else e
        if len(voiced_e):
            rms = float(np.sqrt(np.mean(voiced_e * voiced_e))) + 1e-9
            v = v * min(4.0, (10.0 ** (-19.0 / 20.0)) / rms)

    mix = v.copy()

    if music_path and os.path.exists(music_path):
        mw = output_wav + ".music.wav"
        try:
            subprocess.run(
                [ffmpeg, "-v", "error", "-y", "-i", str(music_path), "-ac", "1", "-ar", str(SR), mw],
                check=True,
            )
            m, _ = sf.read(mw, dtype="float32")
            if m.ndim > 1:
                m = m.mean(1)
            m = np.resize(m, n) if len(m) < n else m[:n]
            m = m / (float(np.sqrt(np.mean(m * m))) + 1e-9) * (10.0 ** (music_db / 20.0))
            env = np.sqrt(np.convolve(v * v, np.ones(hop * 5, dtype=np.float32) / (hop * 5), "same"))
            duck = 1.0 - 0.55 * np.clip(env / (float(np.max(env)) + 1e-9) * 3.0, 0.0, 1.0)
            fi = min(n, int(0.3 * SR))
            fo = min(n, int(1.0 * SR))
            if fi > 1:
                m[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
            if fo > 1:
                m[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
            mix += m * duck
        finally:
            if os.path.exists(mw):
                os.remove(mw)

    lib = {}
    mixed_count = 0
    for t, name, db in cues:
        if not name or name not in sfx.LIB:
            continue
        if name not in lib:
            lib[name] = sfx.make(name)
        s = lib[name] * (10.0 ** ((db + sfx_db) / 20.0))
        idx = int(max(0.0, t) * SR)
        if idx < n:
            end = min(n, idx + len(s))
            mix[idx:end] += s[: end - idx]
            mixed_count += 1

    raw_mix = output_wav + ".mix.wav"
    sf.write(raw_mix, np.clip(mix, -1.0, 1.0).astype(np.float32), SR)

    try:
        subprocess.run(
            [
                ffmpeg, "-v", "error", "-y", "-i", raw_mix,
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.89:level=disabled",
                "-ar", str(SR), "-ac", "2", output_wav,
            ],
            check=True,
        )
    finally:
        if os.path.exists(raw_mix):
            os.remove(raw_mix)

    return mixed_count

# === EP103_AUTODUCK_AND_COMPACT ===
def mix_background_music_autoduck(voice_wav, music_path, out_wav, duck_db: float = -16.0, target_lufs: float = -14.0) -> dict:
    import shutil, subprocess
    from pathlib import Path
    v_p, o_p = Path(voice_wav), Path(out_wav)
    m_p = Path(music_path) if music_path else None
    o_p.parent.mkdir(parents=True, exist_ok=True)
    if not v_p.is_file(): return {"status": "missing_voice", "path": str(v_p)}
    ff = shutil.which("ffmpeg")
    if not ff or not m_p or not m_p.is_file():
        if v_p.resolve() != o_p.resolve(): shutil.copy2(v_p, o_p)
        return {"status": "fallback_voice_only", "path": str(o_p)}
    vol = max(0.05, min(0.45, 10 ** (duck_db / 20.0)))
    fc = f"[1:a]aloop=loop=-1:size=2e+09,volume={vol:.3f}[bg];[bg][0:a]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=240[duck];[0:a][duck]amix=inputs=2:duration=first,loudnorm=I={target_lufs}:TP=-1.5:LRA=11[out]"
    res = subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(v_p), "-i", str(m_p), "-filter_complex", fc, "-map", "[out]", str(o_p)], capture_output=True, text=True)
    if res.returncode != 0 or not o_p.is_file():
        if v_p.resolve() != o_p.resolve(): shutil.copy2(v_p, o_p)
        return {"status": "fallback_ffmpeg_error", "path": str(o_p)}
    return {"status": "mixed_autoduck", "path": str(o_p), "duck_db": duck_db, "lufs": target_lufs}
