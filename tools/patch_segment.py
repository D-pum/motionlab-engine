"""Segment-level lossless patching: re-render one beat and splice into master.mp4 at keyframe boundaries via FFmpeg -c:v copy."""
from __future__ import annotations

import argparse
import bisect
import json
import math
import os
import shutil
import subprocess
import tempfile
import time
from fractions import Fraction
from pathlib import Path
from typing import Any

try:
    from .hyperframes_runtime import render_hyperframes
except ImportError:  # Direct script invocation
    from hyperframes_runtime import render_hyperframes


def _probe_video_meta(video_path: Path) -> dict[str, Any]:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,r_frame_rate,pix_fmt,time_base,nb_frames,duration:format=duration",
            "-of",
            "json",
            str(video_path),
        ],
        stdin=subprocess.DEVNULL,
    ).decode("utf-8")
    data = json.loads(out)
    stream = data["streams"][0]
    dur = float(stream.get("duration", data["format"]["duration"]))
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
    return {**stream, "duration": dur, "timescale": timescale, "keyframes": keyframes}


def _snap_to_keyframes(start_s: float, end_s: float, keyframes: list[float], total_dur: float) -> tuple[float, float]:
    idx_lo = max(0, bisect.bisect_right(keyframes, start_s + 1e-4) - 1)
    k_start = keyframes[idx_lo]
    idx_hi = bisect.bisect_left(keyframes, end_s - 1e-4)
    k_end = keyframes[idx_hi] if idx_hi < len(keyframes) else total_dur
    if k_end <= k_start:
        k_end = total_dur
    return k_start, k_end


def _ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True, stdin=subprocess.DEVNULL)


def patch_segment(
    production_dir: Path,
    *,
    start_s: float,
    end_s: float,
    master_name: str = "master.mp4",
    keyframe_step_s: float = 2.0,
    quality: str = "delivery",
    gpu: bool | None = None,
    browser_gpu: bool | None = None,
    timeout_s: float | None = None,
) -> dict[str, Any]:
    prod = production_dir.resolve()
    master_path = prod / master_name
    if not master_path.is_file():
        raise FileNotFoundError(f"Master MP4 not found: {master_path}")
    meta = _probe_video_meta(master_path)
    total_dur = meta["duration"]
    fps = Fraction(meta["r_frame_rate"])
    if not all(math.isfinite(t) for t in (start_s, end_s)) or not (0 <= start_s < end_s <= total_dur + float(1 / (2 * fps)) and start_s < total_dur):
        raise ValueError(f"Expected 0 <= start < end <= {total_dur:.6f}")
    k_start, k_end = _snap_to_keyframes(start_s, min(end_s, total_dur), meta["keyframes"], total_dur)
    start_frame = round(k_start * fps)
    end_frame = round(k_end * fps)
    if end_frame <= start_frame:
        raise ValueError("Aligned segment contains no frames")
    # Use exact frame boundaries rather than the rounded ffprobe timestamps.
    k_start, k_end = float(start_frame / fps), float(end_frame / fps)
    segment_frames = end_frame - start_frame
    video_args = ("-an", "-c:v", "copy", "-video_track_timescale", str(meta["timescale"]))
    t0 = time.perf_counter()
    source_stat = master_path.stat()
    scratch_parent = prod.parent if master_path.is_relative_to(prod) else master_path.parent
    with tempfile.TemporaryDirectory(prefix="ml_patch_seg_", dir=scratch_parent) as tmp:
        tmp_dir = Path(tmp)
        patch_clip = tmp_dir / "patch_seg.mp4"
        # Software patches by default because GPU encoders can ignore the forced GOP interval.
        result = render_hyperframes(prod, patch_clip, quality=quality, gpu=False if gpu is None else gpu,
                                    browser_gpu=browser_gpu, timeout_s=timeout_s, fps=str(fps),
                                    start_sec=k_start, end_sec=k_end, keyframe_interval=keyframe_step_s,
                                    metrics_path=prod / ".hyperframes" / "patch-render-metrics.json")
        patch_meta = _probe_video_meta(patch_clip)
        for field in ("codec_name", "width", "height", "pix_fmt", "r_frame_rate"):
            if patch_meta[field] != meta[field]:
                raise ValueError(f"Patch {field} differs from master: {patch_meta[field]} != {meta[field]}")
        if int(patch_meta["nb_frames"]) != segment_frames:
            raise RuntimeError(f"Expected {segment_frames} patch frames, got {patch_meta['nb_frames']}")
        patch_video = tmp_dir / "patch_v.mp4"
        _ffmpeg("-i", str(patch_clip), *video_args, str(patch_video))

        total_frames = int(meta["nb_frames"])
        boundaries = [t for t, frame in ((k_start, start_frame), (k_end, end_frame)) if 0 < frame < total_frames]
        if boundaries:
            _ffmpeg("-i", str(master_path), *video_args, "-f", "segment", "-segment_times",
                    ",".join(f"{t:.9f}" for t in boundaries), "-segment_time_delta", str(float(1 / (2 * fps))),
                    "-reset_timestamps", "1", str(tmp_dir / "original_%02d.mp4"))
        parts: list[tuple[Path, int]] = []
        if start_frame:
            parts.append((tmp_dir / "original_00.mp4", start_frame))
        parts.append((patch_video, segment_frames))
        if end_frame < total_frames:
            parts.append((tmp_dir / f"original_{len(boundaries):02d}.mp4", total_frames - end_frame))
        concat_list = tmp_dir / "concat.txt"
        lines = []
        for part, count in parts:
            if int(_probe_video_meta(part)["nb_frames"]) != count:
                raise RuntimeError(f"Unexpected frame count in {part.name}; master preserved")
            lines.extend([f"file '{part.name}'", f"duration {float(count / fps):.9f}"])
        concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")
        joined = tmp_dir / "video_joined.mp4"
        _ffmpeg("-f", "concat", "-safe", "0", "-i", str(concat_list), *video_args, str(joined))

        patched_out = tmp_dir / "patched_master.mp4"
        mix_wav = prod / "mix.wav"
        if mix_wav.is_file():
            _ffmpeg("-i", str(joined), "-i", str(mix_wav), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", f"apad=whole_dur={total_dur:.9f},atrim=duration={total_dur:.9f}", "-movflags", "+faststart", str(patched_out))
        else:
            _ffmpeg("-i", str(joined), "-i", str(master_path), "-map", "0:v:0", "-map", "1:a:0?",
                    "-c", "copy", "-movflags", "+faststart", str(patched_out))
        new_meta = _probe_video_meta(patched_out)
        if int(new_meta["nb_frames"]) != total_frames or abs(new_meta["duration"] - total_dur) > float(1 / fps):
            raise RuntimeError("Patched master changed video duration or frame count; master preserved")
        _ffmpeg("-xerror", "-i", str(patched_out), "-f", "null", "-")
        current_stat = master_path.stat()
        if (current_stat.st_mtime_ns, current_stat.st_size) != (source_stat.st_mtime_ns, source_stat.st_size):
            raise RuntimeError("Master changed during patch; master preserved")
        backup = master_path.with_name(f"{master_path.stem}.prepatch.mp4")
        shutil.copy2(master_path, backup)
        os.replace(patched_out, master_path)

    return {
        "master_path": str(master_path),
        "backup_path": str(backup),
        "requested_range_s": [start_s, end_s],
        "aligned_keyframe_range_s": [k_start, k_end],
        "available_keyframes_s": meta["keyframes"],
        "render_segment_s": result["metrics"]["renderSeconds"],
        "render_metrics": result["metrics"],
        "total_patch_s": round(time.perf_counter() - t0, 3),
        "video_stream_copy": True,
        "old_duration_s": round(total_dur, 3),
        "new_duration_s": round(new_meta["duration"], 3),
        "new_nb_frames": new_meta["nb_frames"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Episode directory under productions/<slug>")
    parser.add_argument("--start", type=float, required=True, help="Beat start time in seconds")
    parser.add_argument("--end", type=float, required=True, help="Beat end time in seconds")
    parser.add_argument("--master", default="master.mp4", help="Master MP4 filename (default: master.mp4)")
    parser.add_argument("--keyframe-step", type=float, default=2.0, help="Keyframe boundary step in seconds (default: 2.0)")
    parser.add_argument("--quality", default="delivery", choices=["draft", "looks", "delivery"])
    parser.add_argument("--gpu", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--browser-gpu", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--timeout", type=float, default=None)
    args = parser.parse_args()

    res = patch_segment(
        args.production_dir,
        start_s=args.start,
        end_s=args.end,
        master_name=args.master,
        keyframe_step_s=args.keyframe_step,
        quality=args.quality,
        gpu=args.gpu,
        browser_gpu=args.browser_gpu,
        timeout_s=args.timeout,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
