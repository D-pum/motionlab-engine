# Procedural `sound.py` Pattern

Set `DURATION` to match the final visual/audio duration (e.g. `max(last_cue_end + tail, total_duration)`).

```python
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "workflows" / "audits"))

import music_sfx as S  # noqa: E402
from audit_audio import check_audio  # noqa: E402

DURATION = 60.0
COUNT = round(S.SR * DURATION)


def compose_music(rng: np.random.Generator) -> np.ndarray:
    music = np.zeros(COUNT, dtype=np.float32)
    # Build scene-by-scene pads, plucks, marimba/bass pulses aligned to cut timestamps
    return music


def compose_sfx(rng: np.random.Generator) -> np.ndarray:
    fx = np.zeros(COUNT, dtype=np.float32)
    # Place whoosh/pop on cuts, thunk/snap/ting on visual state transitions
    return fx


def main() -> None:
    rng = np.random.default_rng(2027)
    music = compose_music(rng)
    fx = compose_sfx(rng)

    bed_raw = HERE / "_bed_raw.wav"
    S.write_wav(bed_raw, np.tanh((music * 0.25 + fx * 0.45) * 0.9) * 0.5)
    sfx_mix = HERE / "sfx_mix.wav"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(bed_raw),
        "-af", f"highpass=f=45,loudnorm=I=-16.0:TP=-1.5:LRA=7,volume=-27.0dB,aresample=48000,apad,atrim=end_sample={COUNT}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(sfx_mix),
    ], check=True)
    bed_raw.unlink()
    ok_bed, bed_report = check_audio(sfx_mix, "bed")
    if not ok_bed:
        raise RuntimeError(f"Bed audit failed: {bed_report}")
    (HERE / "bed-audit.json").write_text(json.dumps(bed_report, indent=2), encoding="utf-8")

    # Preserve the measured bed at unity when the voice enters.
    if not (HERE / "voice.wav").is_file():
        return
    mix_wav = HERE / "mix.wav"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(HERE / "voice.wav"), "-i", str(sfx_mix),
        "-filter_complex",
        "[0:a]highpass=f=45,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2.8:LRA=7,"
        f"aresample=48000,apad,atrim=end_sample={COUNT}[vo];"
        "[vo][1:a]amix=inputs=2:duration=first:normalize=0",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(mix_wav),
    ], check=True)
    ok_mix, mix_report = check_audio(mix_wav, "voice_mix")
    if not ok_mix:
        raise RuntimeError(f"Mix audit failed: {mix_report}")
    (HERE / "voice-mix-audit.json").write_text(json.dumps(mix_report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
```

For an unvoiced film, skip `voice.wav` and `mix.wav`, target `sfx_mix.wav` (`bed` mode), and mount `sfx_mix.wav` as the render audio.
