"""Global static asset cache manager for MotionLab (Blender studio rig, HDRIs, fonts, foley, and legacy Kokoro cache)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import wave
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
CACHE_ROOT = REPO_ROOT / "tools" / "cache"
BLENDER_CACHE_DIR = CACHE_ROOT / "blender"
HDRI_CACHE_DIR = CACHE_ROOT / "hdri"
FONTS_CACHE_DIR = CACHE_ROOT / "fonts"
FOLEY_CACHE_DIR = CACHE_ROOT / "foley"
KOKORO_CACHE_DIR = CACHE_ROOT / "kokoro_wavs"
FOLEY_LIBRARY_DIR = REPO_ROOT / "assets" / "sfx"


def ensure_cache_dirs() -> dict[str, Path]:
    dirs = {
        "root": CACHE_ROOT,
        "blender": BLENDER_CACHE_DIR,
        "hdri": HDRI_CACHE_DIR,
        "fonts": FONTS_CACHE_DIR,
        "foley": FOLEY_CACHE_DIR,
        "kokoro_wavs": KOKORO_CACHE_DIR,
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def kokoro_cue_key(voice: str, speed: float, lang: str, tts_text: str) -> str:
    payload = f"{voice}|{speed:.4f}|{lang}|{tts_text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:24]


def load_cached_kokoro_cue(
    voice: str, speed: float, lang: str, tts_text: str, sr: int = 48000
) -> np.ndarray | None:
    ensure_cache_dirs()
    key = kokoro_cue_key(voice, speed, lang, tts_text)
    wav_path = KOKORO_CACHE_DIR / f"{key}.wav"
    if not wav_path.is_file():
        return None
    try:
        with wave.open(str(wav_path), "rb") as w:
            if w.getframerate() != sr or w.getnchannels() != 1 or w.getsampwidth() != 2:
                return None
            raw = w.readframes(w.getnframes())
        return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32767.0
    except (OSError, wave.Error):
        return None


def save_cached_kokoro_cue(
    voice: str, speed: float, lang: str, tts_text: str, samples: np.ndarray, sr: int = 48000
) -> Path:
    ensure_cache_dirs()
    key = kokoro_cue_key(voice, speed, lang, tts_text)
    wav_path = KOKORO_CACHE_DIR / f"{key}.wav"
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return wav_path


def link_or_copy_font(src_or_name: str | Path, dest_dir: Path) -> Path | None:
    """Resolve a font from tools/cache/fonts or copy it into cache for future episodes."""
    ensure_cache_dirs()
    dest_dir.mkdir(parents=True, exist_ok=True)
    p = Path(src_or_name)
    cached = FONTS_CACHE_DIR / p.name
    if p.is_file() and not cached.is_file():
        shutil.copy2(p, cached)
    target_src = cached if cached.is_file() else (p if p.is_file() else None)
    if target_src is None:
        return None
    out = dest_dir / target_src.name
    if not out.exists():
        shutil.copy2(target_src, out)
    return out


def index_foley_library() -> dict[str, str]:
    """Scan assets/sfx and tools/cache/foley for reusable CC0 audio files."""
    ensure_cache_dirs()
    index: dict[str, str] = {}
    for folder in (FOLEY_LIBRARY_DIR, FOLEY_CACHE_DIR):
        if not folder.is_dir():
            continue
        for f in sorted(folder.rglob("*")):
            if f.is_file() and f.suffix.lower() in {".wav", ".mp3", ".ogg"}:
                index[f.name] = str(f)
    idx_file = FOLEY_CACHE_DIR / "index.json"
    idx_file.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return index


def cache_summary() -> dict[str, Any]:
    dirs = ensure_cache_dirs()
    summary: dict[str, Any] = {}
    for name, path in dirs.items():
        if name == "root":
            continue
        files = [f for f in path.rglob("*") if f.is_file()]
        total_bytes = sum(f.stat().st_size for f in files)
        summary[name] = {
            "path": str(path),
            "files": len(files),
            "size_mb": round(total_bytes / (1024 * 1024), 3),
        }
    foley_idx = index_foley_library()
    summary["foley_library_indexed"] = len(foley_idx)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Print global asset cache summary")
    args = parser.parse_args()
    info = cache_summary()
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
