"""Render and validate MotionLab's 37 non-preset style examples via pinned HyperFrames."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import style_registry  # noqa: E402
from tools.hyperframes_runtime import CORE_MODULES, ensure_local_gsap  # noqa: E402

HYPERFRAMES_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
EXAMPLES_DIR = REPO_ROOT / "docs" / "style-library" / "examples"
CLIPS_DIR = EXAMPLES_DIR / "clips"
PREVIEWS_DIR = REPO_ROOT / "docs" / "style-library" / "previews"


def provision_harness_runtime() -> None:
    """Copy local core modules and bundled GSAP into examples/ cleanly (gitignored)."""
    core_dst = EXAMPLES_DIR / "core"
    core_dst.mkdir(parents=True, exist_ok=True)
    for mod in CORE_MODULES:
        src = REPO_ROOT / "core" / mod
        if src.is_file():
            dst = core_dst / mod
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    ensure_local_gsap(EXAMPLES_DIR)


def _peak_time_for_style(style_id: str) -> float:
    # Peak-action frame timestamps capturing mid/resolved demonstration beat cleanly
    overrides = {
        "mm/pixel-mythology": 2.95,
        "mm/cutout-puppet": 1.85,
        "mm/cinematic-cel": 1.55,
        "mm/madhubani": 3.85,
        "lemo/dark-documentary": 2.75,
        "lemo/security-xray": 2.55,
        "anidoodle/charcoalErasure": 3.55,
        "anidoodle/embroidery": 3.45,
        "anidoodle/paperCraft": 3.15,
        "anidoodle/scrapbook": 3.55,
        "huashu/t3_finance_chart": 3.75,
        "motionforge/receipt-roll": 3.65,
    }
    return overrides.get(style_id, 2.85)


def verify_clip_motion(clip_path: Path, style_id: str) -> dict[str, Any]:
    """Verify clip metadata via ffprobe and inspect motion delta between 0.25s and 2.85s."""
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_streams", "-show_format", str(clip_path),
        ],
        capture_output=True, text=True, check=False,
    )
    if probe.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {clip_path}: {probe.stderr}")
    info = json.loads(probe.stdout)
    vstream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not vstream:
        raise RuntimeError(f"No video stream in {clip_path}")
    width = int(vstream["width"])
    height = int(vstream["height"])
    if (width, height) != (1080, 1920):
        raise RuntimeError(f"{clip_path}: expected 1080x1920, got {width}x{height}")

    # Compare early (0.2s) vs peak (2.8s) frame RMS pixel diff using ffmpeg raw grayscale
    def _sample_gray(ts: float) -> bytes:
        res = subprocess.run(
            [
                "ffmpeg", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(clip_path),
                "-frames:v", "1", "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "pipe:1",
            ],
            capture_output=True, check=True,
        )
        return res.stdout

    f_early = _sample_gray(0.20)
    f_peak = _sample_gray(_peak_time_for_style(style_id))
    f_late = _sample_gray(4.00)
    if not f_early or not f_peak:
        raise RuntimeError(f"{clip_path}: failed frame decode")
    mean_luma = sum(f_peak) / len(f_peak)
    diffs_ep = [abs(a - b) for a, b in zip(f_early, f_peak)]
    diffs_pl = [abs(a - b) for a, b in zip(f_peak, f_late)]
    diff_early_peak = sum(diffs_ep) / len(f_peak)
    diff_peak_late = sum(diffs_pl) / len(f_peak)
    motion_delta = max(diff_early_peak, diff_peak_late)
    changed_frac = max(
        sum(1 for d in diffs_ep if d >= 12) / len(f_peak),
        sum(1 for d in diffs_pl if d >= 12) / len(f_peak),
    )
    if mean_luma < 8.0 or mean_luma > 251.0:
        raise RuntimeError(f"{clip_path}: suspicious mean_luma={mean_luma:.1f}")
    if motion_delta < 0.8 and changed_frac < 0.015:
        raise RuntimeError(f"{clip_path}: near-static clip (motion_delta={motion_delta:.3f}, changed_frac={changed_frac:.3f})")
    return {
        "style_id": style_id,
        "clip": str(clip_path.relative_to(REPO_ROOT).as_posix()),
        "width": width,
        "height": height,
        "mean_luma": round(mean_luma, 2),
        "motion_delta": round(motion_delta, 2),
        "changed_frac": round(changed_frac, 4),
    }


def extract_preview(clip_path: Path, style_id: str) -> Path:
    src, leaf = style_id.split("/", 1)
    out_jpg = PREVIEWS_DIR / src / f"{leaf}.jpg"
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    peak_s = _peak_time_for_style(style_id)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-ss", f"{peak_s:.2f}",
            "-i", str(clip_path), "-frames:v", "1",
            "-vf", "scale=720:1280", "-q:v", "2", str(out_jpg),
        ],
        check=True,
    )
    return out_jpg


def run_examples(
    style_ids: list[str] | None = None,
    *,
    quality: str = "looks",
    workers: int = 2,
    verify_only: bool = False,
) -> dict[str, Any]:
    provision_harness_runtime()
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    targets = style_ids or [sid for sid in style_registry.APPROVED_40_IDS if not sid.startswith("3d/")]

    if not verify_only:
        # Run HyperFrames lint & check once on the shared fixture harness
        for cmd in (["lint"], ["check", "--json"]):
            res = subprocess.run(
                ["node", str(HYPERFRAMES_CLI), *cmd],
                cwd=EXAMPLES_DIR, capture_output=True, text=True, check=False,
            )
            if res.returncode != 0:
                raise RuntimeError(f"hyperframes {' '.join(cmd)} failed:\n{res.stdout}\n{res.stderr}")

        batch_rows = [
            {"safe": sid.replace("/", "__"), "style_id": sid, "label": "", "seed": 42}
            for sid in targets
        ]
        batch_file = EXAMPLES_DIR / "batch_non_presets.json"
        batch_file.write_text(json.dumps(batch_rows, indent=2) + "\n", encoding="utf-8")

        try:
            render_cmd = [
                "node", str(HYPERFRAMES_CLI), "render",
                "--batch", str(batch_file),
                "--quality", quality,
                "--fps", "30",
                "--workers", str(workers),
                "--output", str(CLIPS_DIR / "{safe}.mp4"),
            ]
            res = subprocess.run(render_cmd, cwd=EXAMPLES_DIR, capture_output=False, check=False)
            if res.returncode != 0:
                raise RuntimeError(f"HyperFrames batch render failed with exit {res.returncode}")
        finally:
            if batch_file.exists():
                batch_file.unlink()
            manifest = CLIPS_DIR / "manifest.json"
            if manifest.exists():
                manifest.unlink()
            hf_tmp = EXAMPLES_DIR / ".hyperframes"
            if hf_tmp.exists():
                shutil.rmtree(hf_tmp, ignore_errors=True)

    verified = []
    failures = []
    for sid in targets:
        clip_path = CLIPS_DIR / f"{sid.replace('/', '__')}.mp4"
        if not clip_path.is_file():
            failures.append(f"Missing rendered clip for {sid}: {clip_path}")
            continue
        try:
            metrics = verify_clip_motion(clip_path, sid)
            preview = extract_preview(clip_path, sid)
            metrics["preview"] = str(preview.relative_to(REPO_ROOT).as_posix())
            verified.append(metrics)
        except Exception as exc:
            extract_preview(clip_path, sid)
            failures.append(f"{sid}: {exc}")

    return {"count": len(verified), "failures": failures, "styles": verified}


def main() -> int:
    parser = argparse.ArgumentParser(description="Render & verify 37 non-preset MotionLab style examples.")
    parser.add_argument("--style", action="append", help="Optional specific style ID(s) to render.")
    parser.add_argument("--quality", default="looks", choices=["draft", "looks", "delivery"])
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--verify-only", action="store_true", help="Verify existing clips and regenerate previews without re-rendering.")
    args = parser.parse_args()

    report = run_examples(args.style, quality=args.quality, workers=args.workers, verify_only=args.verify_only)
    print(json.dumps(report, indent=2))
    return 1 if report["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
