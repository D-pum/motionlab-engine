"""Editable procedural audio and voice-mix script for a MotionLab episode."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = (
    Path(os.environ["MOTIONLAB_ROOT"])
    if "MOTIONLAB_ROOT" in os.environ
    else next((p for p in (HERE, *HERE.parents) if (p / "tools" / "music_sfx.py").is_file()), HERE.parents[1])
)
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "workflows" / "audits"))

import music_sfx as S  # noqa: E402
from audit_audio import check_audio  # noqa: E402

DEFAULT_DURATION_S = __DURATION__


def resolve_duration(explicit_duration: float | None = None) -> float:
    if explicit_duration and explicit_duration > 0:
        return float(explicit_duration)
    plan_path = HERE / "production-plan.json"
    if plan_path.is_file():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan_dur = plan.get("output", {}).get("duration_s")
        if plan_dur and float(plan_dur) > 0:
            return float(plan_dur)
    return DEFAULT_DURATION_S


def compose_music(rng: np.random.Generator, count: int) -> np.ndarray:
    music = np.zeros(count, dtype=np.float32)
    # Build scene-aligned bed layers with tools/music_sfx helpers.
    return music


def compose_sfx(rng: np.random.Generator, count: int) -> np.ndarray:
    fx = np.zeros(count, dtype=np.float32)
    # Place transition/emphasis cues with S.place(fx, cue, t_sec).
    return fx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, help="Override total duration in seconds")
    parser.add_argument(
        "--bed-only",
        action="store_true",
        help="Build and audit sfx_mix.wav only (skip voice.wav/mix.wav even if present)",
    )
    args = parser.parse_args()

    duration = resolve_duration(args.duration)
    count = round(S.SR * duration)
    rng = np.random.default_rng(2027)
    music = compose_music(rng, count)
    fx = compose_sfx(rng, count)

    if not np.any(music) and not np.any(fx):
        raise RuntimeError(
            "Both music and SFX stems are silent; compose non-silent stems in "
            "compose_music()/compose_sfx() or omit the audio lane for silent cuts."
        )

    bed_raw = HERE / "_bed_raw.wav"
    S.write_wav(bed_raw, np.tanh((music * 0.25 + fx * 0.45) * 0.9) * 0.5)
    sfx_mix = HERE / "sfx_mix.wav"
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(bed_raw),
                "-af",
                f"highpass=f=45,loudnorm=I=-16.0:TP=-1.5:LRA=7,volume=-27.0dB,aresample=48000,apad,atrim=end_sample={count}",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "pcm_s24le",
                str(sfx_mix),
            ],
            check=True,
        )
    finally:
        bed_raw.unlink(missing_ok=True)

    ok_bed, bed_report = check_audio(sfx_mix, "bed")
    if not ok_bed:
        raise RuntimeError(f"Bed audit failed: {bed_report}")
    (HERE / "bed-audit.json").write_text(json.dumps(bed_report, indent=2), encoding="utf-8")

    voice_wav = HERE / "voice.wav"
    if args.bed_only or not voice_wav.is_file():
        return

    mix_wav = HERE / "mix.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(voice_wav),
            "-i",
            str(sfx_mix),
            "-filter_complex",
            "[0:a]highpass=f=45,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2.8:LRA=7,"
            f"aresample=48000,apad,atrim=end_sample={count}[vo];"
            "[vo][1:a]amix=inputs=2:duration=first:normalize=0",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s24le",
            str(mix_wav),
        ],
        check=True,
    )
    ok_mix, mix_report = check_audio(mix_wav, "voice_mix")
    if not ok_mix:
        raise RuntimeError(f"Mix audit failed: {mix_report}")
    (HERE / "voice-mix-audit.json").write_text(json.dumps(mix_report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
