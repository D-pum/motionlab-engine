"""Canonical provider-neutral narration entry point for MotionLab productions.

Defaults to local Chatterbox TTS on CUDA (Base variant + Whisper CPU word timing)
with optional ElevenLabs opt-in. Refuses Kokoro fallback and preserves existing
approved narration outputs unless --overwrite is explicitly specified.

Usage:
  .venv/Scripts/python.exe tools/make_voice.py productions/<slug>
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.text_norm import normalize_for_tts  # noqa: E402
from tools.voice_mastering import SAMPLE_RATE, write_delivery_wav  # noqa: E402

NARRATION_OUTPUTS = ("voice.wav", "voice_timings.json", "words.json", "mix.wav")


def chatterbox_python(repo_root: Path = REPO_ROOT) -> Path:
    """Return the verified .venv-chatterbox interpreter path."""
    env_python = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    return repo_root / ".venv-chatterbox" / env_python


def trim_audio(samples: np.ndarray, sr: int) -> np.ndarray:
    """Trim leading/trailing silence around a single synthesized cue clip."""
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


def existing_narration_files(prod: Path) -> list[str]:
    """Return names of any already-present narration or aligned timing files."""
    return [name for name in NARRATION_OUTPUTS if (prod / name).exists()]


def resolve_cues_path(prod: Path, cues_json: Path | None) -> Path:
    """Locate voice_cues.json (or explicit --cues-json), falling back to production-plan.json."""
    if cues_json is not None:
        if not cues_json.is_file():
            raise FileNotFoundError(f"Cues file not found: {cues_json}")
        return cues_json
    cues_path = prod / "voice_cues.json"
    if cues_path.is_file():
        return cues_path
    plan_path = prod / "production-plan.json"
    if plan_path.is_file():
        return plan_path
    raise FileNotFoundError(f"Neither voice_cues.json nor production-plan.json found in {prod}")


def load_cues(cues_path: Path) -> list[dict]:
    """Load non-empty narration cues from a MotionLab cues or plan JSON file."""
    raw = json.loads(cues_path.read_text(encoding="utf-8-sig"))
    cues = raw.get("narration", {}).get("cues") or raw.get("cues") or [] if isinstance(raw, dict) else raw
    if not isinstance(cues, list) or not cues:
        raise ValueError(f"No narration cues found in {cues_path}")
    return cues


def run_chatterbox(
    prod: Path,
    cues_path: Path,
    *,
    variant: str = "base",
    ref_wav: Path | None = None,
    exaggeration: float = 0.65,
    cfg_weight: float = 0.35,
    lead_s: float = 0.20,
    broadcast_eq: bool = True,
    overwrite: bool = False,
) -> None:
    """Invoke tools/tts_chatterbox_worker.py inside .venv-chatterbox cleanly."""
    interpreter = chatterbox_python()
    if not interpreter.is_file():
        raise FileNotFoundError(
            f"Chatterbox environment not found at {interpreter}. Install Python 3.11 + "
            "tools/chatterbox/requirements.txt into .venv-chatterbox (see README.md)."
        )
    if variant == "turbo" and ref_wav is None:
        raise ValueError("Chatterbox --variant turbo requires an explicit approved --ref-wav (5-10 s WAV).")
    if ref_wav is not None and not ref_wav.is_file():
        raise FileNotFoundError(f"Approved reference WAV not found: {ref_wav}")

    command = [
        str(interpreter),
        str(TOOLS_DIR / "tts_chatterbox_worker.py"),
        "--lines-file",
        str(cues_path.resolve()),
        "--out-wav",
        str(prod / "voice.wav"),
        "--out-words",
        str(prod / "words.json"),
        "--out-timings",
        str(prod / "voice_timings.json"),
        "--variant",
        variant,
        "--exaggeration",
        str(exaggeration),
        "--cfg-weight",
        str(cfg_weight),
        "--lead-s",
        str(lead_s),
        "--broadcast-eq" if broadcast_eq else "--no-broadcast-eq",
    ]
    if ref_wav is not None:
        command.extend(["--ref-wav", str(ref_wav.resolve())])
    if overwrite:
        command.append("--overwrite")

    proc = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        details = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part)
        raise RuntimeError(f"Chatterbox worker failed (exit {proc.returncode}):\n{details}")
    if proc.stdout.strip():
        print(proc.stdout.strip())


def run_elevenlabs(
    prod: Path,
    cues_path: Path,
    *,
    voice: str | None = None,
    speed: float = 1.0,
    lead_s: float = 0.20,
) -> None:
    """Synthesize cues via explicit optional ElevenLabs provider."""
    from tools.elevenlabs_voice import DEFAULT_VOICE, MODEL, SAMPLE_RATE as EL_SR, ElevenLabsVoice

    if not math.isfinite(lead_s) or lead_s < 0:
        raise ValueError("--lead-s must be a finite, nonnegative number.")

    cue_list = load_cues(cues_path)
    for idx, item in enumerate(cue_list):
        pause = float(item.get("pause_after", item.get("pause_after_s", 0.35 if idx < len(cue_list) - 1 else 0.0)))
        if not str(item.get("text", "")).strip() or not math.isfinite(pause) or pause < 0:
            raise ValueError(f"Cue {idx + 1} needs text and a finite, nonnegative pause.")

    voice_id = voice or DEFAULT_VOICE
    elevenlabs = ElevenLabsVoice(voice_id, speed)
    lead = np.zeros(int(lead_s * EL_SR), dtype=np.float32)
    pieces = [lead]
    cursor_s = len(lead) / EL_SR
    cue_timings = []

    for idx, item in enumerate(cue_list):
        cid = str(item.get("id", f"C{idx + 1:02d}"))
        text = str(item["text"])
        pause_after = float(
            item.get("pause_after", item.get("pause_after_s", 0.35 if idx < len(cue_list) - 1 else 0.0))
        )
        spoken = trim_audio(elevenlabs.synthesize(normalize_for_tts(text) or text), EL_SR)
        dur_s = len(spoken) / EL_SR
        start_s = round(cursor_s, 3)
        end_s = round(cursor_s + dur_s, 3)
        cue_timings.append(
            {"id": cid, "parent_id": cid, "start_s": start_s, "end_s": end_s, "dur_s": round(dur_s, 3), "text": text}
        )
        pieces.append(spoken)
        cursor_s += dur_s
        if pause_after > 0:
            silence = np.zeros(int(pause_after * EL_SR), dtype=np.float32)
            pieces.append(silence)
            cursor_s += len(silence) / EL_SR

    full = np.concatenate(pieces)
    peak = float(np.max(np.abs(full)))
    if peak > 0:
        full = full * (0.84 / peak)

    pcm = (np.clip(full, -1.0, 1.0) * 32767.0).astype("<i2")
    voice_wav = prod / "voice.wav"
    with tempfile.TemporaryDirectory(prefix=".voice-", dir=prod) as tmp:
        source = Path(tmp) / "source.wav"
        output = Path(tmp) / "voice.wav"
        with wave.open(str(source), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(EL_SR)
            wf.writeframes(pcm.tobytes())
        write_delivery_wav(source, output, broadcast_eq=False)
        output.replace(voice_wav)

    out = {
        "voice": voice_id,
        "speed": speed,
        "lang": "auto",
        "provider": "elevenlabs",
        "model": MODEL,
        "sample_rate": SAMPLE_RATE,
        "total_duration_s": round(cursor_s, 3),
        "cues": cue_timings,
    }
    (prod / "voice_timings.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {voice_wav}: {cursor_s:.3f}s ({len(cue_timings)} cues, provider=elevenlabs, voice={voice_id})")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Production directory (e.g. productions/my-short)")
    parser.add_argument("--cues-json", type=Path, help="Optional JSON file with cues or production-plan.json")
    parser.add_argument("--provider", default="chatterbox", help="Speech provider ('chatterbox' default, or 'elevenlabs')")
    parser.add_argument("--variant", choices=("base", "turbo"), default="base", help="Chatterbox variant (default: base)")
    parser.add_argument("--ref-wav", type=Path, help="Explicit approved 5-10 s reference WAV (required for turbo)")
    parser.add_argument("--exaggeration", type=float, default=0.65, help="Chatterbox base exaggeration (default: 0.65)")
    parser.add_argument("--cfg-weight", type=float, default=0.35, help="Chatterbox base cfg_weight (default: 0.35)")
    parser.add_argument("--lead-s", type=float, default=0.20, help="Initial silence lead-in in seconds (default: 0.20)")
    parser.add_argument("--broadcast-eq", action=argparse.BooleanOptionalAction, default=True, help="Apply broadcast EQ chain")
    parser.add_argument("--voice", help="ElevenLabs voice ID override (ElevenLabs provider only)")
    parser.add_argument("--speed", type=float, help="ElevenLabs speaking speed in [0.7, 1.2] (ElevenLabs provider only)")
    parser.add_argument("--overwrite", action="store_true", help="Allow overwriting existing voice.wav/words.json/voice_timings.json")
    args = parser.parse_args(argv)

    if args.provider == "kokoro":
        parser.error("Kokoro is retired from active production workflows. Use default Chatterbox or --provider elevenlabs.")
    if args.provider not in {"chatterbox", "elevenlabs"}:
        parser.error(f"Unsupported --provider {args.provider!r}; expected 'chatterbox' or 'elevenlabs'.")

    if args.provider == "chatterbox" and (args.voice is not None or args.speed is not None):
        parser.error(
            "Chatterbox does not support Kokoro/ElevenLabs --voice or --speed flags; "
            "use --variant (base/turbo), --ref-wav, --exaggeration, and --cfg-weight."
        )

    prod = args.production_dir.resolve()
    if not prod.is_dir():
        parser.error(f"Production directory not found: {prod}")

    existing = existing_narration_files(prod)
    if existing and not args.overwrite:
        parser.error(
            "Refusing to overwrite existing approved narration artifacts ("
            + ", ".join(existing)
            + "). Pass --overwrite to replace them, or skip narration regeneration."
        )

    cues_path = resolve_cues_path(prod, args.cues_json)
    load_cues(cues_path)

    if args.provider == "elevenlabs":
        run_elevenlabs(
            prod,
            cues_path,
            voice=args.voice,
            speed=1.0 if args.speed is None else args.speed,
            lead_s=args.lead_s,
        )
        return

    run_chatterbox(
        prod,
        cues_path,
        variant=args.variant,
        ref_wav=args.ref_wav,
        exaggeration=args.exaggeration,
        cfg_weight=args.cfg_weight,
        lead_s=args.lead_s,
        broadcast_eq=args.broadcast_eq,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()
