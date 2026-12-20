"""Export MotionLab publish bundles and opt-in deliverables (clean MP4, SRT, cover PNG, post copy) with strict QA."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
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

HYPERFRAMES_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
BUILD_CAPTIONS_PATH = REPO_ROOT / ".agents" / "skills" / "motionlab-hyperframes" / "scripts" / "build_captions_html.py"
IG_SAFE_Y_MIN = 360
IG_SAFE_Y_MAX = 1560
LOUDNORM_TARGET_I = -16.0
LOUDNORM_TARGET_TP = -1.5
LOUDNORM_TARGET_LRA = 11.0
QA_MIN_LUFS = -17.0
QA_MAX_LUFS = -15.0
QA_MAX_TP_DBFS = -1.0
BED_MIN_LUFS = -44.5
BED_MAX_LUFS = -41.5
FRAME0_MIN_MEAN_LUMA = 8.0


def _load_build_captions_module():
    spec = importlib.util.spec_from_file_location("motionlab_build_captions", str(BUILD_CAPTIONS_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load caption builder from {BUILD_CAPTIONS_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(float(seconds) * 1000.0)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _strip_captions_track_html(html_text: str) -> tuple[str, bool]:
    """Remove [data-track-kind='captions'] elements cleanly from an index.html composition."""
    void_tags = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    patterns = [
        re.compile(r"<(?P<tag>[a-zA-Z][a-zA-Z0-9:-]*)\b[^>]*\bdata-track-kind\s*=\s*[\"']captions[\"'][^>]*>", re.IGNORECASE | re.DOTALL),
        re.compile(r"<(?P<tag>[a-zA-Z][a-zA-Z0-9:-]*)\b[^>]*\bdata-composition-src\s*=\s*[\"'][^\"']*captions\.html[\"'][^>]*>", re.IGNORECASE | re.DOTALL),
    ]
    out = html_text
    removed = False
    for pat in patterns:
        while True:
            match = pat.search(out)
            if not match:
                break
            tag = match.group("tag").lower()
            start_idx = match.start()
            tag_text = match.group(0)
            if tag in void_tags or tag_text.rstrip().endswith("/>"):
                end_idx = match.end()
            else:
                depth = 1
                pos = match.end()
                token_re = re.compile(rf"<(/?){re.escape(tag)}\b[^>]*>", re.IGNORECASE | re.DOTALL)
                end_idx = len(out)
                for tok in token_re.finditer(out, pos):
                    is_close = bool(tok.group(1))
                    if is_close:
                        depth -= 1
                        if depth == 0:
                            end_idx = tok.end()
                            break
                    elif not tok.group(0).rstrip().endswith("/>"):
                        depth += 1
            out = out[:start_idx] + out[end_idx:]
            removed = True
    return out, removed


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


def export_normalized_mp4(
    src_video: Path,
    src_probe: dict[str, Any],
    out_mp4: Path,
    *,
    target_w: int = 1080,
    target_h: int = 1920,
    target_fps: float = 30.0,
    target_i: float | None = LOUDNORM_TARGET_I,
) -> dict[str, Any]:
    """Normalize audio and ensure H.264 yuv420p + AAC 48kHz stereo at target geometry."""
    if not src_probe["has_video"]:
        raise RuntimeError(f"Source media has no video stream: {src_video}")
    if not src_probe["has_audio"]:
        raise RuntimeError(f"Source media has no audio stream: {src_video}")

    v_info = src_probe["video"]
    video_conforms = (
        v_info.get("codec") == "h264"
        and v_info.get("width") == target_w
        and v_info.get("height") == target_h
        and v_info.get("pix_fmt") == "yuv420p"
        and abs(float(v_info.get("fps") or 0.0) - target_fps) <= 0.05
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
            "-vf", f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2",
            "-r", f"{int(round(target_fps))}",
        ])

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp4 = out_mp4.with_name(f".{out_mp4.stem}.tmp_{os.getpid()}{out_mp4.suffix}")
    ln1 = None
    ln2 = None
    audio_args: list[str]
    if target_i is not None:
        ln1 = measure_loudnorm_pass1(src_video)
        input_i = str(ln1.get("input_i", ""))
        if not input_i or "inf" in input_i.lower():
            raise RuntimeError(f"Source audio is silent or unmeasurable (input_i={input_i!r}); cannot loudnorm to {target_i} LUFS.")
        af = (
            f"loudnorm=I={target_i}:TP={LOUDNORM_TARGET_TP}:LRA={LOUDNORM_TARGET_LRA}"
            f":measured_I={ln1['input_i']}"
            f":measured_LRA={ln1['input_lra']}"
            f":measured_TP={ln1['input_tp']}"
            f":measured_thresh={ln1['input_thresh']}"
            f":offset={ln1['target_offset']}"
            f":linear=true:print_format=json"
        )
        audio_args = ["-af", af]
    else:
        audio_args = []

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(src_video),
        *video_args,
        *audio_args,
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        str(tmp_mp4),
    ]
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
        if target_i is not None:
            ln2 = _extract_loudnorm_json(proc.stderr)
        os.replace(tmp_mp4, out_mp4)
    except Exception:
        if tmp_mp4.exists():
            tmp_mp4.unlink(missing_ok=True)
        raise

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


def export_thumbnail(
    mp4_path: Path,
    thumb_time_s: float,
    out_png: Path,
    check_ig_safe: bool,
    *,
    target_w: int = 1080,
    target_h: int = 1920,
) -> dict[str, Any]:
    """Extract a full-resolution PNG cover frame at thumb_time_s with atomic staging and non-black/IG checks."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_png = out_png.with_name(f".{out_png.stem}.tmp_{os.getpid()}{out_png.suffix}")
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-ss", f"{thumb_time_s:.3f}",
                "-i", str(mp4_path), "-frames:v", "1",
                "-vf", f"scale={target_w}:{target_h}", "-pix_fmt", "rgb24", "-c:v", "png",
                str(tmp_png),
            ],
            stdin=subprocess.DEVNULL,
            check=True,
        )
        meta = probe_media(tmp_png)
        w, h = meta["video"].get("width"), meta["video"].get("height")
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(tmp_png), "-vf", "format=gray", "-f", "rawvideo", "-"],
            stdin=subprocess.DEVNULL,
        )
        arr = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
        mean_luma = float(np.mean(arr)) if arr.size else 0.0
        p95_luma = float(np.percentile(arr, 95)) if arr.size else 0.0
        cover_lit = mean_luma > FRAME0_MIN_MEAN_LUMA or p95_luma > 12.0
        if not cover_lit:
            raise RuntimeError(
                f"Selected cover frame at {thumb_time_s:.2f}s is dark/black (mean={mean_luma:.2f}, p95={p95_luma:.2f})"
            )

        if check_ig_safe:
            if w == 1080 and h == 1920:
                ig_report = check_png_ig_safe(tmp_png)
            else:
                ig_report = {
                    "passed": True,
                    "skipped": True,
                    "reason": f"IG 4:5 portrait crop check skipped for non-portrait cover ({w}x{h})",
                }
        else:
            ig_report = None

        if w != target_w or h != target_h:
            raise RuntimeError(f"Cover frame dimensions {w}x{h} != expected {target_w}x{target_h}")
        if isinstance(ig_report, dict) and not ig_report.get("passed", False):
            raise RuntimeError("; ".join(ig_report.get("failures") or ["Cover frame failed IG 4:5 safe check"]))

        os.replace(tmp_png, out_png)
    except Exception:
        if tmp_png.exists():
            tmp_png.unlink(missing_ok=True)
        raise

    return {
        "path": str(out_png),
        "thumb_time_s": thumb_time_s,
        "width": w,
        "height": h,
        "mean_luma": round(mean_luma, 3),
        "p95_luma": round(p95_luma, 3),
        "cover_lit": cover_lit,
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
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    tmp_txt = out_txt.with_name(f".{out_txt.stem}.tmp_{os.getpid()}{out_txt.suffix}")
    tmp_txt.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp_txt, out_txt)
    return out_txt


def export_post_copy_txt(
    ep_meta: dict[str, Any],
    out_txt: Path,
    *,
    duration_s: float,
    thumb_time_s: float,
    platform: str,
    bundle_dir: Path,
) -> dict[str, Any]:
    """Write or safely update post copy TXT while preserving manual edits on rerun."""
    hash_file = bundle_dir / ".bundle_hashes.json"
    hashes: dict[str, Any] = _read_json_if_exists(hash_file)
    prior_gen_sha = hashes.get("txt_generated_sha256")
    if out_txt.is_file() and prior_gen_sha:
        current_sha = _sha256_file(out_txt)
        if current_sha != prior_gen_sha:
            return {
                "path": str(out_txt),
                "size_bytes": out_txt.stat().st_size,
                "sha256": current_sha,
                "preserved_user_edits": True,
            }

    export_metadata_txt(
        ep_meta,
        out_txt,
        duration_s=duration_s,
        thumb_time_s=thumb_time_s,
        platform=platform,
    )
    new_sha = _sha256_file(out_txt)
    hashes["txt_generated_sha256"] = new_sha
    hash_file.parent.mkdir(parents=True, exist_ok=True)
    tmp_hash = hash_file.with_name(f".bundle_hashes.tmp_{os.getpid()}.json")
    tmp_hash.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_hash, hash_file)
    return {
        "path": str(out_txt),
        "size_bytes": out_txt.stat().st_size,
        "sha256": new_sha,
        "preserved_user_edits": False,
    }


def export_srt_file(
    ep_dir: Path,
    out_srt: Path,
    *,
    master_duration_s: float,
) -> dict[str, Any]:
    """Export UTF-8 SRT captions from words.json using build_captions_html.build_chunks."""
    words_path = ep_dir / "words.json"
    if not words_path.is_file():
        raise RuntimeError(f"Cannot export SRT captions: missing words.json in {ep_dir} (unvoiced episode?)")
    raw_words = json.loads(words_path.read_text(encoding="utf-8"))
    if not isinstance(raw_words, list) or not raw_words:
        raise RuntimeError(f"Cannot export SRT captions: empty words.json in {ep_dir}")

    cap_mod = _load_build_captions_module()
    plan = _read_json_if_exists(ep_dir / "production-plan.json")
    norm_flag = plan.get("normalize_display", True)
    words = cap_mod.normalize_spoken_display(raw_words) if norm_flag else raw_words
    chunks = cap_mod.build_chunks(words)
    if not chunks:
        raise RuntimeError(f"build_chunks produced zero subtitle cues for {ep_dir}")

    max_end = max(0.05, float(master_duration_s))
    cues: list[dict[str, Any]] = []
    prev_end = 0.0
    for idx, ch in enumerate(chunks, start=1):
        text = " ".join(str(tok.get("w", "")).strip() for tok in ch.get("words", []) if str(tok.get("w", "")).strip()).strip()
        if not text:
            continue
        raw_s = float(ch.get("show_s", ch.get("s", 0.0)))
        raw_e = float(ch.get("show_e", ch.get("e", raw_s + 0.1)))
        start = max(prev_end, round(raw_s, 3), 0.0)
        if idx < len(chunks):
            next_raw_s = float(chunks[idx].get("show_s", chunks[idx].get("s", raw_e)))
            # Keep non-overlapping monotonic cue boundaries across adjacent subtitle phrases.
            ceiling = max(start + 0.05, min(max_end, round(next_raw_s, 3)))
        else:
            ceiling = max_end + 0.02
        end = round(min(raw_e, ceiling), 3)
        if end <= start:
            end = round(min(max_end + 0.02, start + max(0.05, float(ch.get("e", start + 0.1)) - float(ch.get("s", start)))), 3)
        if end <= start or start >= max_end + 0.02:
            raise RuntimeError(f"Invalid subtitle cue timing at cue #{idx}: start={start:.3f}, end={end:.3f}, master={master_duration_s:.3f}")
        if cues and start < cues[-1]["end"] - 1e-6:
            raise RuntimeError(f"Overlapping SRT cues at cue #{idx}: {start:.3f} < prev {cues[-1]['end']:.3f}")
        cues.append({"index": idx, "start": start, "end": end, "text": text})
        prev_end = end

    if not cues:
        raise RuntimeError(f"No valid SRT cues generated from {words_path}")

    final_word = str(words[-1].get("w", "")).strip()
    if final_word and final_word not in cues[-1]["text"]:
        raise RuntimeError(f"Final spoken token {final_word!r} missing from final SRT cue {cues[-1]['text']!r}")

    srt_blocks = [
        f"{cue['index']}\n{_format_srt_timestamp(cue['start'])} --> {_format_srt_timestamp(cue['end'])}\n{cue['text']}\n"
        for cue in cues
    ]
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    tmp_srt = out_srt.with_name(f".{out_srt.stem}.tmp_{os.getpid()}{out_srt.suffix}")
    try:
        tmp_srt.write_text("\n".join(srt_blocks), encoding="utf-8")
        os.replace(tmp_srt, out_srt)
    except Exception:
        if tmp_srt.exists():
            tmp_srt.unlink(missing_ok=True)
        raise

    return {
        "path": str(out_srt),
        "cue_count": len(cues),
        "word_count": len(words),
        "last_end_s": cues[-1]["end"],
        "final_word": final_word,
        "size_bytes": out_srt.stat().st_size,
    }


def _verify_clean_caption_diff(
    captioned_mp4: Path,
    clean_mp4: Path,
    ep_dir: Path,
    width: int,
    height: int,
    duration_s: float,
) -> dict[str, Any]:
    """Compare clean vs captioned master inside the caption band and verify caption glyphs were removed cleanly."""
    words_path = ep_dir / "words.json"
    if not words_path.is_file():
        return {"verified": True, "skipped": True, "reason": "No words.json in episode"}
    words = json.loads(words_path.read_text(encoding="utf-8"))
    if not isinstance(words, list) or not words:
        return {"verified": True, "skipped": True, "reason": "Empty words.json"}

    anchors = [0.25, 0.50, 0.72]
    sample_times: list[float] = []
    for frac in anchors:
        tok = words[min(len(words) - 1, max(0, int(len(words) * frac)))]
        t_mid = round((float(tok["s"]) + float(tok["e"])) * 0.5, 3)
        if 0.08 <= t_mid <= max(0.1, duration_s - 0.1):
            sample_times.append(t_mid)
    if not sample_times:
        sample_times = [round(duration_s * 0.5, 3)]

    y0 = int(round(height * 0.58)) if height >= width else int(round(height * 0.72))
    band_h = max(64, int(round(height * 0.14)) if height >= width else int(round(height * 0.24)))
    art_h = max(64, int(round(height * 0.50)))

    best_changed = 0
    best_max_diff = 0.0
    min_art_mae = 999.0

    for t in sample_times:
        raw_cap = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(captioned_mp4), "-frames:v", "1", "-vf", "format=gray", "-f", "rawvideo", "-"],
            stdin=subprocess.DEVNULL,
        )
        raw_cln = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(clean_mp4), "-frames:v", "1", "-vf", "format=gray", "-f", "rawvideo", "-"],
            stdin=subprocess.DEVNULL,
        )
        if len(raw_cap) != width * height or len(raw_cln) != width * height:
            continue
        arr_cap = np.frombuffer(raw_cap, dtype=np.uint8).reshape((height, width)).astype(np.float32)
        arr_cln = np.frombuffer(raw_cln, dtype=np.uint8).reshape((height, width)).astype(np.float32)
        band_diff = np.abs(arr_cap[y0 : min(height, y0 + band_h), :] - arr_cln[y0 : min(height, y0 + band_h), :])
        art_diff = np.abs(arr_cap[:art_h, :] - arr_cln[:art_h, :])
        changed_px = int(np.sum(band_diff > 18.0))
        max_diff = float(np.max(band_diff)) if band_diff.size else 0.0
        art_mae = float(np.mean(art_diff)) if art_diff.size else 0.0
        best_changed = max(best_changed, changed_px)
        best_max_diff = max(best_max_diff, max_diff)
        min_art_mae = min(min_art_mae, art_mae)

    verified = best_changed >= 20 and best_max_diff >= 18.0 and min_art_mae <= 14.0
    if not verified:
        raise RuntimeError(
            f"Clean MP4 caption-removal check failed: changed_caption_px={best_changed}, "
            f"max_diff={best_max_diff:.1f}, artwork_mae={min_art_mae:.2f}"
        )
    return {
        "verified": True,
        "skipped": False,
        "sample_times_s": sample_times,
        "caption_band_changed_px": best_changed,
        "caption_band_max_diff": round(best_max_diff, 2),
        "artwork_mae": round(min_art_mae, 3),
    }


def export_clean_mp4(
    ep_dir: Path,
    src_video: Path,
    src_probe: dict[str, Any],
    out_clean_mp4: Path,
    *,
    audio_mode: str = "voice_mix",
) -> dict[str, Any]:
    """Render clean caption-free MP4 via isolated HyperFrames stage without modifying master or index.html."""
    index_path = ep_dir / "index.html"
    if not index_path.is_file():
        raise FileNotFoundError(f"Cannot render clean MP4: index.html not found in {ep_dir}")
    if not HYPERFRAMES_CLI.is_file():
        raise FileNotFoundError(f"HyperFrames CLI not found at {HYPERFRAMES_CLI}")

    src_html = index_path.read_text(encoding="utf-8")
    clean_html, removed_captions = _strip_captions_track_html(src_html)
    has_cap_ref = ("captions.html" in src_html.lower()) or ('data-track-kind="captions"' in src_html.lower()) or ("data-track-kind='captions'" in src_html.lower())
    if has_cap_ref and not removed_captions:
        raise RuntimeError(f"index.html in {ep_dir} contains caption references that could not be cleanly stripped.")

    v_src = src_probe["video"]
    target_w = int(v_src.get("width") or 1080)
    target_h = int(v_src.get("height") or 1920)
    target_fps = float(v_src.get("fps") or 30.0)
    target_i = LOUDNORM_TARGET_I if audio_mode == "voice_mix" else None

    hw = load_hw_config()
    gpu_flags: list[str] = []
    if hw.get("encoder", {}).get("hyperframes_gpu"):
        gpu_flags.append("--gpu")
    if hw.get("chromium", {}).get("browser_gpu"):
        gpu_flags.append("--browser-gpu")
    workers = str(hw.get("chromium", {}).get("workers", 2))
    kf = str(hw.get("encoder", {}).get("keyframe_interval_s", 2))

    out_clean_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ml_clean_") as tmp_root:
        stage_dir = Path(tmp_root) / ep_dir.name
        stage_dir.mkdir(parents=True, exist_ok=True)

        for rel_dir in ("compositions", "core", "assets"):
            src_sub = ep_dir / rel_dir
            if src_sub.is_dir():
                shutil.copytree(src_sub, stage_dir / rel_dir, dirs_exist_ok=True)
        for rel_file in ("hyperframes.json", "mix.wav", "words.json", "voice_timings.json", "production-plan.json", "sound.py"):
            src_f = ep_dir / rel_file
            if src_f.is_file():
                shutil.copy2(src_f, stage_dir / rel_file)

        (stage_dir / "index.html").write_text(clean_html, encoding="utf-8")
        raw_clean = Path(tmp_root) / f"{ep_dir.name}_raw_clean.mp4"
        staged_clean = out_clean_mp4.with_name(f".{out_clean_mp4.stem}.tmp_{os.getpid()}{out_clean_mp4.suffix}")

        try:
            proc = subprocess.run(
                [
                    "node", str(HYPERFRAMES_CLI), "render",
                    "--quality", "delivery",
                    "--fps", str(int(round(target_fps))),
                    "--workers", workers,
                    "--keyframe-interval", kf,
                    *gpu_flags,
                    "-o", str(raw_clean),
                ],
                cwd=stage_dir,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0 or not raw_clean.is_file():
                raise RuntimeError(f"HyperFrames clean render failed (exit={proc.returncode}):\n{proc.stderr}\n{proc.stdout}")

            raw_probe = probe_media(raw_clean)
            encode_info = export_normalized_mp4(
                raw_clean,
                raw_probe,
                staged_clean,
                target_w=target_w,
                target_h=target_h,
                target_fps=target_fps,
                target_i=target_i,
            )
            clean_probe = probe_media(staged_clean)
            clean_v = clean_probe["video"]
            clean_a = clean_probe["audio"]
            if clean_v.get("width") != target_w or clean_v.get("height") != target_h:
                raise RuntimeError(f"Clean MP4 size {clean_v.get('width')}x{clean_v.get('height')} != {target_w}x{target_h}")
            if clean_v.get("pix_fmt") != "yuv420p" or clean_v.get("codec") != "h264":
                raise RuntimeError(f"Clean MP4 stream format mismatch: {clean_v}")
            if clean_a.get("sample_rate") != 48000 or clean_a.get("channels") != 2:
                raise RuntimeError(f"Clean MP4 audio stream mismatch: {clean_a}")
            if abs(clean_probe["duration_s"] - src_probe["duration_s"]) > 0.25:
                raise RuntimeError(
                    f"Clean MP4 duration {clean_probe['duration_s']:.3f}s drifted from master {src_probe['duration_s']:.3f}s"
                )

            loudness = measure_ebur128(staged_clean)
            lufs = loudness["integrated_lufs"]
            if audio_mode == "voice_mix":
                if not math.isfinite(lufs) or not (QA_MIN_LUFS <= lufs <= QA_MAX_LUFS):
                    raise RuntimeError(f"Clean MP4 loudness {lufs:.2f} LUFS outside [{QA_MIN_LUFS}, {QA_MAX_LUFS}]")
            elif audio_mode == "bed":
                if not math.isfinite(lufs) or not (BED_MIN_LUFS <= lufs <= BED_MAX_LUFS):
                    raise RuntimeError(f"Clean MP4 bed loudness {lufs:.2f} LUFS outside [{BED_MIN_LUFS}, {BED_MAX_LUFS}]")

            diff_report = (
                _verify_clean_caption_diff(src_video, staged_clean, ep_dir, target_w, target_h, src_probe["duration_s"])
                if removed_captions
                else {"verified": True, "skipped": True, "reason": "No caption track in index.html"}
            )
            os.replace(staged_clean, out_clean_mp4)
        except Exception:
            if staged_clean.exists():
                staged_clean.unlink(missing_ok=True)
            raise

    return {
        "path": str(out_clean_mp4),
        "caption_track_stripped": removed_captions,
        "encode": encode_info,
        "ffprobe": clean_probe,
        "loudness": loudness,
        "caption_diff_check": diff_report,
        "size_bytes": out_clean_mp4.stat().st_size,
    }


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
    expected_w: int = 1080,
    expected_h: int = 1920,
    expected_fps: float = 30.0,
    audio_mode: str = "voice_mix",
) -> dict[str, Any]:
    """Execute strict broadcast + platform QA checks on all 3 bundle files."""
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
    if v.get("width") != expected_w or v.get("height") != expected_h:
        failures.append(f"Expected resolution {expected_w}x{expected_h}, got {v.get('width')}x{v.get('height')}")
    if abs(float(v.get("fps") or 0.0) - expected_fps) > 0.05:
        failures.append(f"Expected {expected_fps:.0f} fps, got {v.get('fps')}")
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
    if audio_mode == "voice_mix":
        if not math.isfinite(i_lufs) or not (QA_MIN_LUFS <= i_lufs <= QA_MAX_LUFS):
            failures.append(f"Integrated loudness {i_lufs:.2f} LUFS outside [{QA_MIN_LUFS:.1f}, {QA_MAX_LUFS:.1f}] LUFS")
        if not math.isfinite(tp_dbfs) or tp_dbfs > QA_MAX_TP_DBFS:
            failures.append(f"True peak {tp_dbfs:.2f} dBTP exceeds {QA_MAX_TP_DBFS:.1f} dBTP")
    elif audio_mode == "bed":
        if not math.isfinite(i_lufs) or not (BED_MIN_LUFS <= i_lufs <= BED_MAX_LUFS):
            failures.append(f"Bed integrated loudness {i_lufs:.2f} LUFS outside [{BED_MIN_LUFS:.1f}, {BED_MAX_LUFS:.1f}] LUFS")
        if not math.isfinite(tp_dbfs) or tp_dbfs > QA_MAX_TP_DBFS:
            failures.append(f"True peak {tp_dbfs:.2f} dBTP exceeds {QA_MAX_TP_DBFS:.1f} dBTP")

    if thumb_report.get("width") != expected_w or thumb_report.get("height") != expected_h:
        failures.append(
            f"Thumbnail dimensions must be {expected_w}x{expected_h}, got {thumb_report.get('width')}x{thumb_report.get('height')}"
        )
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
            "mp4": {"path": str(mp4_path), "size_bytes": mp4_path.stat().st_size if mp4_path.is_file() else 0},
            "png": {"path": str(png_path), "size_bytes": png_path.stat().st_size if png_path.is_file() else 0},
            "txt": {"path": str(txt_path), "size_bytes": txt_path.stat().st_size if txt_path.is_file() else 0},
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
    clean_mp4: bool = False,
    srt: bool = False,
    cover: bool = False,
    post_copy: bool = False,
    master_bundle: bool = False,
) -> dict[str, Any]:
    """Build either the default 3-file publish bundle or strictly requested opt-in deliverables."""
    ep_dir = episode_dir.resolve()
    if not ep_dir.is_dir():
        raise FileNotFoundError(f"Episode directory not found: {ep_dir}")

    src_video = find_episode_video(ep_dir)
    src_probe = probe_media(src_video)
    src_v = src_probe["video"]
    target_w = int(src_v.get("width") or 1080)
    target_h = int(src_v.get("height") or 1920)
    target_fps = float(src_v.get("fps") or 30.0)
    ep_meta = load_episode_metadata(ep_dir, title_override=title)
    safe_title = ep_meta["safe_title"]
    plan_audio_mode = str(ep_meta["plan"].get("audio_mode") or ("bed" if ep_meta["plan"].get("voiced") is False else "voice_mix"))
    target_i = LOUDNORM_TARGET_I if plan_audio_mode == "voice_mix" else None

    bundle_dir = (out_root or (REPO_ROOT / "exports")).resolve() / safe_title
    bundle_dir.mkdir(parents=True, exist_ok=True)
    chosen_thumb_time = resolve_thumb_time(src_probe["duration_s"], thumb_time, ep_meta)

    extras_flags = {"clean_mp4": clean_mp4, "srt": srt, "cover": cover, "post_copy": post_copy}
    extras_only = any(extras_flags.values()) and not master_bundle

    if not extras_only:
        out_mp4 = bundle_dir / f"{safe_title}.mp4"
        out_png = bundle_dir / f"{safe_title}.png"
        out_txt = bundle_dir / f"{safe_title}.txt"
        encode_info = export_normalized_mp4(
            src_video,
            src_probe,
            out_mp4,
            target_w=target_w,
            target_h=target_h,
            target_fps=target_fps,
            target_i=target_i,
        )
        thumb_report = export_thumbnail(
            out_mp4,
            chosen_thumb_time,
            out_png,
            check_ig_safe=check_ig_safe,
            target_w=target_w,
            target_h=target_h,
        )
        txt_info = export_post_copy_txt(
            ep_meta,
            out_txt,
            duration_s=src_probe["duration_s"],
            thumb_time_s=chosen_thumb_time,
            platform=platform,
            bundle_dir=bundle_dir,
        )
        qa = run_qa_gate(
            out_mp4,
            out_png,
            out_txt,
            platform=platform,
            thumb_report=thumb_report,
            expected_w=target_w,
            expected_h=target_h,
            expected_fps=target_fps,
            audio_mode=plan_audio_mode,
        )
        output_files: dict[str, Any] = {
            "mp4": str(out_mp4),
            "png": str(out_png),
            "txt": str(out_txt),
        }
        extras_reports: dict[str, Any] = {}
        if any(extras_flags.values()):
            if clean_mp4:
                clean_rep = export_clean_mp4(
                    ep_dir, src_video, src_probe, bundle_dir / f"{safe_title}_clean.mp4", audio_mode=plan_audio_mode
                )
                extras_reports["clean_mp4"] = clean_rep
                output_files["clean_mp4"] = clean_rep["path"]
            if srt:
                srt_rep = export_srt_file(ep_dir, bundle_dir / f"{safe_title}.srt", master_duration_s=src_probe["duration_s"])
                extras_reports["srt"] = srt_rep
                output_files["srt"] = srt_rep["path"]
        return {
            "mode": "default_bundle" if not any(extras_flags.values()) else "master_plus_extras",
            "episode_dir": str(ep_dir),
            "source_video": str(src_video),
            "bundle_dir": str(bundle_dir),
            "title": ep_meta["display_title"],
            "safe_title": safe_title,
            "encode": encode_info,
            "post_copy": txt_info,
            "extras": extras_reports,
            "output_files": output_files,
            "qa": qa,
        }

    # Opt-in deliverables mode: create ONLY requested outputs cleanly and atomically.
    extras_reports = {}
    output_files = {}
    failures: list[str] = []

    if clean_mp4:
        clean_rep = export_clean_mp4(
            ep_dir, src_video, src_probe, bundle_dir / f"{safe_title}_clean.mp4", audio_mode=plan_audio_mode
        )
        extras_reports["clean_mp4"] = clean_rep
        output_files["clean_mp4"] = clean_rep["path"]

    if srt:
        srt_rep = export_srt_file(ep_dir, bundle_dir / f"{safe_title}.srt", master_duration_s=src_probe["duration_s"])
        extras_reports["srt"] = srt_rep
        output_files["srt"] = srt_rep["path"]

    if cover:
        cover_rep = export_thumbnail(
            src_video,
            chosen_thumb_time,
            bundle_dir / f"{safe_title}.png",
            check_ig_safe=check_ig_safe,
            target_w=target_w,
            target_h=target_h,
        )
        extras_reports["cover"] = cover_rep
        output_files["cover"] = cover_rep["path"]

    if post_copy:
        copy_rep = export_post_copy_txt(
            ep_meta,
            bundle_dir / f"{safe_title}.txt",
            duration_s=src_probe["duration_s"],
            thumb_time_s=chosen_thumb_time,
            platform=platform,
            bundle_dir=bundle_dir,
        )
        extras_reports["post_copy"] = copy_rep
        output_files["post_copy"] = copy_rep["path"]

    return {
        "mode": "extras_bundle",
        "requested_outputs": [k for k, enabled in extras_flags.items() if enabled],
        "episode_dir": str(ep_dir),
        "source_video": str(src_video),
        "bundle_dir": str(bundle_dir),
        "title": ep_meta["display_title"],
        "safe_title": safe_title,
        "extras": extras_reports,
        "output_files": output_files,
        "qa": {
            "passed": len(failures) == 0,
            "platform": platform,
            "failures": failures,
            "files": {k: {"path": p, "size_bytes": Path(p).stat().st_size} for k, p in output_files.items()},
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=Path, required=True, help="Episode directory containing rendered master.mp4")
    parser.add_argument("--title", type=str, default=None, help="Optional display/safe title override")
    parser.add_argument("--thumb-time", type=float, default=None, help="Thumbnail extraction timestamp in seconds")
    parser.add_argument("--platform", choices=["ig", "yt", "both"], default="ig", help="Target distribution platform")
    parser.add_argument("--out-root", type=Path, default=None, help="Output root directory (default: exports/)")
    parser.add_argument("--check-ig-safe", action="store_true", help="Verify thumbnail focal weight inside IG 4:5 safe band")
    parser.add_argument("--clean-mp4", action="store_true", help="Export clean caption-free MP4 rendered directly from HyperFrames")
    parser.add_argument("--srt", action="store_true", help="Export UTF-8 SRT subtitles from words.json")
    parser.add_argument("--cover", action="store_true", help="Export PNG cover thumbnail")
    parser.add_argument("--post-copy", action="store_true", help="Export post copy TXT (preserving user edits on rerun)")
    parser.add_argument("--master-bundle", action="store_true", help="Also build the full 3-file master bundle alongside any extras flags")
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
            clean_mp4=args.clean_mp4,
            srt=args.srt,
            cover=args.cover,
            post_copy=args.post_copy,
            master_bundle=args.master_bundle,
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
