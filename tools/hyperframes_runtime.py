"""Shared HyperFrames provisioning and render execution for MotionLab."""
from __future__ import annotations

import filecmp
import html
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_DIR = REPO_ROOT / "core"
DEFAULT_CLI = Path("node_modules/hyperframes/bin/hyperframes.mjs")
CORE_MODULES = (
    "aeMotion.js", "cameraRig.js", "cinemaPhysics.js", "studioStage.js",
    "kineticType.js", "visualRefinement.js", "storytelling3d.js",
    "glslFinish.js", "editorialLayouts.js", "poissonPlacement.js",
    "stylePrimitives.js", "designSystem.css",
    "presets3d/index.js", "presets3d/mount3d.js", "presets3d/lowPolyWorld.js", "presets3d/dataCity.js", "presets3d/particleMorph.js",
)


def load_hw_config() -> dict[str, Any]:
    path = CORE_DIR / "hwConfig.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def hyperframes_cli(hw: dict[str, Any]) -> Path:
    return REPO_ROOT / Path(hw.get("hyperframes", {}).get("cli_path") or DEFAULT_CLI)


def provision_core(production_dir: Path) -> list[str]:
    """Copy canonical modules and browser-native Three.js files into a self-contained episode."""
    subprocess.run(["node", str(CORE_DIR / "sync-three.mjs")], cwd=REPO_ROOT,
                   stdin=subprocess.DEVNULL, capture_output=True, check=True)
    dest = production_dir / "core"
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    for name in CORE_MODULES:
        target = dest / name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(CORE_DIR / name, target)
            copied.append(str(target))
    vendor = dest / "vendor" / "three"
    source_vendor = CORE_DIR / "vendor" / "three"
    if not vendor.exists():
        shutil.copytree(source_vendor, vendor)
        copied.append(str(vendor))
    else:
        # Preserve frozen episode runtimes. Supplement a partial copy only when
        # its existing Three.js build matches the canonical installed version.
        build_files = ("build/three.module.js", "build/three.core.js")
        same_build = all(
            not (vendor / name).exists()
            or filecmp.cmp(source_vendor / name, vendor / name, shallow=False)
            for name in build_files
        )
        if same_build:
            for source in sorted(source_vendor.rglob("*")):
                if not source.is_file():
                    continue
                target = vendor / source.relative_to(source_vendor)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
                    copied.append(str(target))
    return copied


def localize_starter_gsap(production_dir: Path) -> None:
    """Use the exact GSAP already bundled by the pinned HyperFrames starter."""
    index = production_dir / "index.html"
    html_text = index.read_text(encoding="utf-8")
    match = re.search(r"https://cdn\.jsdelivr\.net/npm/(gsap@[0-9.]+)/dist/gsap\.min\.js", html_text)
    if match is None:
        return
    source = REPO_ROOT / "node_modules" / "hyperframes" / "dist" / "vendor" / "npm" / match[1] / "dist" / "gsap.min.js"
    if not source.is_file():
        raise FileNotFoundError(f"Pinned HyperFrames GSAP asset is missing: {source}")
    target = production_dir / "assets" / "gsap.min.js"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copy2(source, target)
    index.write_text(html_text.replace(match[0], "./assets/gsap.min.js"), encoding="utf-8")


def ensure_local_gsap(production_dir: Path) -> Path:
    """Ensure assets/gsap.min.js is provisioned from HyperFrames' pinned GSAP package."""
    localize_starter_gsap(production_dir)
    target = production_dir / "assets" / "gsap.min.js"
    if target.is_file():
        return target
    candidates = sorted((REPO_ROOT / "node_modules" / "hyperframes" / "dist" / "vendor" / "npm").glob("gsap@*/dist/gsap.min.js"))
    if not candidates:
        raise FileNotFoundError("Pinned HyperFrames GSAP asset not found under node_modules/hyperframes/dist/vendor/npm.")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(candidates[-1], target)
    return target


def _matches_upstream_shared_doc(doc: Path, name: str) -> bool:
    """Return True only when ``doc`` matches HyperFrames' upstream ``_shared`` copy."""
    upstream = REPO_ROOT / "node_modules" / "hyperframes" / "dist" / "templates" / "_shared" / name
    if upstream.is_file():
        return doc.read_bytes().replace(b"\r\n", b"\n") == upstream.read_bytes().replace(b"\r\n", b"\n")
    text = doc.read_text(encoding="utf-8", errors="ignore")
    return "https://hyperframes.heygen.com" in text and "npx hyperframes" in text


def remove_inherited_agent_docs(production_dir: Path) -> list[str]:
    """Remove only inherited upstream HyperFrames AGENTS.md / CLAUDE.md copies, preserving authored episode docs."""
    removed: list[str] = []
    for name in ("AGENTS.md", "CLAUDE.md"):
        doc = production_dir / name
        if doc.is_file() and _matches_upstream_shared_doc(doc, name):
            doc.unlink()
            removed.append(name)
    return removed


def _render_starter_template(template_name: str, replacements: dict[str, str]) -> str:
    template_path = REPO_ROOT / "templates" / template_name
    text = template_path.read_text(encoding="utf-8")
    for key, value in replacements.items():
        text = text.replace(key, value)
    return text


def scaffold_motionlab_starter(
    production_dir: Path,
    *,
    title: str = "",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    duration_s: float = 5.0,
    voiced: bool = True,
    include_sound: bool = True,
    include_3d: bool = False,
    overwrite_index: bool = False,
) -> dict[str, Any]:
    """Provision local core/GSAP, remove inherited upstream docs, and emit a neutral 4-lane starter."""
    provision_core(production_dir)
    ensure_local_gsap(production_dir)
    removed_docs = remove_inherited_agent_docs(production_dir)

    dur_str = f"{duration_s:g}"
    replacements = {
        "__HTML_TITLE__": html.escape(title.strip() or "MotionLab Episode"),
        "__WIDTH__": str(width),
        "__HEIGHT__": str(height),
        "__FPS__": str(fps),
        "__DURATION__": dur_str,
        "__AUDIO_TARGET__": "mix.wav" if voiced else "sfx_mix.wav",
        "__CAPTIONS_NOTE__": (
            "Optional Stickman captions (uncomment after build_captions_html.py creates compositions/captions.html)"
            if voiced
            else "Captions lane unused in unvoiced mode (uncomment only if adding captions.html)"
        ),
        "__AUDIO_NOTE__": (
            "Optional audited LUFS-locked mix (uncomment after sound.py creates mix.wav)"
            if voiced
            else "Optional unvoiced bed (uncomment after sound.py creates sfx_mix.wav)"
        ),
    }

    index_path = production_dir / "index.html"
    if overwrite_index or not index_path.exists():
        index_path.write_text(_render_starter_template("starter_index.html", replacements), encoding="utf-8")

    scene_path = production_dir / "compositions" / "s01_scene.html"
    scene_path.parent.mkdir(parents=True, exist_ok=True)
    if not scene_path.exists():
        scene_template = "starter_scene_3d.html" if include_3d else "starter_scene_2d.html"
        scene_path.write_text(_render_starter_template(scene_template, replacements), encoding="utf-8")

    sound_path = production_dir / "sound.py"
    if include_sound and not sound_path.exists():
        sound_path.write_text(_render_starter_template("starter_sound.py", replacements), encoding="utf-8")

    return {
        "index_path": str(index_path),
        "scene_path": str(scene_path),
        "sound_path": str(sound_path) if sound_path.is_file() else None,
        "removed_docs": removed_docs,
        "include_3d": include_3d,
        "voiced": voiced,
    }


def _nvenc_available() -> bool:
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
             "color=size=320x240:rate=30", "-frames:v", "1", "-c:v", "h264_nvenc", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=15,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _video_probe(path: Path) -> dict[str, Any]:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(path)],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(result.stdout)["streams"][0]


def _persist_metrics(path: Path, metrics: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temp_path = Path(handle.name)
        json.dump(metrics, handle, indent=2)
        handle.write("\n")
    os.replace(temp_path, path)


def render_hyperframes(
    production_dir: Path, output_path: Path, *, quality: str = "delivery",
    gpu: bool | None = None, browser_gpu: bool | None = None,
    timeout_s: float | None = None, start_sec: float | None = None, end_sec: float | None = None,
    fps: str = "30", keyframe_interval: float | None = None, metrics_path: Path | None = None,
    composition: str | None = None,
) -> dict[str, Any]:
    hw = load_hw_config()
    enc = hw.get("encoder", {})
    chromium = hw.get("chromium", {})
    cli = hyperframes_cli(hw)
    if not cli.is_file():
        raise FileNotFoundError(f"Run npm ci at {REPO_ROOT} to install HyperFrames")
    timeout_s = float(timeout_s if timeout_s is not None else hw.get("hyperframes", {}).get("render_timeout_s", 600))
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError("render timeout must be positive and finite")
    gpu_requested = bool(enc.get("hyperframes_gpu", False) if gpu is None else gpu)
    browser_gpu = bool(chromium.get("browser_gpu", False) if browser_gpu is None else browser_gpu)
    nvenc_configured = enc.get("video_codec") == "h264_nvenc"
    use_gpu = gpu_requested and (not nvenc_configured or _nvenc_available())
    metrics_path = metrics_path or production_dir / ".hyperframes" / "render-metrics.json"
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    metrics = {"outputPath": str(output_path), "renderSeconds": 0, "effectiveFps": None,
               "encoder": None, "gpuBackend": None, "gpuRequested": gpu_requested,
               "fallback": "NVENC unavailable" if gpu_requested and not use_gpu else None,
               "success": False, "attempts": [], "quality": quality, "fps": fps,
               "workers": int(chromium.get("workers", 2)), "composition": composition,
               "browserGpuRequested": browser_gpu}
    started = time.perf_counter()
    try:
        # Keep debug frames outside the project. Render to the requested path so
        # HyperFrames registers the real output in its project history.
        scratch_parent = production_dir.parent if output_path.is_relative_to(production_dir) else output_path.parent
        with tempfile.TemporaryDirectory(prefix="ml_render_", dir=scratch_parent) as tmp:
            work = Path(tmp)
            candidate = output_path
            backup = work / "previous.mp4"
            if candidate.is_file():
                os.replace(candidate, backup)
            try:
                env = {**os.environ, "PRODUCER_RENDERS_DIR": str(work / "renders")}
                args = ["node", str(cli), "render", "--quality", quality, "--fps", fps,
                        "--workers", str(chromium.get("workers", 2)), "--keyframe-interval",
                        str(keyframe_interval if keyframe_interval is not None else enc.get("keyframe_interval_s", 2)),
                        "--browser-gpu" if browser_gpu else "--no-browser-gpu", "--debug", "-o", str(candidate)]
                if composition is not None:
                    args.extend(["--composition", composition])
                for flag, value in (("--start", start_sec), ("--end", end_sec)):
                    if value is not None:
                        args.extend([flag, str(value)])
                for attempt_gpu in ([True, False] if use_gpu else [False]):
                    cmd = args + (["--gpu"] if attempt_gpu else [])
                    attempt_started = time.perf_counter()
                    proc = subprocess.run(cmd, cwd=production_dir, env=env, stdin=subprocess.DEVNULL,
                                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                                          timeout=timeout_s)
                    metrics["attempts"].append({"gpu": attempt_gpu, "returncode": proc.returncode,
                                                "seconds": round(time.perf_counter() - attempt_started, 3)})
                    if proc.returncode == 0 and candidate.is_file():
                        break
                    details = f"{proc.stderr}\n{proc.stdout}"
                    # A capture, setup, or permission failure will not improve with a different encoder.
                    code = re.search(r'@hf-diagnostic[^\n]+"code"\s*:\s*"([^"\n]+)"', details)
                    encoder_failure = code and code.group(1) in {"ENCODER_EXITED", "ENCODER_INTERRUPTED", "H264_ENCODER_UNAVAILABLE", "SEGMENT_ENCODER_SPAWN"}
                    if not code or code.group(1) == "RENDER_FAILED":
                        encoder_failure = bool(re.search(r"(?:nvenc|encoder|encoding).*(?:fail|error)|(?:fail|error).*(?:nvenc|encoder|encoding)", details, re.IGNORECASE))
                    if not attempt_gpu or not encoder_failure:
                        raise RuntimeError(f"HyperFrames render failed (exit {proc.returncode}):\n{details}")
                    metrics["fallback"] = "GPU render failed; retried with libx264"
                    metrics["gpuFailure"] = (proc.stderr or proc.stdout)[-4000:]
                    candidate.unlink(missing_ok=True)
                reports = sorted((work / ".debug").glob("*/perf-summary.json"), key=lambda p: p.stat().st_mtime)
                perf = json.loads(reports[-1].read_text(encoding="utf-8")) if reports else {}
                stream = _video_probe(candidate)
                tag = stream.get("tags", {}).get("encoder", "")
                reported_encoder = perf.get("encoder")
                if isinstance(reported_encoder, dict):
                    reported_encoder = reported_encoder.get("codec")
                encoder = next((name for name in ("h264_nvenc", "libx264", "h264_amf", "h264_qsv") if name in tag), reported_encoder)
                capture = perf.get("observability", {}).get("capture", {}) or {}
                draw = perf.get("drawElement", {}) or {}
                metrics["encoder"] = encoder or ("libx264" if not attempt_gpu else "unknown")
                probe = re.search(r'browserGpuMode probe.*?renderer="([^"\n]+)"', proc.stderr)
                metrics["gpuBackend"] = (probe.group(1) if probe else None) or draw.get("gpuRenderer") or capture.get("deGpuRenderer") or capture.get("browserGpuMode") or "unknown"
                metrics["browserGpuMode"] = capture.get("browserGpuMode")
                metrics["producerSeconds"] = perf["totalElapsedMs"] / 1000 if "totalElapsedMs" in perf else None
                if attempt_gpu and metrics["encoder"] == "libx264":
                    metrics["fallback"] = "HyperFrames fell back to libx264"
                metrics["frames"] = int(stream.get("nb_frames") or perf.get("totalFrames") or 0)
                metrics["renderSeconds"] = round(time.perf_counter() - started, 3)
                metrics["effectiveFps"] = round(metrics["frames"] / metrics["renderSeconds"], 3)
                metrics["success"] = True
                return {"metrics": metrics, "metrics_path": str(metrics_path), "stdout": proc.stdout.strip(),
                        "stderr": proc.stderr.strip(), "stream": stream}
            finally:
                if not metrics["success"]:
                    candidate.unlink(missing_ok=True)
                    if backup.is_file():
                        os.replace(backup, candidate)
    except Exception as exc:
        metrics["error"] = str(exc)
        raise
    finally:
        if not metrics["success"]:
            metrics["renderSeconds"] = round(time.perf_counter() - started, 3)
        _persist_metrics(metrics_path, metrics)
