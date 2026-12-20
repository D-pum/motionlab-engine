"""Audit, render (portrait + landscape), benchmark, and extract previews for the 3 Three.js presets."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import style_registry  # noqa: E402
from tools.hyperframes_runtime import ensure_local_gsap, load_hw_config, provision_core  # noqa: E402

PYTHON_EXE = REPO_ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
HYPERFRAMES_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
AUDIT_3D_SCRIPT = REPO_ROOT / "workflows" / "audits" / "audit_3d_scene.py"
EX3D_DIR = REPO_ROOT / "docs" / "style-library" / "examples" / "3d"
CLIPS_DIR = REPO_ROOT / "docs" / "style-library" / "examples" / "clips"
PREVIEWS_DIR = REPO_ROOT / "docs" / "style-library" / "previews" / "3d"

PRESETS = (
    ("3d/low-poly-world", "s01_low_poly_world", "3d__low-poly-world", 2.85),
    ("3d/data-city", "s01_data_city", "3d__data-city", 3.45),
    ("3d/particle-morph", "s01_particle_morph", "3d__particle-morph", 3.55),
)


def _write_root_html(comp_id: str, width: int, height: int) -> None:
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>MotionLab 3D Preset Example - {comp_id}</title>
  <script src="./assets/gsap.min.js"></script>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: #0B1018; }}
    #root {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; }}
  </style>
</head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-duration="5" data-width="{width}" data-height="{height}">
    <div
      id="{comp_id}"
      data-composition-id="{comp_id}"
      data-composition-src="compositions/{comp_id}.html"
      data-track-index="0"
      data-track-kind="graphics"
      data-start="0"
      data-duration="5"
      data-width="{width}"
      data-height="{height}"
    ></div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const rootTl = gsap.timeline({{ paused: true }});
    rootTl.to({{}}, {{ duration: 5 }}, 0);
    window.__timelines["main"] = rootTl;
  </script>
</body>
</html>
"""
    (EX3D_DIR / "index.html").write_text(html, encoding="utf-8")
    (EX3D_DIR / "hyperframes.json").write_text(
        json.dumps({"format": "mp4", "fps": 30, "width": width, "height": height, "duration": 5.0}, indent=2) + "\n",
        encoding="utf-8",
    )


def _sync_core_files() -> None:
    provision_core(EX3D_DIR)
    ensure_local_gsap(EX3D_DIR)
    # Also ensure latest core/presets3d/*.js & stylePrimitives.js are mirrored into EX3D_DIR/core
    for rel in (
        "stylePrimitives.js",
        "poissonPlacement.js",
        "presets3d/index.js",
        "presets3d/mount3d.js",
        "presets3d/lowPolyWorld.js",
        "presets3d/dataCity.js",
        "presets3d/particleMorph.js",
    ):
        src = REPO_ROOT / "core" / rel
        dst = EX3D_DIR / "core" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    # Mirror styles/*.js next to EX3D_DIR parent cleanly (already under docs/style-library/examples/styles/)


def _run_audit(comp_id: str) -> dict[str, Any]:
    scene = EX3D_DIR / "compositions" / f"{comp_id}.html"
    out_json = EX3D_DIR / f"audit_3d_{comp_id}.json"
    res = subprocess.run(
        [str(PYTHON_EXE), str(AUDIT_3D_SCRIPT), str(scene), "--both", "--duration", "5.0", "--output", str(out_json)],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    if not out_json.is_file():
        raise RuntimeError(f"audit_3d_scene failed on {comp_id} (exit {res.returncode}): {res.stderr}\n{res.stdout}")
    report = json.loads(out_json.read_text(encoding="utf-8"))
    if res.returncode != 0 or not report.get("passed"):
        raise RuntimeError(f"Spatial 3D audit failed on {comp_id}:\n{json.dumps(report, indent=2)}")
    return report


def _render_variant(comp_id: str, out_mp4: Path, width: int, height: int, quality: str, workers: int) -> dict[str, Any]:
    _write_root_html(comp_id, width, height)
    for cmd in (["lint"], ["check", "--json"]):
        chk = subprocess.run(
            ["node", str(HYPERFRAMES_CLI), *cmd],
            cwd=EX3D_DIR, capture_output=True, text=True, check=False,
        )
        if chk.returncode != 0:
            raise RuntimeError(f"{comp_id} {width}x{height} {' '.join(cmd)} failed:\n{chk.stdout}\n{chk.stderr}")

    hw = load_hw_config()
    gpu_flags: list[str] = []
    if hw.get("encoder", {}).get("hyperframes_gpu"):
        gpu_flags.append("--gpu")
    if hw.get("chromium", {}).get("browser_gpu"):
        gpu_flags.append("--browser-gpu")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    res = subprocess.run(
        [
            "node", str(HYPERFRAMES_CLI), "render",
            "--quality", quality, "--fps", "30", "--workers", str(workers),
            *gpu_flags, "-o", str(out_mp4),
        ],
        cwd=EX3D_DIR, capture_output=True, text=True, check=False,
    )
    elapsed = round(time.perf_counter() - t0, 2)
    hf_dir = EX3D_DIR / ".hyperframes"
    if hf_dir.exists():
        shutil.rmtree(hf_dir, ignore_errors=True)
    if res.returncode != 0:
        raise RuntimeError(f"HyperFrames render failed on {comp_id} {width}x{height}:\n{res.stderr}\n{res.stdout}")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(out_mp4)],
        capture_output=True, text=True, check=True,
    )
    vs = next(s for s in json.loads(probe.stdout)["streams"] if s["codec_type"] == "video")
    if (int(vs["width"]), int(vs["height"])) != (width, height):
        raise RuntimeError(f"{out_mp4}: expected {width}x{height}, got {vs['width']}x{vs['height']}")
    return {
        "clip": str(out_mp4.relative_to(REPO_ROOT).as_posix()),
        "width": int(vs["width"]),
        "height": int(vs["height"]),
        "nb_frames": vs.get("nb_frames"),
        "render_s": elapsed,
        "quality": quality,
        "workers": workers,
        "gpu_flags": gpu_flags,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quality", default="looks", choices=["draft", "looks", "delivery"])
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()

    _sync_core_files()
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    try:
        for style_id, comp_id, safe_name, peak_s in PRESETS:
            audit = _run_audit(comp_id)
            portrait_mp4 = CLIPS_DIR / f"{safe_name}.mp4"
            landscape_mp4 = CLIPS_DIR / f"{safe_name}_landscape.mp4"

            p_bench = _render_variant(comp_id, portrait_mp4, 1080, 1920, args.quality, args.workers)
            l_bench = _render_variant(comp_id, landscape_mp4, 1920, 1080, args.quality, args.workers)

            leaf = style_id.split("/", 1)[1]
            preview_jpg = PREVIEWS_DIR / f"{leaf}.jpg"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error", "-ss", f"{peak_s:.2f}",
                    "-i", str(portrait_mp4), "-frames:v", "1",
                    "-vf", "scale=720:1280", "-q:v", "2", str(preview_jpg),
                ],
                check=True,
            )
            results.append({
                "style_id": style_id,
                "audit_passed": audit.get("passed"),
                "material_warnings": audit.get("material_warnings", []),
                "portrait": p_bench,
                "landscape": l_bench,
                "preview": str(preview_jpg.relative_to(REPO_ROOT).as_posix()),
            })
    finally:
        # Restore default portrait index.html cleanly
        _write_root_html("s01_low_poly_world", 1080, 1920)

    bench_path = EX3D_DIR / "benchmark_report.json"
    bench_path.write_text(json.dumps({"results": results}, indent=2) + "\n", encoding="utf-8")

    # Rebuild offline 40-style gallery and enforce preview + example checks across ALL 40!
    style_registry.write_browser_html()
    val = style_registry.validate_registry(check_previews=True, check_examples=True)
    if not val["passed"]:
        print(json.dumps(val, indent=2))
        return 1

    print(json.dumps({"results": results, "registry_validation": val}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
