"""Segment-level lossless patching: re-render one beat and splice into master.mp4 at keyframe boundaries via FFmpeg -c:v copy."""
from __future__ import annotations

import argparse
import bisect
import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
HW_CONFIG_PATH = REPO_ROOT / "core" / "hwConfig.json"
DEFAULT_HF_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"


def _probe_video_meta(video_path: Path) -> dict[str, Any]:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,r_frame_rate,pix_fmt,time_base,nb_frames:format=duration",
            "-of",
            "json",
            str(video_path),
        ],
        stdin=subprocess.DEVNULL,
    ).decode("utf-8")
    data = json.loads(out)
    stream = data["streams"][0]
    dur = float(data["format"]["duration"])
    tb_parts = str(stream.get("time_base", "1/15360")).split("/")
    timescale = int(tb_parts[1]) if len(tb_parts) == 2 and tb_parts[0] == "1" else 15360

    kf_raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-skip_frame",
            "nokey",
            "-show_entries",
            "frame=pts_time",
            "-of",
            "csv=p=0",
            str(video_path),
        ],
        stdin=subprocess.DEVNULL,
    ).decode("utf-8")
    keyframes = sorted(
        {round(float(line.strip().rstrip(",")), 6) for line in kf_raw.splitlines() if line.strip().rstrip(",")}
    )
    if not keyframes or keyframes[0] > 0.01:
        keyframes.insert(0, 0.0)
    return {"duration": dur, "timescale": timescale, "keyframes": keyframes, **stream}


def _snap_to_keyframes(start_s: float, end_s: float, keyframes: list[float], total_dur: float) -> tuple[float, float]:
    idx_lo = max(0, bisect.bisect_right(keyframes, start_s + 1e-4) - 1)
    k_start = keyframes[idx_lo]
    idx_hi = bisect.bisect_left(keyframes, end_s - 1e-4)
    k_end = keyframes[idx_hi] if idx_hi < len(keyframes) else total_dur
    if k_end <= k_start:
        k_end = total_dur
    return k_start, k_end


def patch_segment(
    production_dir: Path,
    *,
    start_s: float,
    end_s: float,
    master_name: str = "master.mp4",
    keyframe_step_s: float = 2.0,
    quality: str = "delivery",
) -> dict[str, Any]:
    prod = production_dir.resolve()
    master_path = prod / master_name
    if not master_path.is_file():
        raise FileNotFoundError(f"Master MP4 not found: {master_path}")

    hw = json.loads(HW_CONFIG_PATH.read_text(encoding="utf-8")) if HW_CONFIG_PATH.is_file() else {}
    hf_cli = Path(hw.get("hyperframes", {}).get("cli_path") or DEFAULT_HF_CLI)
    enc = hw.get("encoder", {})
    chr_cfg = hw.get("chromium", {})

    meta = _probe_video_meta(master_path)
    total_dur = meta["duration"]
    timescale = meta["timescale"]
    keyframes = meta["keyframes"]

    k_start, k_end = _snap_to_keyframes(start_s, end_s, keyframes, total_dur)
    seg_dur = round(k_end - k_start, 6)
    if seg_dur <= 0:
        raise ValueError(f"Invalid aligned segment [{k_start}, {k_end}]")

    t0 = time.perf_counter()
    tmp_dir = Path(tempfile.mkdtemp(prefix="ml_patch_seg_"))
    try:
        patch_clip = tmp_dir / "patch_seg.mp4"
        # Note: omit --gpu on segment render so HyperFrames honors --keyframe-interval cleanly for exact GOP matching
        cmd = [
            "node",
            str(hf_cli),
            "render",
            "--quality",
            quality,
            "--start",
            f"{k_start:.6f}",
            "--end",
            f"{k_end:.6f}",
            "--keyframe-interval",
            str(max(1, int(round(keyframe_step_s)))),
            "--workers",
            str(chr_cfg.get("workers", 2)),
            "-o",
            str(patch_clip),
        ]
        if chr_cfg.get("browser_gpu", True):
            cmd.append("--browser-gpu")

        t_render0 = time.perf_counter()
        subprocess.run(cmd, cwd=str(prod), check=True, stdin=subprocess.DEVNULL)
        render_s = round(time.perf_counter() - t_render0, 3)

        parts: list[Path] = []
        if k_start > 0.01:
            pre = tmp_dir / "pre.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(master_path),
                    "-t",
                    f"{k_start:.6f}",
                    "-an",
                    "-c:v",
                    "copy",
                    "-video_track_timescale",
                    str(timescale),
                    str(pre),
                ],
                check=True,
                stdin=subprocess.DEVNULL,
            )
            parts.append(pre)

        patch_v = tmp_dir / "patch_v.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(patch_clip),
                "-t",
                f"{seg_dur:.6f}",
                "-an",
                "-c:v",
                "copy",
                "-video_track_timescale",
                str(timescale),
                str(patch_v),
            ],
            check=True,
            stdin=subprocess.DEVNULL,
        )
        parts.append(patch_v)

        if k_end < total_dur - 0.01:
            post = tmp_dir / "post.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-ss",
                    f"{k_end:.6f}",
                    "-i",
                    str(master_path),
                    "-an",
                    "-c:v",
                    "copy",
                    "-avoid_negative_ts",
                    "make_zero",
                    "-video_track_timescale",
                    str(timescale),
                    str(post),
                ],
                check=True,
                stdin=subprocess.DEVNULL,
            )
            parts.append(post)

        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in parts) + "\n",
            encoding="utf-8",
        )
        video_joined = tmp_dir / "video_joined.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c:v",
                "copy",
                str(video_joined),
            ],
            check=True,
            stdin=subprocess.DEVNULL,
        )

        patched_out = tmp_dir / "patched_master.mp4"
        mix_wav = prod / "mix.wav"
        if mix_wav.is_file():
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(video_joined),
                    "-i",
                    str(mix_wav),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-ar",
                    "48000",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(patched_out),
                ],
                check=True,
                stdin=subprocess.DEVNULL,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(video_joined),
                    "-i",
                    str(master_path),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0?",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "copy",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(patched_out),
                ],
                check=True,
                stdin=subprocess.DEVNULL,
            )

        backup = prod / f"{master_path.stem}.prepatch.mp4"
        shutil.copy2(master_path, backup)
        shutil.move(str(patched_out), str(master_path))
        new_meta = _probe_video_meta(master_path)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return {
        "master_path": str(master_path),
        "requested_range_s": [start_s, end_s],
        "aligned_keyframe_range_s": [k_start, k_end],
        "available_keyframes_s": keyframes,
        "render_segment_s": render_s,
        "total_patch_s": round(time.perf_counter() - t0, 3),
        "video_stream_copy": True,
        "old_duration_s": round(total_dur, 3),
        "new_duration_s": round(new_meta["duration"], 3),
        "new_nb_frames": new_meta.get("nb_frames"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Episode directory under productions/<slug>")
    parser.add_argument("--start", type=float, required=True, help="Beat start time in seconds")
    parser.add_argument("--end", type=float, required=True, help="Beat end time in seconds")
    parser.add_argument("--master", default="master.mp4", help="Master MP4 filename (default: master.mp4)")
    parser.add_argument("--keyframe-step", type=float, default=2.0, help="Keyframe boundary step in seconds (default: 2.0)")
    parser.add_argument("--quality", default="delivery", choices=["draft", "looks", "delivery"])
    args = parser.parse_args()

    res = patch_segment(
        args.production_dir,
        start_s=args.start,
        end_s=args.end,
        master_name=args.master,
        keyframe_step_s=args.keyframe_step,
        quality=args.quality,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
