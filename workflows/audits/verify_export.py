"""Post-encode MotionLab MP4 export verification: full FFmpeg decode, stream probe, audio audit, freeze-run check, voice sync, and contact sheet."""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

from audit_audio import check_audio


def run_cmd(args: list[str]) -> bytes:
    return subprocess.check_output(args)


def parse_fps(rate_str: str) -> float:
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        return float(num) / float(den)
    return float(rate_str)


def find_voiced_windows(ref_pcm: np.ndarray, offset_s: float, clip_dur_s: float, rate: int = 8000, count: int = 6) -> list[float]:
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
    # Spread picks across time buckets so we verify start, middle, and end.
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Rendered MP4 file to verify")
    parser.add_argument("--plan", type=Path, help="Optional production-plan.json (reads width/height/fps/duration)")
    parser.add_argument("--width", type=int, help="Expected width in px")
    parser.add_argument("--height", type=int, help="Expected height in px")
    parser.add_argument("--fps", type=float, help="Expected frame rate")
    parser.add_argument("--start", type=float, default=0.0, help="Preview start offset in seconds (for frame count & voice sync)")
    parser.add_argument("--end", type=float, help="Preview end offset in seconds")
    parser.add_argument("--duration", type=float, help="Expected clip duration in seconds (overrides plan/start-end)")
    parser.add_argument("--audio-mode", choices=["bed", "voice_mix", "skip"], default="voice_mix", help="Audio loudness audit mode")
    parser.add_argument("--voice", type=Path, help="Optional reference voice.wav to verify 8 kHz cross-correlation sync")
    parser.add_argument("--max-sync-ms", type=float, default=20.0, help="Max allowed voice sync drift in ms (default 20)")
    parser.add_argument("--min-corr", type=float, default=0.75, help="Min Pearson correlation on voiced sync windows (default 0.75)")
    parser.add_argument("--max-freeze-frames", type=int, default=30, help="Fail if >= N consecutive identical frames occur (0 to disable)")
    parser.add_argument("--sheet-out", type=Path, help="Optional contact sheet output path (.jpg or .png)")
    parser.add_argument("--samples", type=int, default=8, help="Number of evenly spaced frames in the contact sheet (default 8)")
    parser.add_argument("--decode-log", type=Path, help="Optional path to save FFmpeg full-decode stderr log")
    parser.add_argument("--json-out", type=Path, help="Optional JSON summary output path")
    args = parser.parse_args()

    if not args.video.is_file():
        parser.error(f"Video not found: {args.video}")

    plan = {}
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

    failures = []

    # 1. Full FFmpeg decode
    decode_proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(args.video), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    if args.decode_log:
        args.decode_log.write_text(decode_proc.stderr, encoding="utf-8")
    if decode_proc.returncode != 0 or decode_proc.stderr.strip():
        failures.append(f"Full decode failed (exit={decode_proc.returncode}): {decode_proc.stderr.strip()[:300]}")

    # 2. Stream probe
    meta = json.loads(
        run_cmd([
            "ffprobe", "-v", "error",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,nb_read_frames,sample_rate,channels,duration:format=duration",
            "-count_frames", "-of", "json", str(args.video),
        ]).decode("utf-8")
    )
    video_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
    audio_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "audio"]
    if not video_streams:
        failures.append("No video stream found.")
        v_stream = {}
    else:
        v_stream = video_streams[0]
        if v_stream.get("codec_name") != "h264":
            failures.append(f"Expected h264 video codec, got {v_stream.get('codec_name')}")
        if exp_width and int(v_stream.get("width", 0)) != int(exp_width):
            failures.append(f"Expected width {exp_width}, got {v_stream.get('width')}")
        if exp_height and int(v_stream.get("height", 0)) != int(exp_height):
            failures.append(f"Expected height {exp_height}, got {v_stream.get('height')}")
        actual_fps = parse_fps(v_stream.get("r_frame_rate", "0/1"))
        if exp_fps and abs(actual_fps - float(exp_fps)) > 0.05:
            failures.append(f"Expected fps {exp_fps}, got {actual_fps:.3f}")
        actual_frames = int(v_stream.get("nb_read_frames") or v_stream.get("nb_frames") or 0)
        if exp_duration and exp_fps:
            expected_frames = round(float(exp_duration) * float(exp_fps))
            if actual_frames != expected_frames:
                failures.append(f"Expected {expected_frames} frames, got {actual_frames}")

    if not audio_streams:
        failures.append("No audio stream found.")
        a_stream = {}
    else:
        a_stream = audio_streams[0]
        if a_stream.get("codec_name") != "aac":
            failures.append(f"Expected aac audio codec, got {a_stream.get('codec_name')}")
        if int(a_stream.get("sample_rate", 0)) != 48000:
            failures.append(f"Expected 48000 Hz audio, got {a_stream.get('sample_rate')}")

    # 3. Audio loudness audit
    audio_audit = None
    if args.audio_mode != "skip" and audio_streams:
        audio_ok, audio_audit = check_audio(args.video, args.audio_mode)
        if not audio_ok:
            failures.extend(audio_audit.get("failures", ["Audio audit failed"]))

    # 4. Adjacent duplicate frame run check
    raw_gray = run_cmd([
        "ffmpeg", "-v", "error", "-i", str(args.video),
        "-an", "-vf", "scale=64:112,format=gray", "-f", "rawvideo", "-",
    ])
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
        failures.append(f"Detected {max_freeze_run} consecutive identical frames (limit {args.max_freeze_frames})")

    # 5. Optional voice sync correlation
    voice_sync = []
    if args.voice:
        if not args.voice.is_file():
            failures.append(f"Reference voice file not found: {args.voice}")
        else:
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
                    failures.append(f"Voice sync mismatch at {args.start + sec:.2f}s: offset={offset_ms:.1f}ms, corr={conf:.3f}")

    # 6. Optional contact sheet for visual glyph/title/lighting check
    sheet_path_str = None
    if args.sheet_out and total_gray_frames > 0:
        n_samples = max(1, min(args.samples, total_gray_frames))
        if n_samples == 1:
            indices = [0]
        else:
            indices = sorted({round(i * (total_gray_frames - 1) / (n_samples - 1)) for i in range(n_samples)})
        cols = min(4, len(indices))
        rows = math.ceil(len(indices) / cols)
        selector = "+".join(f"eq(n\\,{idx})" for idx in indices)
        v_w = int(v_stream.get("width") or 1080)
        v_h = int(v_stream.get("height") or 1920)
        tile_w = 360 if v_w <= v_h else 480
        tile_h = round(tile_w * v_h / v_w)
        tile_h -= tile_h % 2
        args.sheet_out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(args.video),
                "-vf", f"select='{selector}',scale={tile_w}:{tile_h},tile={cols}x{rows}:padding=4:color=0x1e293b",
                "-frames:v", "1", "-q:v", "3", str(args.sheet_out),
            ],
            check=True,
        )
        sheet_path_str = str(args.sheet_out)

    with args.video.open("rb") as video_fh:
        sha256 = hashlib.file_digest(video_fh, "sha256").hexdigest()
    passed = len(failures) == 0
    report = {
        "video": str(args.video),
        "sha256": sha256,
        "passed": passed,
        "failures": failures,
        "full_decode_passed": decode_proc.returncode == 0 and not decode_proc.stderr.strip(),
        "video_stream": v_stream,
        "audio_stream": a_stream,
        "audio_audit": audio_audit,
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
        f"max_freeze_run={max_freeze_run} | "
        f"decode={'ok' if report['full_decode_passed'] else 'FAIL'}"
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
