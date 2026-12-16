"""Shared voice generator for MotionLab productions. Kokoro runs by default.

Reads a JSON cues file (or production-plan.json narration.cues) and produces:
  - voice.wav (48 kHz mono PCM)
  - voice_timings.json (exact cue start/end/duration timestamps)

Usage:
  tools/kokoro/.venv/Scripts/python.exe tools/kokoro/make_voice.py productions/<slug> --voice bm_george --speed 0.98
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS_DIR = HERE.parent
for p in (HERE, TOOLS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
from asset_cache import load_cached_kokoro_cue, save_cached_kokoro_cue  # noqa: E402
from text_norm import normalize_for_tts  # noqa: E402

MODEL_PATH = HERE / "kokoro-v1.0.onnx"
VOICES_PATH = HERE / "voices-v1.0.bin"

SR_KOKORO = 24000
SR_OUT = 48000


def trim_audio(samples: np.ndarray, sr: int) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak <= 0.0:
        return samples
    nz = np.where(np.abs(samples) > peak * 0.015)[0]
    if not len(nz):
        return samples
    lo = max(0, int(nz[0]) - int(0.030 * sr))
    hi = min(len(samples), int(nz[-1]) + int(0.065 * sr))
    out = samples[lo:hi].copy()
    fade = min(int(0.005 * sr), len(out) // 4)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        out[:fade] *= ramp
        out[-fade:] *= ramp[::-1]
    return out


def tts_text_for(text: str) -> str:
    return normalize_for_tts(text)


def infer_lang(voice: str) -> str:
    prefix = voice.split("_", 1)[0]
    return {
        "bf": "en-gb",
        "bm": "en-gb",
        "ef": "es",
        "em": "es",
        "ff": "fr-fr",
        "hf": "hi",
        "hm": "hi",
        "if": "it",
        "im": "it",
        "jf": "ja",
        "jm": "ja",
        "pf": "pt-br",
        "pm": "pt-br",
        "zf": "cmn",
        "zm": "cmn",
    }.get(prefix, "en-us")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Production directory (e.g. productions/my-short)")
    parser.add_argument("--cues-json", type=Path, help="Optional JSON file with [{id, text, pause_after}] or production-plan.json")
    parser.add_argument("--provider", choices=("kokoro", "elevenlabs"), default="kokoro")
    parser.add_argument("--voice", help="Provider voice ID (Kokoro defaults to bm_george)")
    parser.add_argument("--speed", type=float, default=1.10, help="Speaking speed (default: 1.10)")
    parser.add_argument("--lang", default=None, help="Language code override (auto-inferred from voice if omitted)")
    parser.add_argument("--lead-s", type=float, default=0.20, help="Initial silence lead-in in seconds (default: 0.20)")
    args = parser.parse_args()

    prod = args.production_dir.resolve()
    if args.provider == "elevenlabs":
        if any((prod / name).exists() for name in ("voice.wav", "voice_timings.json", "words.json", "mix.wav")):
            parser.error("This production already has narration or timing assets. Use a new production for ElevenLabs.")
        if args.lang is not None:
            parser.error("--lang is only supported by the Kokoro provider.")
        from elevenlabs_voice import DEFAULT_VOICE, MODEL, SAMPLE_RATE, ElevenLabsVoice

        args.voice = args.voice or DEFAULT_VOICE
        source_rate = SAMPLE_RATE
        lang = "auto"
    else:
        args.voice = args.voice or "bm_george"
        source_rate = SR_KOKORO
        lang = args.lang or infer_lang(args.voice)

    cues_path = args.cues_json or (prod / "voice_cues.json")
    if not cues_path.is_file():
        cues_path = prod / "production-plan.json"
    raw = json.loads(cues_path.read_text(encoding="utf-8-sig"))
    if isinstance(raw, dict):
        cue_list = raw.get("narration", {}).get("cues") or raw.get("cues") or []
    else:
        cue_list = raw
    if not cue_list:
        raise ValueError(f"No cues found in {cues_path}")
    if args.provider == "elevenlabs":
        if not math.isfinite(args.lead_s) or args.lead_s < 0:
            parser.error("--lead-s must be a finite, nonnegative number.")
        for idx, item in enumerate(cue_list):
            pause = float(item.get("pause_after", item.get("pause_after_s", 0.35 if idx < len(cue_list) - 1 else 0.0)))
            if not item["text"].strip() or not math.isfinite(pause) or pause < 0:
                parser.error(f"Cue {idx + 1} needs text and a finite, nonnegative pause.")

    kokoro = None
    elevenlabs = ElevenLabsVoice(args.voice, args.speed) if args.provider == "elevenlabs" else None
    cache_hits = 0
    lead = np.zeros(int(args.lead_s * source_rate), dtype=np.float32)
    pieces = [lead]
    cursor_s = len(lead) / source_rate if elevenlabs is not None else args.lead_s
    cue_timings = []

    for idx, item in enumerate(cue_list):
        cid = item.get("id", f"C{idx + 1:02d}")
        text = item["text"]
        pause_after = float(
            item.get("pause_after", item.get("pause_after_s", 0.35 if idx < len(cue_list) - 1 else 0.0))
        )
        if elevenlabs is not None:
            spoken = trim_audio(elevenlabs.synthesize(text), source_rate)
        else:
            tts_txt = tts_text_for(text)
            cached = load_cached_kokoro_cue(args.voice, args.speed, lang, tts_txt, sr=SR_KOKORO)
            if cached is not None:
                spoken = cached
                cache_hits += 1
            else:
                if kokoro is None:
                    from kokoro_onnx import Kokoro

                    kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
                raw_spoken, sr = kokoro.create(tts_txt, voice=args.voice, speed=args.speed, lang=lang)
                assert sr == SR_KOKORO
                spoken = trim_audio(raw_spoken.astype(np.float32), SR_KOKORO)
                save_cached_kokoro_cue(args.voice, args.speed, lang, tts_txt, spoken, sr=SR_KOKORO)
        dur_s = len(spoken) / source_rate
        start_s = round(cursor_s, 3)
        end_s = round(cursor_s + dur_s, 3)
        cue_timings.append({"id": cid, "start_s": start_s, "end_s": end_s, "dur_s": round(dur_s, 3), "text": text})
        pieces.append(spoken)
        cursor_s += dur_s
        if pause_after > 0:
            silence = np.zeros(int(pause_after * source_rate), dtype=np.float32)
            pieces.append(silence)
            cursor_s += len(silence) / source_rate if elevenlabs is not None else pause_after

    full_24k = np.concatenate(pieces)
    peak = float(np.max(np.abs(full_24k)))
    if peak > 0:
        full_24k = full_24k * (0.84 / peak)

    pcm = (np.clip(full_24k, -1.0, 1.0) * 32767.0).astype("<i2")
    voice_wav = prod / "voice.wav"
    with tempfile.TemporaryDirectory(prefix=".voice-", dir=prod) as tmp:
        source = Path(tmp) / "source.wav"
        output = Path(tmp) / "voice.wav"
        with wave.open(str(source), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(source_rate)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(source), "-ac", "1", "-ar", str(SR_OUT), "-c:a", "pcm_s16le", str(output)],
            check=True,
        )
        if elevenlabs is not None:
            # Windows rename refuses to replace the target. On POSIX, use an exclusive link.
            if sys.platform == "win32":
                output.rename(voice_wav)
            else:
                voice_wav.hardlink_to(output)
        else:
            output.replace(voice_wav)

    out = {
        "voice": args.voice,
        "speed": args.speed,
        "lang": lang,
        "sample_rate": SR_OUT,
        "total_duration_s": round(cursor_s, 3),
        "cues": cue_timings,
    }
    if elevenlabs is not None:
        out.update(provider="elevenlabs", model=MODEL)
    (prod / "voice_timings.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Generated {voice_wav}: {cursor_s:.3f}s ({len(cue_timings)} cues, {cache_hits} cached, voice={args.voice}, lang={lang})")


if __name__ == "__main__":
    main()
