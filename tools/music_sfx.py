"""Shared procedural music instruments, foley SFX, and 50 ms envelope-ducked stem mixer.

Adapted from the Stickman cartoon-short-kit sound helpers for MotionLab productions.
"""
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000


def midi(m: float) -> float:
    return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


def load_audio(path: str | Path, target_len: int | None = None, sr: int = SR) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    sig = np.frombuffer(raw, np.float32).copy()
    if target_len is None:
        return sig
    out = np.zeros(target_len, np.float32)
    n = min(target_len, len(sig))
    out[:n] = sig[:n]
    return out


def write_wav(path: str | Path, signal: np.ndarray, sr: int = SR) -> None:
    pcm = (np.clip(signal, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def place(buf: np.ndarray, sig: np.ndarray, t0: float, gain: float = 1.0, sr: int = SR) -> None:
    i = round(t0 * sr)
    j = min(len(buf), i + len(sig))
    if i < len(buf) and j > i and i >= 0:
        buf[i:j] += sig[: j - i] * gain
    elif i < 0 and j > 0:
        buf[0:j] += sig[-i : j - i] * gain


def lp_fast(x: np.ndarray, cutoff: float, sr: int = SR) -> np.ndarray:
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    X *= 1.0 / (1.0 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def hp_fast(x: np.ndarray, cutoff: float, sr: int = SR) -> np.ndarray:
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    X *= 1.0 - 1.0 / (1.0 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def env(n: int, a: float = 0.005, r: float = 0.2, sr: int = SR) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / sr
    return (np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / r)).astype(np.float32)


def noise(d: float, rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    return rng.standard_normal(round(d * sr)).astype(np.float32)


# ---------------- Musical Instruments ----------------

def pluck(f: float, dur: float = 0.35, bright: float = 0.5, sr: int = SR) -> np.ndarray:
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = sum((bright ** k) * np.sin(2.0 * np.pi * f * (k + 1) * t) / (k + 1) for k in range(6))
    return (s * env(n, 0.003, dur * 0.35, sr)).astype(np.float32)


def marimba(f: float, dur: float = 0.32, sr: int = SR) -> np.ndarray:
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = np.sin(2.0 * np.pi * f * t) + 0.35 * np.sin(2.0 * np.pi * (4.0 * f) * t) * np.exp(-t * 28.0)
    return (s * env(n, 0.002, dur * 0.3, sr)).astype(np.float32)


def bass_note(f: float, dur: float = 0.45, sr: int = SR) -> np.ndarray:
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = np.sin(2.0 * np.pi * f * t) + 0.45 * np.sin(2.0 * np.pi * (2.0 * f) * t) * np.exp(-t * 8.0)
    return lp_fast((s * env(n, 0.006, dur * 0.45, sr)).astype(np.float32), 650, sr)


def pad_chord(freqs: list[float], dur: float, sr: int = SR) -> np.ndarray:
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = sum(np.sin(2.0 * np.pi * f * t) + 0.25 * np.sin(2.0 * np.pi * (2.0 * f) * t) for f in freqs) / max(1, len(freqs))
    att = np.minimum(1.0, t / 0.35)
    rel = np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.35))
    return lp_fast((s * att * rel).astype(np.float32), 1400, sr)


def brass(fs: list[float], dur: float, sr: int = SR) -> np.ndarray:
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = np.zeros(n, dtype=np.float64)
    for f in fs:
        ph = 2.0 * np.pi * f * t + 0.003 * np.sin(2.0 * np.pi * 5.0 * t)
        s += sum(np.sin((k + 1) * ph) / (k + 1) ** 1.3 for k in range(8))
    a = np.minimum(1.0, t / 0.08) * np.clip((dur - t) / 0.15, 0.0, 1.0)
    return lp_fast((s * a).astype(np.float32), 1800, sr) / max(1, len(fs))


def drum(kind: str, rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    if kind == "kick":
        n = int(0.35 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        f = 50.0 + 90.0 * np.exp(-t * 30.0)
        return (np.sin(2.0 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 9.0)).astype(np.float32)
    if kind == "hat":
        n = int(0.08 * sr)
        t = np.arange(n, dtype=np.float32) / sr
        return hp_fast((rng.standard_normal(n).astype(np.float32) * np.exp(-t * 55.0)), 5500, sr) * 0.4
    n = int(0.18 * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = rng.standard_normal(n) * np.exp(-t * 28.0) * 0.6 + np.sin(2.0 * np.pi * 190.0 * t) * np.exp(-t * 20.0) * 0.5
    return hp_fast(s.astype(np.float32), 300, sr)


def pulse_note(f: float, dur: float = 0.14, duty: float = 0.25, sr: int = SR) -> np.ndarray:
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    sq = np.where((t * f) % 1.0 < duty, 1.0, -1.0).astype(np.float32)
    return lp_fast((sq * env(n, 0.003, dur * 0.35, sr)).astype(np.float32), 3600, sr)


# ---------------- Foley & SFX ----------------

def thunk(f0: float = 90.0, d: float = 0.3, rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(1)
    n = int(d * sr)
    t = np.arange(n, dtype=np.float32) / sr
    tone = np.sin(2.0 * np.pi * f0 * t * (1.0 + 0.6 * np.exp(-t * 40.0))) * np.exp(-t * 14.0)
    body = lp_fast(noise(d, rng, sr), 1200, sr) * np.exp(-t * 30.0) * 0.5
    return (tone + body).astype(np.float32)


def rumble(d: float, rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(2)
    n = int(d * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = lp_fast(noise(d, rng, sr), 160, sr) * 3.0 * np.minimum(1.0, t / 0.15) * np.exp(-t / (d * 0.45))
    return s.astype(np.float32)


def crash(d: float = 1.2, rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(3)
    n = int(d * sr)
    t = np.arange(n, dtype=np.float32) / sr
    s = np.zeros(n, np.float32)
    for _ in range(14):
        tk = rng.uniform(0, d * 0.6)
        i = int(tk * sr)
        g = thunk(float(rng.uniform(60, 160)), 0.35, rng, sr) * float(rng.uniform(0.3, 0.9))
        s[i : i + len(g)] += g[: n - i]
    s += lp_fast(noise(d, rng, sr), 2500, sr) * np.exp(-t * 3.0) * 0.25
    return s


def ting(sr: int = SR) -> np.ndarray:
    n = int(1.2 * sr)
    t = np.arange(n, dtype=np.float32) / sr
    return (sum(np.sin(2.0 * np.pi * f * t) * np.exp(-t * k) for f, k in [(2093, 4), (3136, 6), (4186, 8)]) * 0.3).astype(np.float32)


def sting(sr: int = SR) -> np.ndarray:
    n = int(2.0 * sr)
    t = np.arange(n, dtype=np.float32) / sr
    low = np.sin(2.0 * np.pi * 41.0 * t) * np.exp(-t * 1.5) * 1.2
    hit = lp_fast(noise(2.0, np.random.default_rng(5), sr), 900, sr) * np.exp(-t * 6.0) * 0.8
    stab = brass([midi(45), midi(48), midi(51)], 1.4, sr)
    s = low + hit
    s[: len(stab)] += stab * 2.2 * np.exp(-np.arange(len(stab), dtype=np.float32) / sr * 2.0)
    return s.astype(np.float32)


def snap(rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(7)
    d = 0.5
    n = int(d * sr)
    t = np.arange(n, dtype=np.float32) / sr
    return (hp_fast(noise(d, rng, sr), 800, sr) * np.exp(-t * 18.0) * 1.4 + np.pad(thunk(120, 0.4, rng, sr), (0, n - int(0.4 * sr))) * 0.6).astype(np.float32)


def whoosh(d: float = 0.5, rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(9)
    n = int(d * sr)
    t = np.arange(n, dtype=np.float32) / sr
    return (lp_fast(noise(d, rng, sr), 1500, sr) * np.sin(np.pi * t / d) ** 2 * 0.6).astype(np.float32)


def hydraulic_hiss(d: float = 1.4, rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(13)
    n = int(d * sr)
    t = np.arange(n, dtype=np.float32) / sr
    hiss = hp_fast(lp_fast(noise(d, rng, sr), 4200, sr), 900, sr) * np.sin(np.pi * t / d) * 0.35
    hum = np.sin(2.0 * np.pi * (82.0 + 38.0 * (t / d)) * t) * np.sin(np.pi * t / d) * 0.45
    return (hiss + hum).astype(np.float32)


def ratchet_clank(rng: np.random.Generator | None = None, sr: int = SR) -> np.ndarray:
    rng = rng or np.random.default_rng(14)
    n = int(0.28 * sr)
    t = np.arange(n, dtype=np.float32) / sr
    ring = (np.sin(2.0 * np.pi * 420.0 * t) + 0.6 * np.sin(2.0 * np.pi * 790.0 * t)) * np.exp(-t * 24.0) * 0.4
    hit = thunk(110.0, 0.28, rng, sr)[:n]
    return (ring + hit * 0.85).astype(np.float32)


def pop(f0: float = 520.0, sr: int = SR) -> np.ndarray:
    n = int(0.11 * sr)
    t = np.arange(n, dtype=np.float32) / sr
    f = f0 * (1.0 + 1.4 * t / 0.11)
    return (np.sin(2.0 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 32.0)).astype(np.float32)


# ---------------- Mastering / Mixing ----------------

def active_rms(sig: np.ndarray, sr: int = SR) -> float:
    blk = max(1, int(0.1 * sr))
    trimmed = sig[: (len(sig) // blk) * blk]
    if not len(trimmed):
        return float(np.sqrt(np.mean(sig.astype(np.float64) ** 2)))
    levels = np.sqrt(np.mean(trimmed.reshape(-1, blk).astype(np.float64) ** 2, axis=1))
    active = levels > max(float(levels.max()) * 0.08, 0.0003)
    if not np.any(active):
        return float(np.sqrt(np.mean(levels ** 2)))
    return float(np.sqrt(np.mean(levels[active] ** 2)))


def mix_stems(
    voice: np.ndarray,
    music: np.ndarray,
    sfx: np.ndarray,
    out_path: str | Path,
    duck_strength: float = 0.48,
    music_ratio: float = 0.36,
    sfx_ratio: float = 0.42,
    sr: int = SR,
) -> float:
    n = len(voice)
    music = np.pad(music[:n], (0, max(0, n - len(music))))
    sfx = np.pad(sfx[:n], (0, max(0, n - len(sfx))))

    v_rms = max(active_rms(voice, sr), 1e-6)
    m_rms = max(float(np.sqrt(np.mean(music.astype(np.float64) ** 2))), 1e-9)
    s_rms = max(active_rms(sfx, sr), 1e-9)

    music = music * ((v_rms * music_ratio) / m_rms)
    sfx = sfx * ((v_rms * sfx_ratio) / s_rms)
    v_peak = max(float(np.max(np.abs(voice))), 1e-4)
    s_peak = max(float(np.max(np.abs(sfx))), 1e-9)
    sfx *= min(1.0, (v_peak * 0.72) / s_peak)

    # O(N) 50 ms envelope-follower ducking of music (and subtle duck on SFX bed) under active speech
    win = max(1, int(0.05 * sr))
    pad_l = win // 2
    pad_r = win - 1 - pad_l
    padded = np.pad(np.abs(voice), (pad_l, pad_r), mode="constant")
    cs = np.empty(len(padded) + 1, dtype=np.float64)
    cs[0] = 0.0
    np.cumsum(padded, out=cs[1:])
    env_v = ((cs[win:] - cs[:-win]) / win).astype(np.float32)
    duck = 1.0 - duck_strength * np.clip(env_v / max(float(env_v.max()) * 0.25, 1e-5), 0.0, 1.0)

    mix = voice + music * duck + sfx * (0.85 + 0.15 * duck)
    mix = np.tanh(mix * 0.95) / np.tanh(0.95)
    fade = min(len(mix), int(0.04 * sr))
    if fade > 0:
        mix[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    write_wav(out_path, mix, sr)
    return v_rms
