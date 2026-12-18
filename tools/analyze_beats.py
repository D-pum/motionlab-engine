"""Extract a beat grid and prominent audio onsets on the source clock."""
import argparse
import json
import subprocess
from pathlib import Path

import librosa
import numpy as np


def analyze(source: Path) -> dict:
    rate, hop = 22050, 256
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(source), "-ac", "1", "-ar", str(rate),
        "-f", "f32le", "pipe:1",
    ])
    audio = np.frombuffer(raw, dtype=np.float32)
    onset = librosa.onset.onset_strength(y=audio, sr=rate, hop_length=hop)
    tempo, frames = librosa.beat.beat_track(
        onset_envelope=onset, sr=rate, hop_length=hop, trim=False,
    )
    peaks = librosa.onset.onset_detect(
        onset_envelope=onset, sr=rate, hop_length=hop, units="frames",
    )
    strengths = onset[peaks]
    threshold = float(np.percentile(strengths, 70)) if len(strengths) else float("inf")
    maximum = max(float(strengths.max()), 1e-9) if len(strengths) else 1.0
    return {
        "source": source.name, "duration_s": round(len(audio) / rate, 6),
        "bpm": round(float(np.asarray(tempo).reshape(-1)[0]), 2),
        "beats": [round(float(t), 4) for t in librosa.frames_to_time(frames, sr=rate, hop_length=hop)],
        "transients": [round(float(frame * hop / rate), 4) for frame in peaks],
        "heavy_transients": [
            {"t": round(float(frame * hop / rate), 4), "strength": round(float(onset[frame] / maximum), 3)}
            for frame in peaks if onset[frame] >= threshold
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.source)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['bpm']:.2f} BPM; {len(result['beats'])} beats; {len(result['heavy_transients'])} heavy transients")


if __name__ == "__main__":
    main()
