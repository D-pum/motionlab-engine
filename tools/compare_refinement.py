"""Render and compare matched baseline/refined HyperFrames shots at the same settings."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from hyperframes_runtime import render_hyperframes, load_hw_config
from visual_preflight import analyze_frame_pixels


def probe_video(path: Path) -> dict[str, Any]:
    report = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(path),
    ], stdin=subprocess.DEVNULL))
    stream = report["streams"][0]
    return {
        "width": stream["width"], "height": stream["height"], "fps": stream["avg_frame_rate"],
        "frames": int(stream["nb_frames"]), "duration_s": float(stream["duration"]),
        "codec": stream["codec_name"],
    }


def extract_frame(video: Path, at: float, output: Path) -> None:
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-ss", str(at), "-i", str(video), "-frames:v", "1",
        "-vf", "scale=540:960:flags=area", "-update", "1", str(output),
    ], stdin=subprocess.DEVNULL, check=True)


def labeled_pair(baseline: Path, refined: Path, output: Path) -> None:
    font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arialbd.ttf"
    font = "font=sans-serif"
    if font_path.is_file():
        escaped = font_path.as_posix().replace(":", r"\:")
        font = f"fontfile='{escaped}'"
    def label(text: str) -> str:
        return f"pad=iw:ih+54:0:54:color=0x191d1e,drawtext={font}:text='{text}':x=20:y=11:fontsize=30:fontcolor=white"

    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(baseline), "-i", str(refined),
        "-filter_complex", f"[0:v]{label('BASELINE')}[a];[1:v]{label('REFINED')}[b];[a][b]hstack=inputs=2",
        "-frames:v", "1", "-q:v", "2", "-update", "1", str(output),
    ], stdin=subprocess.DEVNULL, check=True)


def compare(production: Path, *, render: bool, baseline: str, refined: str, quality: str, fps: int) -> dict[str, Any]:
    production = production.resolve()
    renders = production / "assets" / "renders"
    renders.mkdir(parents=True, exist_ok=True)
    options = {"baseline": baseline, "refined": refined}
    videos = {name: renders / f"{name}.mp4" for name in options}
    metric_paths = {name: production / f"render_{name}_metrics.json" for name in options}
    if render:
        for name, composition in options.items():
            print(f"Rendering {name} ({composition}) with matched settings...", flush=True)
            result = render_hyperframes(
                production, videos[name], composition=composition, quality=quality, fps=str(fps),
                metrics_path=metric_paths[name],
            )
            print(json.dumps(result["metrics"], indent=2), flush=True)

    video_specs = {name: probe_video(video) for name, video in videos.items()}
    if video_specs["baseline"] != video_specs["refined"]:
        raise ValueError(f"Unmatched encoded variants: {video_specs}")
    spec = video_specs["baseline"]
    if (spec["width"], spec["height"]) != (1080, 1920):
        raise ValueError("The comparison uses MotionLab portrait 1080x1920 preflight coordinates.")
    if spec["frames"] < 3:
        raise ValueError("Comparison requires at least three frames in each variant.")
    timing = {name: json.loads(path.read_text(encoding="utf-8")) for name, path in metric_paths.items()}
    for name, metrics in timing.items():
        if not metrics.get("success") or metrics.get("frames") != spec["frames"]:
            raise ValueError(f"Missing, failed or unmatched render metrics for {name}")
        if Path(metrics["outputPath"]).resolve() != videos[name].resolve():
            raise ValueError(f"Render metrics refer to a different file for {name}")
    for name, metrics in timing.items():
        if metrics.get("quality") != quality or str(metrics.get("fps")) != str(fps):
            raise ValueError(f"Render quality or FPS does not match the requested comparison for {name}")
        if metrics.get("composition") != options[name]:
            raise ValueError(f"Render metrics refer to a different composition for {name}")
    same_settings = all(
        timing["baseline"].get(key) == timing["refined"].get(key)
        for key in ("quality", "fps", "workers", "browserGpuRequested")
    )
    if not same_settings:
        raise ValueError("Render metrics use different capture settings")
    same_backend = all(
        timing["baseline"].get(key) == timing["refined"].get(key)
        for key in ("encoder", "gpuBackend", "browserGpuMode", "gpuRequested")
    )
    elapsed_base = timing["baseline"]["renderSeconds"]
    elapsed_refined = timing["refined"]["renderSeconds"]
    if elapsed_base <= 0 or elapsed_refined <= 0:
        raise ValueError("Render times must be positive.")
    frames = {}
    times = [round(spec["duration_s"] * fraction, 3) for fraction in (0.125, 0.5, 0.875)]
    with tempfile.TemporaryDirectory(prefix="refinement_review_", dir=production) as directory:
        scratch = Path(directory)
        for name, video in videos.items():
            frames[name] = []
            for index, at in enumerate(times):
                frame = scratch / f"{name}_{index}.png"
                extract_frame(video, at, frame)
                stats = analyze_frame_pixels(frame, f"{name} @ {at:g}s")
                stats.pop("file", None)
                frames[name].append(stats)
        labeled_pair(scratch / "baseline_1.png", scratch / "refined_1.png", production / "comparison.jpg")

    hw = load_hw_config()
    report = {
        "video": spec, "compositions": options, "quality": quality,
        "workers": timing["baseline"].get("workers"),
        "configured_gpu": hw.get("gpu", {}).get("primary"),
        "render_metrics": timing, "same_reported_backend": same_backend,
        "relative_refined_time": round(elapsed_refined / elapsed_base, 3) if same_backend else None,
        "additional_render_seconds": round(elapsed_refined - elapsed_base, 3) if same_backend else None,
        "sample_times_s": times, "encoded_frame_preflight": frames,
        "pixel_checks_passed": all(not stats["failures"] for variant in frames.values() for stats in variant),
        "comparison_image": "comparison.jpg",
        "visual_review": "Review the paired frames and playback for material credibility, geometry, contact, light, atmosphere and motion.",
    }
    output = production / "refinement_comparison.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production", type=Path)
    parser.add_argument("--render", action="store_true", help="Render both variants sequentially before comparing.")
    parser.add_argument("--baseline", default="compositions/baseline.html")
    parser.add_argument("--refined", default="compositions/refined.html")
    parser.add_argument("--quality", choices=["draft", "looks", "delivery"], default="delivery")
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()
    report = compare(args.production, render=args.render, baseline=args.baseline, refined=args.refined,
                     quality=args.quality, fps=args.fps)
    print(json.dumps(report, indent=2))
    if not report["pixel_checks_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
