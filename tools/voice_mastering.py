"""Shared 48 kHz mono narration mastering for MotionLab's local engines."""

import subprocess
import wave
from pathlib import Path

SAMPLE_RATE = 48000
BROADCAST_FILTER = (
    "highpass=f=80,"
    "equalizer=f=180:width_type=o:width=1.2:g=2.5,"
    "equalizer=f=3500:width_type=o:width=1.5:g=2.5,"
    "acompressor=threshold=-18dB:ratio=3:attack=10:release=120,"
    "alimiter=limit=0.95:latency=1,"
    "loudnorm=I=-16:TP=-1.5:LRA=7"
)


def write_delivery_wav(source: Path, output: Path, *, broadcast_eq: bool) -> None:
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(source)]
    if broadcast_eq:
        with wave.open(str(source), "rb") as wav:
            samples = round(wav.getnframes() * SAMPLE_RATE / wav.getframerate())
        # Keep the mastered file on the cue clock after loudnorm's internal resampling.
        command.extend([
            "-af", f"{BROADCAST_FILTER},aresample={SAMPLE_RATE},apad,atrim=end_sample={samples}",
        ])
    command.extend(["-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(output)])
    subprocess.run(command, check=True)
