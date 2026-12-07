"""Audit audio loudness (Integrated LUFS & True Peak dBFS) via FFmpeg ebur128.

Modes:
  bed       Standalone SFX/ambience bed: -43.0 LUFS (±1.5 LU), True Peak <= -22.0 dBFS.
  voice_mix Combined voice + SFX mix:   -16.0 LUFS (±1.5 LU), True Peak <= -1.5 dBFS.
"""
import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

TARGETS = {
    "bed": {
        "target_lufs": -43.0,
        "tolerance_lu": 1.5,
        "max_tp_dbfs": -22.0,
        "label": "Standalone SFX/ambience bed",
    },
    "voice_mix": {
        "target_lufs": -16.0,
        "tolerance_lu": 1.5,
        "max_tp_dbfs": -1.5,
        "label": "Combined voice + SFX mix",
    },
}


def measure_ebur128(audio_path: Path) -> dict:
    """Run FFmpeg ebur128=peak=true and parse Summary Integrated LUFS, LRA, and True Peak dBFS."""
    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(audio_path),
        "-af",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    stderr = proc.stderr

    summary_idx = stderr.rfind("Summary:")
    tail = stderr[summary_idx:] if summary_idx != -1 else stderr

    i_match = re.search(r"Integrated loudness:\s*\r?\n\s*I:\s*([-\d.]+|[-]?inf)\s*LUFS", tail)
    lra_match = re.search(r"Loudness range:\s*\r?\n\s*LRA:\s*([-\d.]+)\s*LU", tail)
    tp_match = re.search(r"True peak:\s*\r?\n\s*Peak:\s*([-\d.]+|[-]?inf)\s*dBFS", tail)

    if not i_match or not tp_match:
        raise RuntimeError(f"Could not parse FFmpeg ebur128 Summary for {audio_path}:\n{tail}")

    integrated_lufs = float("-inf") if "inf" in i_match.group(1) else float(i_match.group(1))
    true_peak_dbfs = float("-inf") if "inf" in tp_match.group(1) else float(tp_match.group(1))
    lra_lu = float(lra_match.group(1)) if lra_match else None

    return {
        "file": str(audio_path),
        "integrated_lufs": integrated_lufs,
        "true_peak_dbfs": true_peak_dbfs,
        "lra_lu": lra_lu,
    }


def check_audio(audio_path: Path, mode: str) -> tuple[bool, dict]:
    """Measure and validate audio against the locked mode thresholds."""
    spec = TARGETS[mode]
    stats = measure_ebur128(audio_path)

    i_lufs = stats["integrated_lufs"]
    tp_dbfs = stats["true_peak_dbfs"]
    lo = spec["target_lufs"] - spec["tolerance_lu"]
    hi = spec["target_lufs"] + spec["tolerance_lu"]

    reasons = []
    if not math.isfinite(i_lufs) or not (lo <= i_lufs <= hi):
        reasons.append(
            f"Integrated loudness {i_lufs:.2f} LUFS outside [{lo:.1f}, {hi:.1f}] LUFS"
        )
    if not math.isfinite(tp_dbfs) or tp_dbfs > spec["max_tp_dbfs"]:
        reasons.append(
            f"True peak {tp_dbfs:.2f} dBFS exceeds cap {spec['max_tp_dbfs']:.1f} dBFS"
        )

    passed = len(reasons) == 0
    stats.update(
        {
            "mode": mode,
            "mode_label": spec["label"],
            "target_lufs": spec["target_lufs"],
            "tolerance_lu": spec["tolerance_lu"],
            "max_tp_dbfs": spec["max_tp_dbfs"],
            "passed": passed,
            "failures": reasons,
        }
    )
    return passed, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="WAV/MP4/audio file to audit")
    parser.add_argument(
        "--mode",
        choices=sorted(TARGETS.keys()),
        default="bed",
        help="bed (-43 LUFS, <= -22 dBFS) or voice_mix (-16 LUFS, <= -1.5 dBFS)",
    )
    parser.add_argument("--json-out", type=Path, help="Optional path to write JSON stats")
    args = parser.parse_args()

    passed, stats = check_audio(args.audio, args.mode)
    if args.json_out:
        args.json_out.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    status = "PASS" if passed else "FAIL"
    print(
        f"Audio Audit [{args.mode}] {status}: "
        f"I={stats['integrated_lufs']:.2f} LUFS (target {stats['target_lufs']:.1f} ±{stats['tolerance_lu']:.1f}), "
        f"TP={stats['true_peak_dbfs']:.2f} dBFS (cap {stats['max_tp_dbfs']:.1f} dBFS), "
        f"LRA={stats['lra_lu']} LU"
    )
    if not passed:
        for reason in stats["failures"]:
            print(f"  - {reason}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
