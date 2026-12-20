"""Export an upload-ready 3-file MotionLab publish bundle with strict broadcast/IG QA."""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
if str(AUDITS_DIR) not in sys.path:
    sys.path.insert(0, str(AUDITS_DIR))

from audit_audio import measure_ebur128  # noqa: E402
from tools.hyperframes_runtime import _nvenc_available, load_hw_config  # noqa: E402

IG_SAFE_Y_MIN = 360
IG_SAFE_Y_MAX = 1560
LOUDNORM_TARGET_I = -16.0
LOUDNORM_TARGET_TP = -1.5
LOUDNORM_TARGET_LRA = 11.0
QA_MIN_LUFS = -17.0
QA_MAX_LUFS = -15.0
QA_MAX_TP_DBFS = -1.0
FRAME0_MIN_MEAN_LUMA = 8.0


def sanitize_title(raw_title: str) -> str:
    """Convert an episode title into a clean, cross-platform safe stem."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", raw_title.strip())
    cleaned = re.sub(r"\s+", "_", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned).strip("._ ")
    return cleaned or "MotionLab_Episode"


def parse_fps(rate_str: str) -> float:
    """Parse an ffprobe fractional or decimal frame-rate string."""
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        den_f = float(den)
        return float(num) / den_f if den_f else 0.0
    return float(rate_str)


def find_episode_video(episode_dir: Path) -> Path:
    """Locate the primary rendered MP4 inside an episode directory."""
    candidates = [
        episode_dir / "master.mp4",
        episode_dir / f"{episode_dir.name}.mp4",
    ]
    for path in candidates:
        if path.is_file():
            return path
    mp4s = sorted(episode_dir.glob("*.mp4"))
    if len(mp4s) == 1:
        return mp4s[0]
    if mp4s:
        return max(mp4s, key=lambda p: p.stat().st_mtime_ns)
    raise FileNotFoundError(f"No rendered MP4 found in episode directory: {episode_dir}")


def _read_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_episode_metadata(episode_dir: Path, title_override: str | None = None) -> dict[str, Any]:
    """Collect episode title, hook brief, IG strategy fields, and tags from disk."""
    plan = _read_json_if_exists(episode_dir / "production-plan.json")
    metadata = _read_json_if_exists(episode_dir / "metadata.json")
    meta = _read_json_if_exists(episode_dir / "meta.json")
    brief_path = episode_dir / "brief.md"
    brief_text = brief_path.read_text(encoding="utf-8").strip() if brief_path.is_file() else ""
    facts_path = episode_dir / "FACTS.md"
    facts_text = facts_path.read_text(encoding="utf-8").strip() if facts_path.is_file() else ""

    brief_heading = ""
    if brief_text:
        for line in brief_text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                brief_heading = stripped.lstrip("#").strip()
                break

    display_title = (
        (title_override or "").strip()
        or str(metadata.get("title") or "").strip()
        or str(plan.get("title") or "").strip()
        or str(meta.get("title") or "").strip()
        or brief_heading
        or episode_dir.name.replace("-", " ").replace("_", " ").title()
    )

    hook_brief = metadata.get("hook_brief") or plan.get("hook_brief") or {}
    narrative_hook = str(
        metadata.get("description")
        or hook_brief.get("narrative_hook")
        or plan.get("brief")
        or brief_heading
        or display_title
    ).strip()
    visual_hook = str(hook_brief.get("visual_hook") or "").strip()

    beats = plan.get("beats") or plan.get("shots") or []
    first_clue_s = None
    proof_s = None
    if isinstance(beats, list) and beats:
        first = beats[0] if isinstance(beats[0], dict) else {}
        last = beats[-1] if isinstance(beats[-1], dict) else {}
        first_clue_s = first.get("end_s") or (beats[1].get("start_s") if len(beats) > 1 and isinstance(beats[1], dict) else None)
        proof_s = last.get("start_s")

    return {
        "display_title": display_title,
        "safe_title": sanitize_title(display_title),
        "plan": plan,
        "metadata": metadata,
        "meta": meta,
        "brief_text": brief_text,
        "facts_present": bool(facts_text),
        "narrative_hook": narrative_hook,
        "visual_hook": visual_hook,
        "creative_hypothesis": str(metadata.get("creative_hypothesis") or "").strip(),
        "promise_timestamp": metadata.get("promise_timestamp"),
        "first_clue_s": first_clue_s,
        "proof_s": proof_s,
        "hashtags_yt": metadata.get("hashtags_yt") or ["#Shorts", "#TheAloofPterodactyl", "#HiddenMechanisms"],
        "hashtags_ig": metadata.get("hashtags_ig") or ["#Reels", "#TheAloofPterodactyl", "#VisualExplainer", "#DeepDive"],
    }


def probe_media(media_path: Path) -> dict[str, Any]:
    """Run ffprobe and return parsed video, audio, and format metadata."""
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries",
            "stream=index,codec_type,codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_frames,sample_rate,channels,duration"
            ":format=duration,size,bit_rate",
            "-of", "json", str(media_path),
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    fmt = data.get("format", {})
    v = v_streams[0] if v_streams else {}
    a = a_streams[0] if a_streams else {}
    duration = float(fmt.get("duration") or v.get("duration") or 0.0)
    fps = parse_fps(str(v.get("r_frame_rate") or v.get("avg_frame_rate") or "0/1")) if v else 0.0
    return {
        "duration_s": round(duration, 4),
        "size_bytes": int(fmt.get("size") or media_path.stat().st_size),
        "has_video": bool(v_streams),
        "has_audio": bool(a_streams),
        "video": {
            "codec": v.get("codec_name"),
            "width": int(v["width"]) if v.get("width") is not None else None,
            "height": int(v["height"]) if v.get("height") is not None else None,
            "pix_fmt": v.get("pix_fmt"),
            "fps": round(fps, 4),
            "r_frame_rate": v.get("r_frame_rate"),
        },
        "audio": {
            "codec": a.get("codec_name"),
            "sample_rate": int(a["sample_rate"]) if a.get("sample_rate") is not None else None,
            "channels": int(a["channels"]) if a.get("channels") is not None else None,
        },
    }


def resolve_thumb_time(duration_s: float, explicit_thumb_time: float | None, ep_meta: dict[str, Any]) -> float:
    """Choose a hero thumbnail timestamp (never Frame 0 by default unless clip is ultra-short)."""
    max_t = max(0.0, duration_s - 0.05)
    if explicit_thumb_time is not None:
        return round(max(0.0, min(float(explicit_thumb_time), max_t)), 3)

    meta_thumb = ep_meta["metadata"].get("thumb_time")
    if isinstance(meta_thumb, (int, float)) and duration_s > 0.2:
        return round(max(0.05, min(float(meta_thumb), max_t)), 3)

    review_frames = ep_meta["plan"].get("review_frames") or []
    for rf in reversed(review_frames):
        if isinstance(rf, (int, float)) and 0.1 < float(rf) < max_t:
            return round(float(rf), 3)

    if ep_meta.get("proof_s") is not None and 0.2 < float(ep_meta["proof_s"]) < max_t:
        return round(min(float(ep_meta["proof_s"]) + 0.5, max_t), 3)

    if duration_s <= 0.25:
        return 0.0
    return round(min(max(duration_s * 0.45, 1.0), max_t), 3)


def _extract_loudnorm_json(stderr_text: str) -> dict[str, Any]:
    start = stderr_text.rfind("{")
    end = stderr_text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise RuntimeError(f"Could not locate FFmpeg loudnorm JSON output:\n{stderr_text[-800:]}")
    return json.loads(stderr_text[start : end + 1])


def measure_loudnorm_pass1(src_video: Path) -> dict[str, Any]:
    """Run FFmpeg loudnorm pass 1 and parse measured EBU R128 parameters."""
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(src_video),
        "-vn", "-af",
        f"loudnorm=I={LOUDNORM_TARGET_I}:TP={LOUDNORM_TARGET_TP}:LRA={LOUDNORM_TARGET_LRA}:print_format=json",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
    return _extract_loudnorm_json(proc.stderr)


def export_normalized_mp4(src_video: Path, src_probe: dict[str, Any], out_mp4: Path) -> dict[str, Any]:
    """Normalize audio via two-pass loudnorm and ensure 1080x1920 30fps H.264 + AAC 48kHz stereo."""
    if not src_probe["has_video"]:
        raise RuntimeError(f"Source media has no video stream: {src_video}")
    if not src_probe["has_audio"]:
        raise RuntimeError(f"Source media has no audio stream for two-pass loudnorm: {src_video}")

    ln1 = measure_loudnorm_pass1(src_video)
    input_i = str(ln1.get("input_i", ""))
    if not input_i or "inf" in input_i.lower():
        raise RuntimeError(f"Source audio is silent or unmeasurable (input_i={input_i!r}); cannot loudnorm to -16 LUFS.")

    v_info = src_probe["video"]
    video_conforms = (
        v_info.get("codec") == "h264"
        and v_info.get("width") == 1080
        and v_info.get("height") == 1920
        and v_info.get("pix_fmt") == "yuv420p"
        and abs(float(v_info.get("fps") or 0.0) - 30.0) <= 0.05
    )

    if video_conforms:
        video_args = ["-c:v", "copy"]
        video_mode = "copy"
    else:
        hw = load_hw_config()
        enc = hw.get("encoder", {})
        use_nvenc = _nvenc_available()
        if use_nvenc:
            video_args = list(enc.get("ffmpeg_video_args") or [
                "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq", "-rc", "vbr", "-cq", "18", "-b:v", "0", "-pix_fmt", "yuv420p",
            ])
            video_mode = "h264_nvenc"
        else:
            video_args = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p"]
            video_mode = "libx264"
        video_args.extend([
            "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
            "-r", "30",
        ])

    af = (
        f"loudnorm=I={LOUDNORM_TARGET_I}:TP={LOUDNORM_TARGET_TP}:LRA={LOUDNORM_TARGET_LRA}"
        f":measured_I={ln1['input_i']}"
        f":measured_LRA={ln1['input_lra']}"
        f":measured_TP={ln1['input_tp']}"
        f":measured_thresh={ln1['input_thresh']}"
        f":offset={ln1['target_offset']}"
        f":linear=true:print_format=json"
    )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(src_video),
        *video_args,
        "-af", af,
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
    ln2 = _extract_loudnorm_json(proc.stderr)
    return {
        "video_mode": video_mode,
        "loudnorm_pass1": ln1,
        "loudnorm_pass2": ln2,
    }


def check_png_ig_safe(png_path: Path) -> dict[str, Any]:
    """Verify focal visual/text energy sits comfortably inside the 4:5 IG grid center band (y=360..1560)."""
    meta = probe_media(png_path)
    w = meta["video"].get("width")
    h = meta["video"].get("height")
    if w != 1080 or h != 1920:
        return {"passed": False, "width": w, "height": h, "reason": f"Expected 1080x1920 thumbnail, got {w}x{h}"}

    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(png_path), "-vf", "format=gray", "-f", "rawvideo", "-"],
        stdin=subprocess.DEVNULL,
    )
    img = np.frombuffer(raw, dtype=np.uint8).reshape((1920, 1080)).astype(np.float32)
    dx = np.abs(np.diff(img, axis=1, prepend=img[:, :1]))
    dy = np.abs(np.diff(img, axis=0, prepend=img[:1, :]))
    edges = (dx + dy) > 18.0

    center_img = img[IG_SAFE_Y_MIN:IG_SAFE_Y_MAX, :]
    center_edges = edges[IG_SAFE_Y_MIN:IG_SAFE_Y_MAX, :]
    top_edges = edges[:295, :]
    bottom_edges = edges[IG_SAFE_Y_MAX:, :]

    total_edge_px = int(np.sum(edges))
    center_edge_px = int(np.sum(center_edges))
    top_edge_px = int(np.sum(top_edges))
    bottom_edge_px = int(np.sum(bottom_edges))
    center_edge_share = float(center_edge_px / max(1, total_edge_px))
    center_mean_luma = float(np.mean(center_img))
    center_std_luma = float(np.std(center_img))
    top_share = float(top_edge_px / max(1, total_edge_px))
    bottom_share = float(bottom_edge_px / max(1, total_edge_px))

    failures = []
    if center_mean_luma < 6.0 or center_std_luma < 8.0:
        failures.append(
            f"IG 4:5 center band (y={IG_SAFE_Y_MIN}..{IG_SAFE_Y_MAX}) lacks visual detail "
            f"(mean={center_mean_luma:.2f}, std={center_std_luma:.2f})"
        )
    if center_edge_share < 0.45:
        failures.append(
            f"Only {center_edge_share:.1%} of high-contrast focal edges lie inside IG 4:5 safe band y={IG_SAFE_Y_MIN}..{IG_SAFE_Y_MAX}"
        )

    return {
        "passed": len(failures) == 0,
        "safe_band_y": [IG_SAFE_Y_MIN, IG_SAFE_Y_MAX],
        "width": w,
        "height": h,
        "center_mean_luma": round(center_mean_luma, 2),
        "center_std_luma": round(center_std_luma, 2),
        "center_edge_share": round(center_edge_share, 4),
        "top_hazard_edge_share": round(top_share, 4),
        "bottom_hazard_edge_share": round(bottom_share, 4),
        "failures": failures,
    }


def export_thumbnail(mp4_path: Path, thumb_time_s: float, out_png: Path, check_ig_safe: bool) -> dict[str, Any]:
    """Extract a 1080x1920 PNG thumbnail at thumb_time_s and optionally verify IG 4:5 safe framing."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-ss", f"{thumb_time_s:.3f}",
            "-i", str(mp4_path), "-frames:v", "1",
            "-vf", "scale=1080:1920", "-pix_fmt", "rgb24", "-c:v", "png",
            str(out_png),
        ],
        stdin=subprocess.DEVNULL,
        check=True,
    )
    meta = probe_media(out_png)
    w, h = meta["video"].get("width"), meta["video"].get("height")
    ig_report = check_png_ig_safe(out_png) if check_ig_safe else None
    return {
        "path": str(out_png),
        "thumb_time_s": thumb_time_s,
        "width": w,
        "height": h,
        "size_bytes": out_png.stat().st_size,
        "ig_safe": ig_report,
    }


def export_metadata_txt(
    ep_meta: dict[str, Any],
    out_txt: Path,
    *,
    duration_s: float,
    thumb_time_s: float,
    platform: str,
) -> Path:
    """Write copy-paste YouTube Shorts + IG Reels metadata & Creative Hypothesis / Promise Timestamp."""
    title = ep_meta["display_title"]
    hook = ep_meta["narrative_hook"]
    visual_hook = ep_meta["visual_hook"] or "Frame-0 high-contrast visual interrupt with zero dark lead-in."
    hypothesis = ep_meta["creative_hypothesis"] or (
        "Frame-0 visual prediction error + Loewenstein curiosity gap + visual proof payoff triggers high 3s hold and Sends-per-Reach DM shares "
        "(per docs/IG-CONTENT-STRATEGY.md)."
    )
    first_clue_s = ep_meta.get("first_clue_s")
    proof_s = ep_meta.get("proof_s")
    promise_ts = ep_meta.get("promise_timestamp") or (
        f"00:00.0 (Frame-0 Hook) | "
        f"{first_clue_s if first_clue_s is not None else min(3.0, round(duration_s * 0.25, 2))}s (First Clue) | "
        f"{proof_s if proof_s is not None else thumb_time_s}s (Visual Proof / Thumb)"
    )

    yt_tags = " ".join(ep_meta["hashtags_yt"])
    ig_tags = " ".join(ep_meta["hashtags_ig"])

    lines = [
        f"TITLE: {title}",
        f"SAFE_STEM: {ep_meta['safe_title']}",
        f"PLATFORM_TARGET: {platform.upper()} | DURATION: {duration_s:.2f}s | THUMB_TIME: {thumb_time_s:.2f}s",
        "",
        "=== YOUTUBE SHORTS ===",
        f"Title: {title}",
        "Description:",
        hook,
        "",
        yt_tags,
        "",
        "=== INSTAGRAM REELS ===",
        "Caption:",
        f"{title} — {hook}",
        "",
        ig_tags,
        "",
        "=== CREATIVE HYPOTHESIS (docs/IG-CONTENT-STRATEGY.md) ===",
        f"Visual Hook (t=0.00s): {visual_hook}",
        f"Hypothesis: {hypothesis}",
        "",
        "=== PROMISE TIMESTAMP ===",
        str(promise_ts),
        "",
    ]
    out_txt.write_text("\n".join(lines), encoding="utf-8")
    return out_txt


def check_frame0_and_blackdetect(mp4_path: Path) -> dict[str, Any]:
    """Measure Frame 0 mean/p95 luma and verify zero blackdetect hits at t = 0.00s."""
    raw_f0 = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(mp4_path), "-frames:v", "1", "-vf", "format=gray", "-f", "rawvideo", "-"],
        stdin=subprocess.DEVNULL,
    )
    arr = np.frombuffer(raw_f0, dtype=np.uint8).astype(np.float32)
    mean_luma = float(np.mean(arr)) if arr.size else 0.0
    p95_luma = float(np.percentile(arr, 95)) if arr.size else 0.0

    bd_proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(mp4_path), "-t", "1.0", "-vf", "blackdetect=d=0.03:pix_th=0.10", "-an", "-f", "null", "-"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=True,
    )
    black_segments = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", bd_proc.stderr):
        black_segments.append({
            "black_start": float(m.group(1)),
            "black_end": float(m.group(2)),
            "black_duration": float(m.group(3)),
        })

    black_at_zero = any(seg["black_start"] <= 0.04 for seg in black_segments)
    return {
        "frame0_mean_luma": round(mean_luma, 3),
        "frame0_p95_luma": round(p95_luma, 3),
        "frame0_lit": mean_luma > FRAME0_MIN_MEAN_LUMA and not black_at_zero,
        "blackdetect_first_1s": black_segments,
        "black_at_t0": black_at_zero,
    }


def run_qa_gate(
    mp4_path: Path,
    png_path: Path,
    txt_path: Path,
    *,
    platform: str,
    thumb_report: dict[str, Any],
) -> dict[str, Any]:
    """Execute strict broadcast + IG Reels QA checks on all 3 bundle files."""
    failures: list[str] = []
    warnings: list[str] = []

    for label, path in (("mp4", mp4_path), ("png", png_path), ("txt", txt_path)):
        if not path.is_file() or path.stat().st_size == 0:
            failures.append(f"Missing or empty {label} bundle file: {path}")

    probe = probe_media(mp4_path)
    v = probe["video"]
    a = probe["audio"]
    dur = probe["duration_s"]

    if v.get("codec") != "h264":
        failures.append(f"Expected H.264 video codec, got {v.get('codec')}")
    if v.get("width") != 1080 or v.get("height") != 1920:
        failures.append(f"Expected resolution 1080x1920, got {v.get('width')}x{v.get('height')}")
    if abs(float(v.get("fps") or 0.0) - 30.0) > 0.05:
        failures.append(f"Expected 30 fps, got {v.get('fps')}")
    if dur <= 0.0 or dur > 90.0:
        failures.append(f"Duration {dur:.2f}s outside allowed (0, 90.0]s ceiling")
    elif platform in ("ig", "both") and not (28.0 <= dur <= 42.0):
        warnings.append(f"IG Reels sweet-spot duration is 28-42s (got {dur:.2f}s)")

    if not probe["has_audio"]:
        failures.append("Missing audio stream in exported MP4")
    else:
        if a.get("codec") != "aac":
            failures.append(f"Expected AAC audio codec, got {a.get('codec')}")
        if a.get("sample_rate") != 48000:
            failures.append(f"Expected 48000 Hz audio sample rate, got {a.get('sample_rate')}")
        if a.get("channels") != 2:
            failures.append(f"Expected stereo (2 ch) audio, got {a.get('channels')}")

    frame0 = check_frame0_and_blackdetect(mp4_path)
    if frame0["black_at_t0"]:
        failures.append(f"blackdetect triggered at t=0.00s: {frame0['blackdetect_first_1s']}")
    if frame0["frame0_mean_luma"] <= FRAME0_MIN_MEAN_LUMA:
        failures.append(
            f"Frame 0 mean luma {frame0['frame0_mean_luma']:.2f} <= {FRAME0_MIN_MEAN_LUMA:.1f} (black/dark start)"
        )

    loudness = measure_ebur128(mp4_path)
    i_lufs = loudness["integrated_lufs"]
    tp_dbfs = loudness["true_peak_dbfs"]
    if not math.isfinite(i_lufs) or not (QA_MIN_LUFS <= i_lufs <= QA_MAX_LUFS):
        failures.append(f"Integrated loudness {i_lufs:.2f} LUFS outside [{QA_MIN_LUFS:.1f}, {QA_MAX_LUFS:.1f}] LUFS")
    if not math.isfinite(tp_dbfs) or tp_dbfs > QA_MAX_TP_DBFS:
        failures.append(f"True peak {tp_dbfs:.2f} dBTP exceeds {QA_MAX_TP_DBFS:.1f} dBTP")

    if thumb_report.get("width") != 1080 or thumb_report.get("height") != 1920:
        failures.append(f"Thumbnail dimensions must be 1080x1920, got {thumb_report.get('width')}x{thumb_report.get('height')}")
    ig_safe = thumb_report.get("ig_safe")
    if isinstance(ig_safe, dict) and not ig_safe.get("passed", False):
        failures.extend(ig_safe.get("failures", ["Thumbnail failed IG 4:5 center-safe check"]))

    return {
        "passed": len(failures) == 0,
        "platform": platform,
        "failures": failures,
        "warnings": warnings,
        "ffprobe": probe,
        "frame0": frame0,
        "loudness": loudness,
        "thumbnail": thumb_report,
        "files": {
            "mp4": {"path": str(mp4_path), "size_bytes": mp4_path.stat().st_size},
            "png": {"path": str(png_path), "size_bytes": png_path.stat().st_size},
            "txt": {"path": str(txt_path), "size_bytes": txt_path.stat().st_size},
        },
    }


def build_publish_bundle(
    episode_dir: Path,
    *,
    title: str | None = None,
    thumb_time: float | None = None,
    platform: str = "ig",
    out_root: Path | None = None,
    check_ig_safe: bool = False,
) -> dict[str, Any]:
    """Build the 3-file publish bundle in exports/<Safe_Title>/ and run broadcast/IG QA."""
    ep_dir = episode_dir.resolve()
    if not ep_dir.is_dir():
        raise FileNotFoundError(f"Episode directory not found: {ep_dir}")

    src_video = find_episode_video(ep_dir)
    src_probe = probe_media(src_video)
    ep_meta = load_episode_metadata(ep_dir, title_override=title)
    safe_title = ep_meta["safe_title"]

    bundle_dir = (out_root or (REPO_ROOT / "exports")).resolve() / safe_title
    bundle_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = bundle_dir / f"{safe_title}.mp4"
    out_png = bundle_dir / f"{safe_title}.png"
    out_txt = bundle_dir / f"{safe_title}.txt"

    chosen_thumb_time = resolve_thumb_time(src_probe["duration_s"], thumb_time, ep_meta)
    encode_info = export_normalized_mp4(src_video, src_probe, out_mp4)
    thumb_report = export_thumbnail(out_mp4, chosen_thumb_time, out_png, check_ig_safe=check_ig_safe)
    export_metadata_txt(
        ep_meta,
        out_txt,
        duration_s=src_probe["duration_s"],
        thumb_time_s=chosen_thumb_time,
        platform=platform,
    )
    qa = run_qa_gate(out_mp4, out_png, out_txt, platform=platform, thumb_report=thumb_report)

    return {
        "episode_dir": str(ep_dir),
        "source_video": str(src_video),
        "bundle_dir": str(bundle_dir),
        "title": ep_meta["display_title"],
        "safe_title": safe_title,
        "encode": encode_info,
        "qa": qa,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=Path, required=True, help="Episode directory containing rendered master.mp4")
    parser.add_argument("--title", type=str, default=None, help="Optional display/safe title override")
    parser.add_argument("--thumb-time", type=float, default=None, help="Thumbnail extraction timestamp in seconds")
    parser.add_argument("--platform", choices=["ig", "yt", "both"], default="ig", help="Target distribution platform")
    parser.add_argument("--out-root", type=Path, default=None, help="Output root directory (default: exports/)")
    parser.add_argument("--check-ig-safe", action="store_true", help="Verify thumbnail focal weight inside IG 4:5 safe band")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any QA check fails")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to save full JSON report")
    args = parser.parse_args()

    try:
        report = build_publish_bundle(
            args.episode,
            title=args.title,
            thumb_time=args.thumb_time,
            platform=args.platform,
            out_root=args.out_root,
            check_ig_safe=args.check_ig_safe,
        )
    except Exception as exc:
        err_report = {"qa": {"passed": False, "failures": [str(exc)]}, "error": str(exc)}
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(err_report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(err_report, indent=2), flush=True)
        sys.exit(1)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2), flush=True)
    if args.strict and not report["qa"]["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
