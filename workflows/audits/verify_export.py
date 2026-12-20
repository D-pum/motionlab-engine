"""Post-encode MotionLab MP4 export verification: full FFmpeg decode, stream/pix_fmt probe,
audio loudness & truncation checks, full-duration blackdetect, EOF-closed near-freeze detection,
bounded qc_exceptions, voice sync correlation, and fresh contact sheet verification."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np

from audit_audio import check_audio

DEFAULT_BLACK_MIN_DUR = 0.30
DEFAULT_BLACK_PIX_TH = 0.06
DEFAULT_FREEZE_NOISE = 0.002
DEFAULT_FREEZE_MIN_DUR = 2.0


def run_cmd(args: list[str]) -> bytes:
    return subprocess.check_output(args)


def parse_fps(rate_str: str) -> float:
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        den_f = float(den)
        return float(num) / den_f if den_f else 0.0
    return float(rate_str)


def find_voiced_windows(
    ref_pcm: np.ndarray,
    offset_s: float,
    clip_dur_s: float,
    rate: int = 8000,
    count: int = 6,
) -> list[float]:
    """Automatically pick active voiced centers inside [offset_s, offset_s + clip_dur_s] for sync correlation."""
    start_idx = int(round(offset_s * rate))
    end_idx = min(len(ref_pcm), int(round((offset_s + clip_dur_s) * rate)))
    win_len = int(0.45 * rate)
    margin = int(0.15 * rate)
    if end_idx - start_idx < win_len + 2 * margin:
        return []
    step = max(1, (end_idx - start_idx - win_len - 2 * margin) // (count * 4))
    candidates = []
    for idx in range(start_idx + margin, end_idx - win_len - margin, step):
        seg = ref_pcm[idx : idx + win_len]
        rms = float(np.sqrt(np.mean(seg * seg)))
        if rms > 0.02:
            candidates.append((rms, (idx - start_idx) / rate))
    if not candidates:
        return []
    bucket_size = clip_dur_s / count
    chosen = []
    for b in range(count):
        lo = b * bucket_size
        hi = (b + 1) * bucket_size
        in_bucket = [c for c in candidates if lo <= c[1] < hi]
        if in_bucket:
            in_bucket.sort(key=lambda x: x[0], reverse=True)
            chosen.append(round(in_bucket[0][1], 3))
    return chosen


def _associate_shot(start_s: float, end_s: float, plan: dict[str, Any], range_offset_s: float = 0.0) -> str | None:
    mid = range_offset_s + (start_s + end_s) * 0.5
    cur = 0.0
    for idx, shot in enumerate(plan.get("shots") or []):
        sid = str(shot.get("id") or f"S{idx + 1:02d}")
        s0 = float(shot.get("start_s", cur))
        dur = shot.get("duration_s")
        s1 = float(shot["end_s"]) if "end_s" in shot else (s0 + float(dur) if dur is not None else cur)
        if s1 > s0 and s0 - 0.05 <= mid <= s1 + 0.05:
            return sid
        if s1 > cur:
            cur = s1
    return None


def _subtract_intervals(
    span: tuple[float, float],
    excused: list[tuple[float, float]],
) -> list[tuple[float, float]]:
    """Return residual sub-intervals of `span` not covered by any excused range."""
    segments = [span]
    for ex_a, ex_b in excused:
        next_segs: list[tuple[float, float]] = []
        for s_a, s_b in segments:
            if ex_b <= s_a or ex_a >= s_b:
                next_segs.append((s_a, s_b))
            else:
                if s_a < ex_a:
                    next_segs.append((s_a, ex_a))
                if ex_b < s_b:
                    next_segs.append((ex_b, s_b))
        segments = next_segs
    return [(a, b) for a, b in segments if (b - a) > 1e-4]


def _validate_exceptions(
    raw_exceptions: list[dict[str, Any]],
    *,
    full_duration_s: float,
    range_start_s: float,
    range_end_s: float,
) -> tuple[list[dict[str, Any]], list[str]]:
    valid: list[dict[str, Any]] = []
    errors: list[str] = []
    for idx, exc in enumerate(raw_exceptions):
        if not isinstance(exc, dict):
            errors.append(f"qc_exceptions[{idx}] must be an object.")
            continue
        kind = str(exc.get("kind") or "").strip().lower()
        if kind not in {"black", "transition", "hold", "freeze"}:
            errors.append(f"qc_exceptions[{idx}]: invalid kind {kind!r}")
            continue
        try:
            st = float(exc["start"])
            en = float(exc["end"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"qc_exceptions[{idx}]: numeric start and end required.")
            continue
        reason = str(exc.get("reason") or "").strip()
        if not reason:
            errors.append(f"qc_exceptions[{idx}]: non-empty reason required.")
            continue
        if st < -1e-4 or en <= st or en > full_duration_s + 0.08:
            errors.append(
                f"qc_exceptions[{idx}]: interval [{st:.2f}, {en:.2f}] outside valid media bounds [0, {full_duration_s:.2f}]."
            )
            continue
        span_len = en - st
        if full_duration_s > 0.5 and span_len >= max(1.0, full_duration_s * 0.60):
            errors.append(
                f"Blanket qc_exceptions[{idx}] ({span_len:.2f}s of {full_duration_s:.2f}s) is forbidden."
            )
            continue

        # Map timeline-space exception into clip-relative window if verifying a preview sub-range
        mapped_start = max(0.0, st - range_start_s)
        mapped_end = min(range_end_s - range_start_s, en - range_start_s)
        if mapped_end <= mapped_start:
            continue

        valid.append({
            "kind": kind,
            "timeline_start": round(st, 4),
            "timeline_end": round(en, 4),
            "clip_start": round(mapped_start, 4),
            "clip_end": round(mapped_end, 4),
            "reason": reason,
            "reviewed": bool(exc.get("reviewed", True if kind == "transition" else False)),
            "requires_review": bool(exc.get("requires_review", kind in {"hold", "freeze"})),
            "reviewer": exc.get("reviewer"),
        })
    if full_duration_s > 0.5 and valid:
        total_excused = sum(v["timeline_end"] - v["timeline_start"] for v in valid)
        if total_excused >= max(1.0, full_duration_s * 0.65):
            errors.append(
                f"Blanket cumulative qc_exceptions total ({total_excused:.2f}s of {full_duration_s:.2f}s) is forbidden."
            )
    return valid, errors


def run_blackdetect(
    video_path: Path,
    *,
    duration_s: float,
    min_dur: float = DEFAULT_BLACK_MIN_DUR,
    pix_th: float = DEFAULT_BLACK_PIX_TH,
) -> dict[str, Any]:
    proc = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(video_path),
            "-an", "-vf", f"blackdetect=d={min_dur:.3f}:pix_th={pix_th:.3f}",
            "-f", "null", "-",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {
            "status": "unavailable",
            "returncode": proc.returncode,
            "error": (proc.stderr or proc.stdout).strip()[:400],
            "intervals": [],
        }

    intervals: list[dict[str, Any]] = []
    for m in re.finditer(
        r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)",
        proc.stderr,
    ):
        st = float(m.group(1))
        en = float(m.group(2))
        intervals.append({
            "start": round(st, 4),
            "end": round(en, 4),
            "duration": round(float(m.group(3)), 4),
            "edge": "opening" if st <= 0.05 else ("trailing" if en >= duration_s - 0.08 else "mid"),
        })
    return {
        "status": "ok",
        "returncode": 0,
        "thresholds": {"min_duration_s": min_dur, "pix_th": pix_th},
        "intervals": intervals,
    }


def _parse_freezedetect_stderr(stderr_text: str, duration_s: float, min_dur: float) -> list[dict[str, Any]]:
    """Parse FFmpeg freezedetect output, closing any open freeze_start at decoded EOF."""
    events: list[dict[str, Any]] = []
    open_start: float | None = None
    for line in stderr_text.splitlines():
        m_start = re.search(r"lavfi\.freezedetect\.freeze_start:\s*([\d.]+)", line)
        if m_start:
            open_start = float(m_start.group(1))
            continue
        m_end = re.search(r"lavfi\.freezedetect\.freeze_end:\s*([\d.]+)", line)
        if m_end and open_start is not None:
            en = float(m_end.group(1))
            dur = max(0.0, en - open_start)
            if dur >= min_dur - 1e-4:
                events.append({
                    "start": round(open_start, 4),
                    "end": round(en, 4),
                    "duration": round(dur, 4),
                    "open_at_eof": False,
                })
            open_start = None
    if open_start is not None and duration_s > open_start:
        dur = max(0.0, duration_s - open_start)
        if dur >= min_dur - 1e-4:
            events.append({
                "start": round(open_start, 4),
                "end": round(duration_s, 4),
                "duration": round(dur, 4),
                "open_at_eof": True,
            })
    return events


def run_freezedetect(
    video_path: Path,
    *,
    duration_s: float,
    noise: float = DEFAULT_FREEZE_NOISE,
    min_dur: float = DEFAULT_FREEZE_MIN_DUR,
    vf_prefix: str | None = None,
) -> dict[str, Any]:
    filt = f"{vf_prefix},freezedetect=n={noise}:d={min_dur:.3f}" if vf_prefix else f"freezedetect=n={noise}:d={min_dur:.3f}"
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-an", "-vf", filt, "-f", "null", "-"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {
            "status": "unavailable",
            "returncode": proc.returncode,
            "error": (proc.stderr or proc.stdout).strip()[:400],
            "intervals": [],
        }
    return {
        "status": "ok",
        "returncode": 0,
        "thresholds": {"noise": noise, "min_duration_s": min_dur},
        "intervals": _parse_freezedetect_stderr(proc.stderr, duration_s, min_dur),
    }


def _check_frame0_lit(video_path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video_path), "-frames:v", "1", "-vf", "format=gray", "-f", "rawvideo", "-"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        return {"status": "unavailable", "frame0_mean_luma": None, "frame0_lit": False}
    arr = np.frombuffer(proc.stdout, dtype=np.uint8).astype(np.float32)
    mean_luma = float(np.mean(arr)) if arr.size else 0.0
    p95 = float(np.percentile(arr, 95)) if arr.size else 0.0
    return {
        "status": "ok",
        "frame0_mean_luma": round(mean_luma, 3),
        "frame0_p95_luma": round(p95, 3),
        "frame0_lit": mean_luma > 3.0 or p95 > 12.0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Rendered MP4 file to verify")
    parser.add_argument("--visual-video", type=Path, default=None, help="Optional caption-free visual lane MP4 for isolated freeze check")
    parser.add_argument("--plan", type=Path, help="Optional production-plan.json (reads width/height/fps/duration/qc_exceptions)")
    parser.add_argument("--exceptions", type=Path, help="Optional JSON file holding qc_exceptions list")
    parser.add_argument("--width", type=int, help="Expected width in px")
    parser.add_argument("--height", type=int, help="Expected height in px")
    parser.add_argument("--fps", type=float, help="Expected frame rate")
    parser.add_argument("--start", type=float, default=0.0, help="Preview start offset in seconds")
    parser.add_argument("--end", type=float, help="Preview end offset in seconds")
    parser.add_argument("--duration", type=float, help="Expected clip duration in seconds")
    parser.add_argument("--pix-fmt", default="yuv420p", help="Expected video pixel format (default yuv420p)")
    parser.add_argument("--audio-channels", type=int, default=2, help="Expected audio channel count (default 2)")
    parser.add_argument("--audio-mode", choices=["bed", "voice_mix", "skip"], default="voice_mix", help="Audio loudness audit mode")
    parser.add_argument("--voice", type=Path, help="Optional reference voice.wav for 8 kHz sync correlation and truncation check")
    parser.add_argument("--max-sync-ms", type=float, default=20.0, help="Max allowed voice sync drift in ms (default 20)")
    parser.add_argument("--min-corr", type=float, default=0.75, help="Min Pearson correlation on voiced sync windows (default 0.75)")
    parser.add_argument("--max-freeze-frames", type=int, default=30, help="Fail if >= N consecutive identical frames occur (0 to disable)")
    parser.add_argument("--black-duration", type=float, default=DEFAULT_BLACK_MIN_DUR, help="Blackdetect threshold duration in s (default 0.30)")
    parser.add_argument("--black-pix-th", type=float, default=DEFAULT_BLACK_PIX_TH, help="Blackdetect luminance threshold (default 0.06)")
    parser.add_argument("--freeze-noise", type=float, default=DEFAULT_FREEZE_NOISE, help="Near-freeze noise floor (default 0.002)")
    parser.add_argument("--freeze-duration", type=float, default=DEFAULT_FREEZE_MIN_DUR, help="Near-freeze minimum duration in s (default 2.0)")
    parser.add_argument("--sheet-out", type=Path, help="Optional contact sheet output path (.jpg or .png)")
    parser.add_argument("--samples", type=int, default=8, help="Number of evenly spaced frames in the contact sheet (default 8)")
    parser.add_argument("--decode-log", type=Path, help="Optional path to save FFmpeg full-decode stderr log")
    parser.add_argument("--json-out", type=Path, help="Optional JSON summary output path")
    args = parser.parse_args()

    if not args.video.is_file():
        print(json.dumps({"passed": False, "failures": [f"Video not found: {args.video}"]}), file=sys.stderr)
        sys.exit(1)

    plan: dict[str, Any] = {}
    if args.plan and args.plan.is_file():
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    elif (args.video.parent / "production-plan.json").is_file():
        plan = json.loads((args.video.parent / "production-plan.json").read_text(encoding="utf-8"))

    out_cfg = plan.get("output", {})
    exp_width = args.width or out_cfg.get("width")
    exp_height = args.height or out_cfg.get("height")
    exp_fps = args.fps or out_cfg.get("fps")
    exp_duration = args.duration
    if exp_duration is None:
        if args.end is not None:
            exp_duration = args.end - args.start
        elif out_cfg.get("duration_s"):
            exp_duration = float(out_cfg["duration_s"]) - args.start

    failures: list[str] = []
    diagnostics: list[dict[str, Any]] = []
    check_statuses: dict[str, str] = {}

    def record_fail(category: str, message: str, *, severity: str = "error", extra: dict[str, Any] | None = None) -> None:
        failures.append(message)
        diag = {"category": category, "severity": severity, "message": message}
        if extra:
            diag.update(extra)
        diagnostics.append(diag)

    # 1. Full FFmpeg decode
    decode_proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(args.video), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    if args.decode_log:
        args.decode_log.parent.mkdir(parents=True, exist_ok=True)
        args.decode_log.write_text(decode_proc.stderr, encoding="utf-8")
    full_decode_ok = decode_proc.returncode == 0 and not decode_proc.stderr.strip()
    check_statuses["full_decode"] = "pass" if full_decode_ok else "fail"
    if not full_decode_ok:
        record_fail("decode", f"Full decode failed (exit={decode_proc.returncode}): {decode_proc.stderr.strip()[:300]}")

    # 2. Stream probe (enforce pix_fmt & audio channels as well as codec/size/fps/sample_rate/frames)
    probe_proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries",
            "stream=codec_type,codec_name,pix_fmt,width,height,r_frame_rate,nb_frames,nb_read_frames,sample_rate,channels,duration:format=duration",
            "-count_frames", "-of", "json", str(args.video),
        ],
        capture_output=True,
        text=True,
    )
    if probe_proc.returncode != 0:
        check_statuses["stream_probe"] = "unavailable"
        record_fail("probe", f"ffprobe failed (exit={probe_proc.returncode}): {probe_proc.stderr.strip()}")
        meta: dict[str, Any] = {}
    else:
        meta = json.loads(probe_proc.stdout)
        check_statuses["stream_probe"] = "pass"

    video_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
    audio_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "audio"]
    decoded_dur_s = float(meta.get("format", {}).get("duration") or 0.0)

    if not video_streams:
        v_stream: dict[str, Any] = {}
        record_fail("video_stream", "No video stream found.")
    else:
        v_stream = video_streams[0]
        if not decoded_dur_s:
            decoded_dur_s = float(v_stream.get("duration") or 0.0)
        if v_stream.get("codec_name") != "h264":
            record_fail("video_stream", f"Expected h264 video codec, got {v_stream.get('codec_name')}")
        if args.pix_fmt and v_stream.get("pix_fmt") != args.pix_fmt:
            record_fail("video_stream", f"Expected {args.pix_fmt} pixel format, got {v_stream.get('pix_fmt')}")
        if exp_width and int(v_stream.get("width", 0)) != int(exp_width):
            record_fail("video_stream", f"Expected width {exp_width}, got {v_stream.get('width')}")
        if exp_height and int(v_stream.get("height", 0)) != int(exp_height):
            record_fail("video_stream", f"Expected height {exp_height}, got {v_stream.get('height')}")
        actual_fps = parse_fps(v_stream.get("r_frame_rate", "0/1"))
        if exp_fps and abs(actual_fps - float(exp_fps)) > 0.05:
            record_fail("video_stream", f"Expected fps {exp_fps}, got {actual_fps:.3f}")
        actual_frames = int(v_stream.get("nb_read_frames") or v_stream.get("nb_frames") or 0)
        if exp_duration and exp_fps:
            expected_frames = round(float(exp_duration) * float(exp_fps))
            if actual_frames != expected_frames:
                record_fail("video_stream", f"Expected {expected_frames} frames, got {actual_frames}")

    if not audio_streams:
        a_stream: dict[str, Any] = {}
        record_fail("audio_stream", "No audio stream found.")
    else:
        a_stream = audio_streams[0]
        if a_stream.get("codec_name") != "aac":
            record_fail("audio_stream", f"Expected aac audio codec, got {a_stream.get('codec_name')}")
        if int(a_stream.get("sample_rate", 0)) != 48000:
            record_fail("audio_stream", f"Expected 48000 Hz audio, got {a_stream.get('sample_rate')}")
        if args.audio_channels and int(a_stream.get("channels", 0)) != int(args.audio_channels):
            record_fail("audio_stream", f"Expected {args.audio_channels} audio channels (stereo), got {a_stream.get('channels')}")

    # 3. Audio loudness audit
    audio_audit = None
    if args.audio_mode == "skip":
        check_statuses["audio_audit"] = "skipped"
    elif not audio_streams:
        check_statuses["audio_audit"] = "fail"
    else:
        try:
            audio_ok, audio_audit = check_audio(args.video, args.audio_mode)
            check_statuses["audio_audit"] = "pass" if audio_ok else "fail"
            if not audio_ok:
                for msg in audio_audit.get("failures", ["Audio audit failed"]):
                    record_fail("audio_loudness", msg)
        except Exception as exc:
            check_statuses["audio_audit"] = "unavailable"
            record_fail("audio_loudness", f"Audio audit failed to execute: {exc}")

    # 4. Validate bounded qc_exceptions
    raw_exc = plan.get("qc_exceptions", [])
    if args.exceptions and args.exceptions.is_file():
        loaded_exc = json.loads(args.exceptions.read_text(encoding="utf-8"))
        raw_exc = loaded_exc.get("qc_exceptions", loaded_exc) if isinstance(loaded_exc, dict) else loaded_exc

    full_timeline_dur = float(out_cfg.get("duration_s") or decoded_dur_s or (exp_duration or 0.0))
    clip_end_rel = args.end if args.end is not None else (args.start + (decoded_dur_s or float(exp_duration or 0.0)))
    validated_exceptions, exc_errors = _validate_exceptions(
        raw_exc or [],
        full_duration_s=max(full_timeline_dur, decoded_dur_s),
        range_start_s=args.start,
        range_end_s=clip_end_rel,
    )
    for err in exc_errors:
        record_fail("qc_exceptions", err)

    # 5. Frame-0 luma + full-duration blackdetect
    frame0_info = _check_frame0_lit(args.video)
    check_statuses["frame0"] = "pass" if frame0_info.get("frame0_lit") else ("unavailable" if frame0_info["status"] == "unavailable" else "fail")
    if frame0_info["status"] == "unavailable":
        record_fail("frame0", "Failed to read first video frame.")
    elif not frame0_info["frame0_lit"]:
        # Still check if t=0 is explicitly covered by a black exception? Plan forbids dark lead-ins unless intentionally documented transition.
        excused_t0 = [e for e in validated_exceptions if e["kind"] in {"black", "transition"} and e["clip_start"] <= 0.05]
        if not excused_t0:
            record_fail("frame0", f"Frame 0 is black/unlit (mean_luma={frame0_info['frame0_mean_luma']})")

    black_report = run_blackdetect(
        args.video,
        duration_s=decoded_dur_s,
        min_dur=args.black_duration,
        pix_th=args.black_pix_th,
    )
    black_unexcused: list[dict[str, Any]] = []
    black_excused: list[dict[str, Any]] = []
    if black_report["status"] == "unavailable":
        check_statuses["black_gaps"] = "unavailable"
        record_fail("black_gaps", f"blackdetect analyzer failed: {black_report.get('error')}")
    else:
        allowed_black_spans = [
            (e["clip_start"], e["clip_end"])
            for e in validated_exceptions
            if e["kind"] in {"black", "transition"}
        ]
        for iv in black_report["intervals"]:
            shot_id = _associate_shot(iv["start"], iv["end"], plan, range_offset_s=args.start)
            iv["shot"] = shot_id
            residuals = _subtract_intervals((iv["start"], iv["end"]), allowed_black_spans)
            if not residuals:
                black_excused.append(iv)
            else:
                # Report residual segments cleanly — ignore sub-threshold (< min_dur) sliver ONLY if covered by transition, else evaluate!
                significant = [(a, b) for a, b in residuals if (b - a) >= args.black_duration - 1e-3]
                if significant:
                    for ra, rb in significant:
                        unex = {
                            "start": round(ra, 4),
                            "end": round(rb, 4),
                            "duration": round(rb - ra, 4),
                            "edge": iv["edge"],
                            "shot": shot_id,
                            "measured_interval": [iv["start"], iv["end"]],
                        }
                        black_unexcused.append(unex)
                        record_fail(
                            "black_gaps",
                            f"Unplanned black segment [{ra:.2f}s..{rb:.2f}s] ({rb - ra:.2f}s, {iv['edge']})",
                            extra={"interval": unex, "suggested_repair": f"Re-render or fix missing frames near {shot_id or f'{ra:.2f}s'}"},
                        )
                else:
                    black_excused.append({**iv, "residuals_subthreshold": residuals})
        check_statuses["black_gaps"] = "pass" if not black_unexcused else "fail"

    # 6. Exact identical-frame run + low-motion EOF-closed near-freeze check (plus visual lane isolation)
    raw_gray_proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(args.video), "-an", "-vf", "scale=64:112,format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
        check=False,
    )
    if raw_gray_proc.returncode != 0:
        check_statuses["exact_freeze"] = "unavailable"
        record_fail("exact_freeze", f"Failed decoding grayscale frames for exact freeze check (exit={raw_gray_proc.returncode})")
        total_gray_frames = 0
        max_freeze_run = 0
    else:
        raw_gray = raw_gray_proc.stdout
        total_gray_frames = len(raw_gray) // (64 * 112)
        max_freeze_run = 0
        if total_gray_frames >= 2:
            small = np.frombuffer(raw_gray, np.uint8).reshape(total_gray_frames, 112, 64)
            identical = np.all(small[1:] == small[:-1], axis=(1, 2))
            cur = 0
            for same in identical:
                cur = cur + 1 if same else 0
                if cur > max_freeze_run:
                    max_freeze_run = cur
        if args.max_freeze_frames > 0 and max_freeze_run >= args.max_freeze_frames:
            check_statuses["exact_freeze"] = "fail"
            record_fail("exact_freeze", f"Detected {max_freeze_run} consecutive identical frames (limit {args.max_freeze_frames})")
        else:
            check_statuses["exact_freeze"] = "pass"

    # Visual-only isolation: explicit --visual-video OR caption-stripped crop on voiced 1080x1920 shorts!
    freeze_main = run_freezedetect(
        args.video,
        duration_s=decoded_dur_s,
        noise=args.freeze_noise,
        min_dur=args.freeze_duration,
    )
    freeze_visual = None
    if args.visual_video:
        if not args.visual_video.is_file():
            record_fail("near_freezes", f"--visual-video not found: {args.visual_video}")
        else:
            freeze_visual = run_freezedetect(
                args.visual_video,
                duration_s=decoded_dur_s,
                noise=args.freeze_noise,
                min_dur=args.freeze_duration,
            )
    elif int(v_stream.get("width") or 0) == 1080 and int(v_stream.get("height") or 0) == 1920 and args.audio_mode == "voice_mix":
        # Check upper visual stage excluding Lane 3 Stickman caption band (y >= 1150) so changing captions cannot hide a frozen scene!
        freeze_visual = run_freezedetect(
            args.video,
            duration_s=decoded_dur_s,
            noise=args.freeze_noise,
            min_dur=args.freeze_duration,
            vf_prefix="crop=1080:1140:0:0",
        )

    freeze_measured: list[dict[str, Any]] = []
    seen_freeze_spans: set[tuple[float, float]] = set()
    for src_name, rep in (("full", freeze_main), ("visual_lane", freeze_visual)):
        if rep is None:
            continue
        if rep["status"] == "unavailable":
            check_statuses["near_freezes"] = "unavailable"
            record_fail("near_freezes", f"freezedetect ({src_name}) failed: {rep.get('error')}")
            continue
        for iv in rep["intervals"]:
            key = (iv["start"], iv["end"])
            if key not in seen_freeze_spans:
                seen_freeze_spans.add(key)
                freeze_measured.append({**iv, "source_lane": src_name, "shot": _associate_shot(iv["start"], iv["end"], plan, range_offset_s=args.start)})

    freeze_unexcused: list[dict[str, Any]] = []
    freeze_excused: list[dict[str, Any]] = []
    review_required = False
    review_status = "none"

    if check_statuses.get("near_freezes") != "unavailable":
        hold_exceptions = [e for e in validated_exceptions if e["kind"] in {"hold", "freeze"}]
        allowed_hold_spans = [(e["clip_start"], e["clip_end"]) for e in hold_exceptions]
        for iv in freeze_measured:
            residuals = _subtract_intervals((iv["start"], iv["end"]), allowed_hold_spans)
            significant = [(a, b) for a, b in residuals if (b - a) >= args.freeze_duration - 1e-3]
            matching = [
                e for e in hold_exceptions
                if not (e["clip_end"] <= iv["start"] or e["clip_start"] >= iv["end"])
            ]
            if significant:
                review_required = True
                review_status = "unresolved"
                for ra, rb in significant:
                    unex = {
                        "start": round(ra, 4),
                        "end": round(rb, 4),
                        "duration": round(rb - ra, 4),
                        "open_at_eof": iv["open_at_eof"],
                        "source_lane": iv["source_lane"],
                        "shot": iv["shot"],
                    }
                    freeze_unexcused.append(unex)
                    record_fail(
                        "near_freezes",
                        f"Unplanned near-freeze [{ra:.2f}s..{rb:.2f}s] ({rb - ra:.2f}s, lane={iv['source_lane']}, eof={iv['open_at_eof']})",
                        extra={"interval": unex, "review_state": "unresolved", "suggested_repair": f"Add continuous motion or deliberate reviewed hold in {iv['shot'] or 'affected shot'}"},
                    )
            elif matching and any(e.get("requires_review") and not e.get("reviewed") for e in matching):
                review_required = True
                review_status = "unresolved"
                record_fail(
                    "near_freezes",
                    f"Hold/freeze exception [{iv['start']:.2f}s..{iv['end']:.2f}s] requires completed visual review before sign-off",
                    extra={"interval": iv, "review_state": "unresolved"},
                )
            elif matching:
                if review_status != "unresolved":
                    review_status = "reviewed"
                freeze_excused.append(iv)
            else:
                review_required = True
                review_status = "unresolved"
                unex = {
                    "start": iv["start"],
                    "end": iv["end"],
                    "duration": iv["duration"],
                    "open_at_eof": iv["open_at_eof"],
                    "source_lane": iv["source_lane"],
                    "shot": iv["shot"],
                }
                freeze_unexcused.append(unex)
                record_fail(
                    "near_freezes",
                    f"Unplanned near-freeze [{iv['start']:.2f}s..{iv['end']:.2f}s] ({iv['duration']:.2f}s, lane={iv['source_lane']}, eof={iv['open_at_eof']})",
                    extra={"interval": unex, "review_state": "unresolved", "suggested_repair": f"Add continuous motion or deliberate reviewed hold in {iv['shot'] or 'affected shot'}"},
                )
        check_statuses["near_freezes"] = "pass" if not freeze_unexcused and review_status != "unresolved" else "fail"

    # 7. Voice sync correlation + audio truncation gate
    voice_sync: list[dict[str, Any]] = []
    timings_path = args.video.parent / "voice_timings.json"
    if args.end is None and args.start == 0.0 and timings_path.is_file():
        try:
            t_data = json.loads(timings_path.read_text(encoding="utf-8"))
            t_total = float(t_data.get("total_duration_s") or 0.0)
            if t_total > 0.0 and decoded_dur_s + 0.18 < t_total:
                record_fail(
                    "narration_truncation",
                    f"Video duration ({decoded_dur_s:.2f}s) is shorter than aligned narration timing ({t_total:.2f}s) — narration truncated.",
                )
        except Exception as exc:
            record_fail("narration_truncation", f"Unreadable voice_timings.json: {exc}")

    if args.voice:
        if not args.voice.is_file():
            check_statuses["voice_sync"] = "unavailable"
            record_fail("voice_sync", f"Reference voice file not found: {args.voice}")
        else:
            ref_probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(args.voice)],
                capture_output=True, text=True, check=False,
            )
            ref_dur = float(json.loads(ref_probe.stdout).get("format", {}).get("duration") or 0.0) if ref_probe.returncode == 0 else 0.0
            if args.end is None and args.start == 0.0 and ref_dur > 0.0 and decoded_dur_s + 0.18 < ref_dur:
                record_fail(
                    "narration_truncation",
                    f"Video duration ({decoded_dur_s:.2f}s) is shorter than narration voice.wav ({ref_dur:.2f}s) — narration truncated.",
                )

            ref_pcm = np.frombuffer(
                run_cmd(["ffmpeg", "-v", "error", "-i", str(args.voice), "-vn", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"]),
                "<f4",
            )
            dec_pcm = np.frombuffer(
                run_cmd(["ffmpeg", "-v", "error", "-i", str(args.video), "-vn", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"]),
                "<f4",
            )
            clip_dur = len(dec_pcm) / 8000.0
            centers = find_voiced_windows(ref_pcm, args.start, clip_dur, rate=8000, count=6)
            win_samples = int(0.45 * 8000)
            search_pad = int(0.08 * 8000)
            start_sample_ref = int(round(args.start * 8000))
            sync_ok = True
            for sec in centers:
                c_dec = int(round(sec * 8000))
                c_ref = start_sample_ref + c_dec
                if c_dec - search_pad < 0 or c_dec + win_samples + search_pad > len(dec_pcm):
                    continue
                if c_ref + win_samples > len(ref_pcm):
                    continue
                clip = ref_pcm[c_ref : c_ref + win_samples]
                window = dec_pcm[c_dec - search_pad : c_dec + win_samples + search_pad]
                corr = np.correlate(window, clip, mode="valid")
                shift = int(np.argmax(corr)) - search_pad
                denom = float(np.std(clip) * np.std(dec_pcm[c_dec + shift : c_dec + shift + win_samples]))
                conf = float(np.corrcoef(clip, dec_pcm[c_dec + shift : c_dec + shift + win_samples])[0, 1]) if denom > 0 else 0.0
                offset_ms = shift / 8.0
                voice_sync.append({
                    "source_s": round(args.start + sec, 3),
                    "offset_ms": round(offset_ms, 2),
                    "correlation": round(conf, 5),
                })
                if abs(offset_ms) > args.max_sync_ms or conf < args.min_corr:
                    sync_ok = False
                    record_fail("voice_sync", f"Voice sync mismatch at {args.start + sec:.2f}s: offset={offset_ms:.1f}ms, corr={conf:.3f}")
            check_statuses["voice_sync"] = "pass" if sync_ok else "fail"
    else:
        check_statuses["voice_sync"] = "skipped"

    # 8. Optional fresh contact sheet generation & freshness guard
    sheet_path_str = None
    if args.sheet_out:
        if total_gray_frames <= 0:
            check_statuses["contact_sheet"] = "fail"
            record_fail("contact_sheet", "Cannot render contact sheet: zero decoded video frames.")
        else:
            n_samples = max(1, min(args.samples, total_gray_frames))
            indices = [0] if n_samples == 1 else sorted({round(i * (total_gray_frames - 1) / (n_samples - 1)) for i in range(n_samples)})
            cols = min(4, len(indices))
            rows = math.ceil(len(indices) / cols)
            selector = "+".join(f"eq(n\\,{idx})" for idx in indices)
            v_w = int(v_stream.get("width") or 1080)
            v_h = int(v_stream.get("height") or 1920)
            tile_w = 360 if v_w <= v_h else 480
            tile_h = round(tile_w * v_h / v_w)
            tile_h -= tile_h % 2
            args.sheet_out.parent.mkdir(parents=True, exist_ok=True)
            pre_sheet_mtime = args.sheet_out.stat().st_mtime_ns if args.sheet_out.is_file() else None
            sh_proc = subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y", "-i", str(args.video),
                    "-vf", f"select='{selector}',scale={tile_w}:{tile_h},tile={cols}x{rows}:padding=4:color=0x1e293b",
                    "-frames:v", "1", "-q:v", "3", str(args.sheet_out),
                ],
                capture_output=True, text=True, check=False,
            )
            post_mtime = args.sheet_out.stat().st_mtime_ns if args.sheet_out.is_file() else None
            fresh = (
                sh_proc.returncode == 0
                and args.sheet_out.is_file()
                and args.sheet_out.stat().st_size > 0
                and (pre_sheet_mtime is None or post_mtime != pre_sheet_mtime)
            )
            if not fresh:
                check_statuses["contact_sheet"] = "fail"
                record_fail("contact_sheet", f"Contact sheet generation failed or left stale sheet at {args.sheet_out}")
            else:
                check_statuses["contact_sheet"] = "pass"
                sheet_path_str = str(args.sheet_out)

    # Record manual/automated inspection state cleanly
    visual_rev = args.video.parent / "representative_review.json"
    review_state = {
        "visual_review_recorded": visual_rev.is_file(),
        "listening_review": "unperformed",
        "hold_review_required": review_required,
        "hold_review_status": review_status,
    }

    with args.video.open("rb") as video_fh:
        sha256 = hashlib.file_digest(video_fh, "sha256").hexdigest()

    passed = len(failures) == 0
    report = {
        "video": str(args.video),
        "sha256": sha256,
        "passed": passed,
        "failures": failures,
        "diagnostics": diagnostics,
        "check_statuses": check_statuses,
        "full_decode_passed": full_decode_ok,
        "video_stream": v_stream,
        "audio_stream": a_stream,
        "audio_audit": audio_audit,
        "frame0": frame0_info,
        "black_gaps": {
            "measured": black_report.get("intervals", []),
            "excused": black_excused,
            "unexcused": black_unexcused,
            "thresholds": black_report.get("thresholds", {}),
        },
        "near_freezes": {
            "measured": freeze_measured,
            "excused": freeze_excused,
            "unexcused": freeze_unexcused,
            "thresholds": freeze_main.get("thresholds", {}),
            "visual_lane_isolated": freeze_visual is not None,
        },
        "qc_exceptions": validated_exceptions,
        "review_state": review_state,
        "longest_identical_adjacent_frame_run": max_freeze_run,
        "voice_sync": voice_sync,
        "contact_sheet": sheet_path_str,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    tag = "PASS" if passed else "FAIL"
    print(
        f"Export Verify {tag}: {args.video.name} | "
        f"frames={v_stream.get('nb_read_frames') or v_stream.get('nb_frames')} | "
        f"max_freeze_run={max_freeze_run} | black_unex={len(black_unexcused)} | freeze_unex={len(freeze_unexcused)} | "
        f"decode={'ok' if full_decode_ok else 'FAIL'}"
        + (f" | audio={audio_audit['integrated_lufs']:.2f} LUFS" if audio_audit else "")
        + (f" | voice_windows={len(voice_sync)}" if voice_sync else ""),
        flush=True,
    )
    if not passed:
        for reason in failures:
            print(f"  - {reason}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
