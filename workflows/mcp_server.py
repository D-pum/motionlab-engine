"""Local MCP server exposing the full MotionLab HyperFrames, Voice/Captions, Media, Sand3D, and Audit pipelines."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Literal

try:
    from mcp.server.mcpserver import Image, MCPServer
except ImportError:  # pragma: no cover - compatibility with mcp<2
    from mcp.server.fastmcp import FastMCP as MCPServer
    from mcp.server.fastmcp import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import style_registry
from tools.engine_router import validate_and_route
from tools.hyperframes_runtime import (
    hyperframes_cli,
    load_hw_config,
    localize_starter_gsap,
    provision_core,
    render_hyperframes,
    scaffold_motionlab_starter,
)
from tools.patch_segment import patch_segment as _patch_segment

AUDIT_PYTHON = REPO_ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
SAND3D_PYTHON = REPO_ROOT / "tools" / "sand3d" / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
SAND3D_DIR = REPO_ROOT / "workflows" / "sand3d"
TOOLS_DIR = REPO_ROOT / "tools"
TEMPLATES_DIR = REPO_ROOT / "templates"
SKILLS_DIR = REPO_ROOT / ".agents" / "skills"
PRODUCTIONS_DIR = REPO_ROOT / "productions"

mcp = MCPServer("motionlab-engine")


def _resolve_repo_path(path_str: str) -> Path:
    """Resolve a relative path against the repository root or normalize an absolute path."""
    path = Path(path_str)
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path.resolve()


def _require_executable(exe: Path, label: str) -> Path:
    if not exe.is_file():
        raise FileNotFoundError(f"{label} executable not found at {exe}")
    return exe


def _run_cmd(
    cmd: list[str],
    *,
    cwd: Path = REPO_ROOT,
    allow_nonzero: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess with stdin isolated from the MCP stdio transport."""
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 and not allow_nonzero:
        details = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"Command failed (exit {proc.returncode}): {' '.join(cmd[:3])}\n{details}"
        )
    return proc


def _run_script(
    python_exe: Path,
    script_path: Path,
    args: list[str],
    *,
    cwd: Path = REPO_ROOT,
    allow_nonzero: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run a Python script with stdin isolated from the MCP stdio transport."""
    _require_executable(python_exe, "Python")
    if not script_path.is_file():
        raise FileNotFoundError(f"Script not found: {script_path}")
    return _run_cmd([str(python_exe), str(script_path), *args], cwd=cwd, allow_nonzero=allow_nonzero)


def _run_hyperframes(
    args: list[str],
    *,
    cwd: Path = REPO_ROOT,
    allow_nonzero: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run the HyperFrames plugin CLI via Node.js."""
    cli = hyperframes_cli(load_hw_config())
    if not cli.is_file():
        raise FileNotFoundError(f"Run npm ci at {REPO_ROOT} to install HyperFrames")
    return _run_cmd(["node", str(cli), *args], cwd=cwd, allow_nonzero=allow_nonzero)


def _resolve_init_style(style: str, style_id: str) -> dict[str, Any] | None:
    """Resolve explicit style_id or style arg via style_registry while keeping legacy format strings compatible."""
    explicit = (style_id or "").strip()
    candidate = explicit or (style or "").strip()
    if not candidate:
        return None
    try:
        return style_registry.resolve_style(candidate)
    except style_registry.UnknownStyleError as exc:
        if explicit or "/" in candidate:
            raise ValueError(str(exc)) from exc
        # Legacy callers pass values like "9:16" or descriptive format tags without "/".
        return None


@mcp.tool()
def init_episode(
    slug: str,
    title: str = "",
    brief: str = "",
    style: str = "",
    style_id: str = "",
    orientation: Literal["portrait", "landscape"] = "portrait",
    voiced: bool = True,
    include_sound: bool = True,
    include_3d: bool | None = None,
) -> dict[str, Any]:
    """Scaffold productions/<slug>/ via HyperFrames init and provision MotionLab's 4-lane starter."""
    if not slug or not re.fullmatch(r"[A-Za-z0-9._-]+", slug) or slug in {".", ".."}:
        raise ValueError(
            "slug must be a single directory name containing only letters, digits, '.', '_' or '-'."
        )

    resolved_style = _resolve_init_style(style, style_id)

    episode_dir = PRODUCTIONS_DIR / slug
    if episode_dir.exists():
        raise FileExistsError(f"Episode directory already exists: {episode_dir}")

    proc = _run_hyperframes(
        ["init", str(episode_dir), "--skip-skills", "--non-interactive", "--resolution", orientation],
        cwd=REPO_ROOT,
    )

    width, height = (1920, 1080) if orientation == "landscape" else (1080, 1920)
    plan_template = TEMPLATES_DIR / "production-plan.json"
    plan_path = episode_dir / "production-plan.json"
    if plan_template.is_file():
        plan = json.loads(plan_template.read_text(encoding="utf-8"))
        plan["output"].update(width=width, height=height)
        if title:
            plan["title"] = title
        if brief:
            plan["brief"] = brief
        if style:
            plan["format"] = style
        elif resolved_style:
            plan["format"] = resolved_style["id"]
        if resolved_style:
            plan["style_id"] = resolved_style["id"]
            plan["style_version"] = resolved_style["version"]
            plan["style_recipe"] = resolved_style["recipe_location"]
        if not voiced:
            plan["narration"] = {"enabled": False, "cues": []}
        plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

    effective_3d = (
        bool(include_3d)
        if include_3d is not None
        else bool(resolved_style and resolved_style.get("default_tier") == "tier2a")
    )

    starter = scaffold_motionlab_starter(
        episode_dir,
        title=title,
        width=width,
        height=height,
        fps=30,
        duration_s=5.0,
        voiced=voiced,
        include_sound=include_sound,
        include_3d=effective_3d,
        overwrite_index=True,
    )

    return {
        "slug": slug,
        "episode_dir": str(episode_dir),
        "plan_path": str(plan_path) if plan_path.is_file() else None,
        "index_path": starter["index_path"],
        "scene_path": starter["scene_path"],
        "sound_path": starter["sound_path"],
        "include_3d": effective_3d,
        "resolved_style": (
            {
                "id": resolved_style["id"],
                "display_name": resolved_style["display_name"],
                "version": resolved_style["version"],
                "default_tier": resolved_style["default_tier"],
                "recipe_location": resolved_style["recipe_location"],
                "preview_path": resolved_style["preview_path"],
            }
            if resolved_style
            else None
        ),
        "removed_docs": starter["removed_docs"],
        "stdout": proc.stdout.strip(),
    }


@mcp.tool()
def generate_voice_and_captions(
    production_dir: str,
    provider: Literal["chatterbox", "elevenlabs"] = "chatterbox",
    variant: Literal["base", "turbo"] = "base",
    ref_wav: str | None = None,
    exaggeration: float = 0.65,
    cfg_weight: float = 0.35,
    lead_s: float = 0.20,
    broadcast_eq: bool = True,
    voice: str | None = None,
    speed: float | None = None,
    normalize_display: bool = True,
    display_map_path: str | None = None,
    skip_voice: bool = False,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate narration and captions. Chatterbox (Base default, CUDA + Whisper alignment) is default; ElevenLabs is explicit opt-in."""
    prod = _resolve_repo_path(production_dir)
    if not prod.is_dir():
        raise FileNotFoundError(f"Production directory not found: {prod}")
    if provider not in {"chatterbox", "elevenlabs"}:
        raise ValueError(f"Unsupported provider {provider!r}; expected 'chatterbox' or 'elevenlabs'.")

    voice_stdout = ""
    if not skip_voice:
        if provider == "chatterbox":
            if voice is not None or speed is not None:
                raise ValueError(
                    "Chatterbox uses variant ('base'/'turbo'), optional approved ref_wav, "
                    "exaggeration, and cfg_weight instead of voice or speaking-speed controls."
                )
            voice_args = [
                str(prod),
                "--provider",
                "chatterbox",
                "--variant",
                variant,
                "--exaggeration",
                str(exaggeration),
                "--cfg-weight",
                str(cfg_weight),
                "--lead-s",
                str(lead_s),
                "--broadcast-eq" if broadcast_eq else "--no-broadcast-eq",
            ]
            if ref_wav is not None:
                voice_args.extend(["--ref-wav", str(_resolve_repo_path(ref_wav))])
        else:
            voice_args = [str(prod), "--provider", "elevenlabs", "--lead-s", str(lead_s)]
            if voice is not None:
                voice_args.extend(["--voice", voice])
            if speed is not None:
                voice_args.extend(["--speed", str(speed)])
        if overwrite:
            voice_args.append("--overwrite")
        v_proc = _run_script(
            AUDIT_PYTHON,
            TOOLS_DIR / "make_voice.py",
            voice_args,
        )
        voice_stdout = v_proc.stdout.strip()

    words_path = prod / "words.json"
    captions_stdout = ""
    if not skip_voice and provider == "chatterbox":
        if not words_path.is_file():
            raise RuntimeError(f"Chatterbox finished without generating aligned word timings: {words_path}")
    elif overwrite or not words_path.is_file():
        cap_proc = _run_script(
            AUDIT_PYTHON,
            TOOLS_DIR / "make_captions.py",
            [str(prod)],
        )
        captions_stdout = cap_proc.stdout.strip()

    html_args = [str(prod)]
    if normalize_display:
        html_args.append("--normalize-display")
    if display_map_path:
        html_args.extend(["--display-map", str(_resolve_repo_path(display_map_path))])
    html_proc = _run_script(
        AUDIT_PYTHON,
        SKILLS_DIR / "motionlab-hyperframes" / "scripts" / "build_captions_html.py",
        html_args,
    )

    timings_path = prod / "voice_timings.json"
    timings = json.loads(timings_path.read_text(encoding="utf-8")) if timings_path.is_file() else None
    words_count = len(json.loads(words_path.read_text(encoding="utf-8"))) if words_path.is_file() else 0

    return {
        "production_dir": str(prod),
        "provider": timings.get("provider", provider) if timings else ("external" if skip_voice else provider),
        "voice_wav": str(prod / "voice.wav") if (prod / "voice.wav").is_file() else None,
        "timings": timings,
        "words_count": words_count,
        "captions_html": str(prod / "compositions" / "captions.html"),
        "voice_stdout": voice_stdout,
        "captions_stdout": captions_stdout,
        "html_stdout": html_proc.stdout.strip(),
    }


@mcp.tool()
def resize_media(
    target_path: str,
    max_edge: int = 1600,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Resize external photos under target_path to <= max_edge px using ffmpeg/ffprobe."""
    target = _resolve_repo_path(target_path)
    args = [str(target), "--max-edge", str(max_edge)]
    if dry_run:
        args.append("--dry-run")
    proc = _run_script(
        AUDIT_PYTHON,
        SKILLS_DIR / "motionlab-research-media" / "scripts" / "resize_media.py",
        args,
    )
    return {
        "target_path": str(target),
        "max_edge": max_edge,
        "dry_run": dry_run,
        "output": proc.stdout.strip(),
    }


@mcp.tool()
def build_3d_asset(
    script_path: str,
    embed_for_file_stage: bool = False,
) -> dict[str, Any]:
    """Run a Sand3D/Blender script via tools/sand3d/.venv and optionally embed its GLB as .glb.js."""
    script = _resolve_repo_path(script_path)
    build_proc = _run_script(SAND3D_PYTHON, script, [])

    glb_path = script.with_suffix(".glb")
    if not glb_path.is_file():
        candidates = sorted(
            script.parent.glob("*.glb"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        glb_path = candidates[0] if candidates else glb_path

    embedded_js_path: str | None = None
    embed_stdout = ""
    if embed_for_file_stage:
        if not glb_path.is_file():
            raise FileNotFoundError(
                f"Sand3D builder succeeded but no .glb was found next to {script}"
            )
        embed_proc = _run_script(
            AUDIT_PYTHON,
            SAND3D_DIR / "embed_glb.py",
            [str(glb_path)],
        )
        embed_stdout = embed_proc.stdout.strip()
        js_candidate = glb_path.with_suffix(".glb.js")
        embedded_js_path = str(js_candidate) if js_candidate.is_file() else embed_stdout

    return {
        "script_path": str(script),
        "glb_path": str(glb_path) if glb_path.is_file() else None,
        "embedded_js_path": embedded_js_path,
        "stdout": build_proc.stdout.strip(),
        "stderr": build_proc.stderr.strip(),
        "embed_stdout": embed_stdout,
    }


@mcp.tool()
def audit_3d_scene(
    scene_path: str,
    both_viewports: bool = False,
    serve: bool = True,
    software: bool = False,
    duration: float | None = None,
) -> dict[str, Any]:
    """Spatially audit a Three.js composition and return its scene-specific JSON report; pass explicit duration on undated drafts/scaffolds."""
    scene = _resolve_repo_path(scene_path)
    if not scene.is_file():
        raise FileNotFoundError(f"Scene not found: {scene}")

    out_path = scene.parent / f"audit_3d_{scene.stem}.json"
    pre_mtime = out_path.stat().st_mtime_ns if out_path.is_file() else None

    args = [str(scene), "--output", str(out_path)]
    if both_viewports:
        args.append("--both")
    if not serve:
        args.append("--no-serve")
    if software:
        args.append("--software")
    if duration is not None:
        args.extend(["--duration", str(duration)])

    proc = _run_script(
        AUDIT_PYTHON,
        AUDITS_DIR / "audit_3d_scene.py",
        args,
        allow_nonzero=True,
    )

    updated = out_path.is_file() and (
        pre_mtime is None or out_path.stat().st_mtime_ns != pre_mtime
    )
    if not updated:
        details = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"audit_3d_scene.py failed (exit {proc.returncode}) without writing {out_path}:\n{details}"
        )

    report: dict[str, Any] = json.loads(out_path.read_text(encoding="utf-8"))
    report["report_path"] = str(out_path)
    report["returncode"] = proc.returncode
    return report


@mcp.tool()
def audit_audio(
    audio_path: str,
    mode: Literal["bed", "voice_mix"] = "bed",
) -> dict[str, Any]:
    """Run workflows/audits/audit_audio.py ('bed' or 'voice_mix') and return the parsed JSON report."""
    audio = _resolve_repo_path(audio_path)
    if not audio.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio}")

    out_name = "bed-audit.json" if mode == "bed" else "voice-mix-audit.json"
    out_path = audio.parent / out_name
    pre_mtime = out_path.stat().st_mtime_ns if out_path.is_file() else None

    proc = _run_script(
        AUDIT_PYTHON,
        AUDITS_DIR / "audit_audio.py",
        [str(audio), "--mode", mode, "--json-out", str(out_path)],
        allow_nonzero=True,
    )

    updated = out_path.is_file() and (
        pre_mtime is None or out_path.stat().st_mtime_ns != pre_mtime
    )
    if not updated:
        details = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"audit_audio.py failed (exit {proc.returncode}) without writing {out_path}:\n{details}"
        )

    report: dict[str, Any] = json.loads(out_path.read_text(encoding="utf-8"))
    report["report_path"] = str(out_path)
    report["returncode"] = proc.returncode
    return report


@mcp.tool()
def hyperframes_check(
    production_dir: str,
    run_lint: bool = True,
) -> dict[str, Any]:
    """Validate renderer routing, then run static determinism, HyperFrames lint and runtime checks."""
    prod = _resolve_repo_path(production_dir)
    if not prod.is_dir():
        raise FileNotFoundError(f"Production directory not found: {prod}")

    routing = validate_and_route(prod, provision_core=False) if (prod / "production-plan.json").is_file() else None

    det_proc = _run_script(
        AUDIT_PYTHON,
        TOOLS_DIR / "determinism_check.py",
        [str(prod), "--skip-hf-check"],
        allow_nonzero=True,
    )
    try:
        det_result = json.loads(det_proc.stdout)
    except json.JSONDecodeError:
        det_result = {"passed": det_proc.returncode == 0, "raw": det_proc.stdout.strip()}

    lint_result: Any = None
    lint_code = 0
    if run_lint:
        l_proc = _run_hyperframes(["lint", "--json"], cwd=prod, allow_nonzero=True)
        lint_code = l_proc.returncode
        try:
            lint_result = json.loads(l_proc.stdout)
        except json.JSONDecodeError:
            lint_result = (l_proc.stdout or l_proc.stderr).strip()

    c_proc = _run_hyperframes(["check", "--json"], cwd=prod, allow_nonzero=True)
    try:
        check_result = json.loads(c_proc.stdout)
    except json.JSONDecodeError:
        check_result = (c_proc.stdout or c_proc.stderr).strip()

    det_ok = bool(det_result.get("passed", det_proc.returncode == 0)) if isinstance(det_result, dict) else det_proc.returncode == 0
    return {
        "production_dir": str(prod),
        "routing": routing,
        "determinism": det_result,
        "lint_returncode": lint_code,
        "lint": lint_result,
        "check_returncode": c_proc.returncode,
        "check": check_result,
        "passed": (routing is None or routing["passed"]) and det_ok and lint_code == 0 and c_proc.returncode == 0,
    }


@mcp.tool()
def hyperframes_snapshot(
    production_dir: str,
    at: str = "1,5,10",
    composition: str | None = None,
) -> list[dict[str, Any] | Image]:
    """Capture HyperFrames PNG snapshots at --at timestamps and return metadata + PNG Images."""
    prod = _resolve_repo_path(production_dir)
    if not prod.is_dir():
        raise FileNotFoundError(f"Production directory not found: {prod}")

    out_dir = prod / ".hyperframes" / "artifacts" / "mcp-snapshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old_png in out_dir.glob("*.png"):
        old_png.unlink()

    args = ["snapshot", "--at", at, "--output", str(out_dir)]
    if composition:
        args.extend(["--composition", composition])

    proc = _run_hyperframes(args, cwd=prod, allow_nonzero=True)
    pngs = sorted(out_dir.glob("*.png"))
    summary: dict[str, Any] = {
        "production_dir": str(prod),
        "output_dir": str(out_dir),
        "returncode": proc.returncode,
        "files": [str(p) for p in pngs],
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
    result: list[dict[str, Any] | Image] = [summary]
    for p in pngs:
        result.append(Image(path=p))
    return result


@mcp.tool()
def hyperframes_render(
    production_dir: str,
    output_name: str = "master.mp4",
    quality: Literal["draft", "looks", "delivery"] = "delivery",
    gpu: bool | None = None,
    browser_gpu: bool | None = None,
    timeout_s: float | None = None,
    start_sec: float | None = None,
    end_sec: float | None = None,
) -> dict[str, Any]:
    """Render a HyperFrames MP4 with hardware fallback, optional time window, and render metrics."""
    prod = _resolve_repo_path(production_dir)
    if not prod.is_dir():
        raise FileNotFoundError(f"Production directory not found: {prod}")
    out_path = prod / output_name
    result = render_hyperframes(prod, out_path, quality=quality, gpu=gpu, browser_gpu=browser_gpu,
                                timeout_s=timeout_s, start_sec=start_sec, end_sec=end_sec)
    return {"production_dir": str(prod), "output_path": str(out_path),
            "exists": out_path.is_file(), "size_bytes": out_path.stat().st_size, **result}


@mcp.tool()
def patch_segment(
    production_dir: str,
    start_sec: float,
    end_sec: float,
    quality: Literal["draft", "looks", "delivery"] = "delivery",
    gpu: bool | None = None,
    browser_gpu: bool | None = None,
    master_name: str = "master.mp4",
    timeout_s: float | None = None,
) -> dict[str, Any]:
    """Re-render the affected keyframe-aligned window and splice it into the existing master."""
    return _patch_segment(_resolve_repo_path(production_dir), start_s=start_sec, end_s=end_sec,
                          quality=quality, gpu=gpu, browser_gpu=browser_gpu,
                          master_name=master_name, timeout_s=timeout_s)


@mcp.tool()
def visual_preflight(
    target_path: str,
    mode: Literal["html", "blender"] = "html",
    duration: float = 5.0,
) -> list[dict[str, Any] | Image]:
    """Capture three 540x960 review frames with a separate report and strip for each run."""
    target = _resolve_repo_path(target_path)
    if not target.is_file():
        raise FileNotFoundError(f"Preflight target not found: {target}")
    parent = REPO_ROOT / "tools" / "temp" / "mcp_preflight"
    parent.mkdir(parents=True, exist_ok=True)
    out_dir = Path(tempfile.mkdtemp(prefix=f"{target.stem}-{mode}-", dir=parent))
    report_path = out_dir / "preflight.json"
    flag = "--html" if mode == "html" else "--blender-script"
    proc = _run_script(
        AUDIT_PYTHON,
        TOOLS_DIR / "visual_preflight.py",
        [flag, str(target), "--duration", str(duration), "--out-dir", str(out_dir),
         "--json-out", str(report_path)],
        allow_nonzero=True,
    )
    if not report_path.is_file():
        details = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"Visual preflight failed (exit {proc.returncode}):\n{details}")
    report: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    report["report_path"] = str(report_path)
    report["returncode"] = proc.returncode
    result: list[dict[str, Any] | Image] = [report]
    if report.get("strip_path"):
        strip = Path(report["strip_path"])
        if strip.is_file() and strip.resolve().is_relative_to(out_dir.resolve()):
            result.append(Image(path=strip))
    return result


@mcp.tool()
def verify_and_preview(
    video_path: str,
    audio_mode: Literal["bed", "voice_mix", "skip"] = "voice_mix",
    voice_path: str | None = None,
    samples: int = 8,
    visual_video: str | None = None,
    expected_width: int | None = None,
    expected_height: int | None = None,
    expected_fps: float | None = None,
    expected_duration: float | None = None,
) -> list[dict[str, Any] | Image]:
    """Run workflows/audits/verify_export.py with --sheet-out and return QC JSON + contact sheet."""
    video = _resolve_repo_path(video_path)
    if not video.is_file():
        raise FileNotFoundError(f"Video not found: {video}")

    sheet_path = video.with_name(f"{video.stem}_sheet.jpg")
    json_path = video.with_name(f"{video.stem}_qc.json")
    decode_log_path = video.with_name(f"{video.stem}_decode.log")

    pre_mtime = json_path.stat().st_mtime_ns if json_path.is_file() else None
    pre_sheet_mtime = sheet_path.stat().st_mtime_ns if sheet_path.is_file() else None

    args = [
        str(video),
        "--audio-mode",
        audio_mode,
        "--samples",
        str(samples),
        "--sheet-out",
        str(sheet_path),
        "--json-out",
        str(json_path),
        "--decode-log",
        str(decode_log_path),
    ]
    if voice_path is not None:
        voice = _resolve_repo_path(voice_path)
        args.extend(["--voice", str(voice)])
    if visual_video is not None:
        vis = _resolve_repo_path(visual_video)
        args.extend(["--visual-video", str(vis)])
    if expected_width is not None:
        args.extend(["--width", str(int(expected_width))])
    if expected_height is not None:
        args.extend(["--height", str(int(expected_height))])
    if expected_fps is not None:
        args.extend(["--fps", str(float(expected_fps))])
    if expected_duration is not None:
        args.extend(["--duration", str(float(expected_duration))])

    proc = _run_script(
        AUDIT_PYTHON,
        AUDITS_DIR / "verify_export.py",
        args,
        allow_nonzero=True,
    )

    updated = json_path.is_file() and (
        pre_mtime is None or json_path.stat().st_mtime_ns != pre_mtime
    )
    if not updated:
        details = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"verify_export.py failed (exit {proc.returncode}) without writing {json_path}:\n{details}"
        )

    report: dict[str, Any] = json.loads(json_path.read_text(encoding="utf-8"))
    report["qc_json_path"] = str(json_path)
    report["decode_log_path"] = str(decode_log_path)
    report["returncode"] = proc.returncode

    result: list[dict[str, Any] | Image] = [report]
    sheet_updated = sheet_path.is_file() and (
        pre_sheet_mtime is None or sheet_path.stat().st_mtime_ns != pre_sheet_mtime
    )
    if sheet_updated:
        result.append(Image(path=sheet_path))

    return result


@mcp.tool()
def export_publish_bundle(
    episode_dir: str,
    title: str = "",
    thumb_time: float | None = None,
    platform: Literal["ig", "yt", "both"] = "ig",
    check_ig_safe: bool = True,
    strict: bool = True,
    clean_mp4: bool = False,
    srt: bool = False,
    cover: bool = False,
    post_copy: bool = False,
    master_bundle: bool = False,
) -> dict[str, Any]:
    """Export upload-ready publish bundles or opt-in deliverables (clean MP4, SRT, cover, post copy) with QA."""
    ep = _resolve_repo_path(episode_dir)
    if not ep.is_dir():
        raise FileNotFoundError(f"Episode directory not found: {ep}")

    args = ["--episode", str(ep), "--platform", platform]
    if title.strip():
        args.extend(["--title", title.strip()])
    if thumb_time is not None:
        args.extend(["--thumb-time", str(thumb_time)])
    if check_ig_safe:
        args.append("--check-ig-safe")
    if clean_mp4:
        args.append("--clean-mp4")
    if srt:
        args.append("--srt")
    if cover:
        args.append("--cover")
    if post_copy:
        args.append("--post-copy")
    if master_bundle:
        args.append("--master-bundle")
    if strict:
        args.append("--strict")

    proc = _run_script(
        AUDIT_PYTHON,
        TOOLS_DIR / "publish_bundle.py",
        args,
        allow_nonzero=True,
    )
    try:
        report: dict[str, Any] = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        details = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"publish_bundle.py returned invalid JSON (exit {proc.returncode}): {details}"
        ) from exc

    report["returncode"] = proc.returncode
    if not isinstance(report.get("output_files"), dict):
        qa = report.get("qa", {})
        files = qa.get("files", {})
        report["output_files"] = {
            "mp4": files.get("mp4", {}).get("path"),
            "png": files.get("png", {}).get("path"),
            "txt": files.get("txt", {}).get("path"),
        }
    return report


if __name__ == "__main__":
    mcp.run()
