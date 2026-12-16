"""Headless Tier 2B BLENDER_EEVEE hero clip renderer with global studio_rig.blend cache, 3-frame preflight, and budget step-down."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
HW_CONFIG_PATH = REPO_ROOT / "core" / "hwConfig.json"
STUDIO_RIG_CACHE = REPO_ROOT / "tools" / "cache" / "blender" / "studio_rig.blend"
SAND3D_PYTHON = REPO_ROOT / "tools" / "sand3d" / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def _ensure_bpy_interpreter() -> None:
    try:
        import bpy  # noqa: F401
    except ImportError:
        if SAND3D_PYTHON.is_file() and Path(sys.executable).resolve() != SAND3D_PYTHON.resolve():
            proc = subprocess.run([str(SAND3D_PYTHON), __file__, *sys.argv[1:]])
            raise SystemExit(proc.returncode)
        raise


def load_hw_config() -> dict[str, Any]:
    if HW_CONFIG_PATH.is_file():
        return json.loads(HW_CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "encoder": {
            "video_codec": "libx264",
            "ffmpeg_video_args": ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p"],
            "keyframe_interval_s": 2,
        },
        "blender_eevee": {
            "engine": "BLENDER_EEVEE",
            "taa_render_samples": 24,
            "volumetric_tile_size": "8",
            "volumetric_samples": 32,
            "use_volumetric_shadows": True,
            "volumetric_shadow_samples": 16,
            "shadow_resolution_scale": 0.75,
            "use_motion_blur": True,
            "motion_blur_shutter": 0.5,
        },
        "budgets": {
            "render_ceiling_s_per_15s_3d_beat": 45.0,
            "delivery_resolution": [1080, 1920],
            "preflight_resolution": [540, 960],
            "fps": 30,
        },
    }


def configure_eevee_from_hw(
    scene: Any,
    hw: dict[str, Any],
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    use_cycles: bool = False,
    preflight: bool = False,
    transparent: bool = False,
) -> dict[str, Any]:
    eevee_cfg = hw.get("blender_eevee", {})
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.render.image_settings.compression = 0

    if use_cycles:
        scene.render.engine = "CYCLES"
        if hasattr(scene, "cycles"):
            scene.cycles.samples = 16 if preflight else 32
            scene.cycles.use_denoising = True
        return {"engine": "CYCLES", "preflight": preflight}

    scene.render.engine = "BLENDER_EEVEE"
    e = scene.eevee
    taa = 8 if preflight else int(eevee_cfg.get("taa_render_samples", 24))
    vol_samples = 16 if preflight else int(eevee_cfg.get("volumetric_samples", 32))
    vol_tile = "16" if preflight else str(eevee_cfg.get("volumetric_tile_size", "8"))
    shadow_scale = 0.5 if preflight else float(eevee_cfg.get("shadow_resolution_scale", 0.75))
    motion_blur = False if preflight else bool(eevee_cfg.get("use_motion_blur", True))

    e.taa_render_samples = taa
    e.volumetric_tile_size = vol_tile
    e.volumetric_samples = vol_samples
    e.use_volumetric_shadows = False if preflight else bool(eevee_cfg.get("use_volumetric_shadows", True))
    e.volumetric_shadow_samples = 8 if preflight else int(eevee_cfg.get("volumetric_shadow_samples", 16))
    e.shadow_resolution_scale = shadow_scale
    if hasattr(e, "use_raytracing"):
        e.use_raytracing = False
    scene.render.use_motion_blur = motion_blur
    if hasattr(scene.render, "motion_blur_shutter"):
        scene.render.motion_blur_shutter = float(eevee_cfg.get("motion_blur_shutter", 0.5))

    return {
        "engine": "BLENDER_EEVEE",
        "taa_render_samples": taa,
        "volumetric_tile_size": vol_tile,
        "volumetric_samples": vol_samples,
        "shadow_resolution_scale": shadow_scale,
        "use_motion_blur": motion_blur,
        "preflight": preflight,
    }


def build_base_studio_rig(bpy: Any, *, force_rebuild: bool = False) -> Path:
    """Create or load cached global studio_rig.blend with volumetric haze domain, practical lights, and rim light."""
    STUDIO_RIG_CACHE.parent.mkdir(parents=True, exist_ok=True)
    if STUDIO_RIG_CACHE.is_file() and not force_rebuild:
        bpy.ops.wm.open_mainfile(filepath=str(STUDIO_RIG_CACHE))
        return STUDIO_RIG_CACHE

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # World: deep atmospheric shadow
    world = bpy.data.worlds.new("MotionLabStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.008, 0.012, 0.020, 1.0)
        bg.inputs[1].default_value = 0.25

    # View transform
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.15

    # Matte studio floor (Blender Z-up: XY plane at Z=0)
    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    f_mat = bpy.data.materials.new("StudioFloorMat")
    f_mat.use_nodes = True
    f_bsdf = f_mat.node_tree.nodes.get("Principled BSDF")
    if f_bsdf:
        f_bsdf.inputs["Base Color"].default_value = (0.025, 0.032, 0.045, 1.0)
        f_bsdf.inputs["Roughness"].default_value = 0.52
        f_bsdf.inputs["Metallic"].default_value = 0.25
    floor.data.materials.append(f_mat)

    # Volumetric Haze Box (Principled Volume covering Z=0..8m, Y=-10..12m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.0, 4.0))
    vol_box = bpy.context.active_object
    vol_box.name = "VolumetricHazeDomain"
    vol_box.scale = (18.0, 22.0, 8.0)
    vol_mat = bpy.data.materials.new("VolumetricHazeMat")
    vol_mat.use_nodes = True
    v_nodes = vol_mat.node_tree.nodes
    v_links = vol_mat.node_tree.links
    v_nodes.clear()
    out_node = v_nodes.new("ShaderNodeOutputMaterial")
    p_vol = v_nodes.new("ShaderNodeVolumePrincipled")
    p_vol.inputs["Color"].default_value = (0.58, 0.72, 0.90, 1.0)
    p_vol.inputs["Density"].default_value = 0.042
    p_vol.inputs["Anisotropy"].default_value = 0.58
    v_links.new(p_vol.outputs["Volume"], out_node.inputs["Volume"])
    vol_box.data.materials.append(vol_mat)

    # Camera Target Empty (Z-up: Z=1.2m height)
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.0, 0.0, 1.2)
    scene.collection.objects.link(target)

    # Overhead practical spotlight (points -Z straight down onto hero)
    spot_data = bpy.data.lights.new("OverheadPractical", type="SPOT")
    spot_data.energy = 3200.0
    spot_data.color = (1.0, 0.86, 0.66)
    spot_data.spot_size = 0.85
    spot_data.spot_blend = 0.35
    spot_data.shadow_soft_size = 0.18
    spot_obj = bpy.data.objects.new("OverheadPractical", spot_data)
    spot_obj.location = (0.15, 0.2, 5.8)
    spot_obj.rotation_euler = (0.0, 0.0, 0.0)
    scene.collection.objects.link(spot_obj)

    # Strong cool rim light behind hero (+Y, pointing -Y toward target)
    rim_data = bpy.data.lights.new("SilhouetteRimLight", type="SPOT")
    rim_data.energy = 5200.0
    rim_data.color = (0.42, 0.74, 1.0)
    rim_data.spot_size = 0.95
    rim_data.spot_blend = 0.30
    rim_data.shadow_soft_size = 0.25
    rim_obj = bpy.data.objects.new("SilhouetteRimLight", rim_data)
    rim_obj.location = (-1.2, 5.2, 2.4)
    rim_track = rim_obj.constraints.new(type="TRACK_TO")
    rim_track.target = target
    rim_track.track_axis = "TRACK_NEGATIVE_Z"
    rim_track.up_axis = "UP_Y"
    scene.collection.objects.link(rim_obj)

    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = 32.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    cam_obj.location = (0.0, -4.5, 1.4)
    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    bpy.ops.wm.save_as_mainfile(filepath=str(STUDIO_RIG_CACHE))
    return STUDIO_RIG_CACHE


def _load_scene_module(script_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location("motionlab_eevee_scene", str(script_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load Blender scene script: {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _step_down_eevee(scene: Any, stage: int, log: list[str]) -> None:
    if scene.render.engine != "BLENDER_EEVEE":
        return
    e = scene.eevee
    if stage == 1:
        e.volumetric_samples = max(12, e.volumetric_samples // 2)
        e.volumetric_shadow_samples = 8
        e.shadow_resolution_scale = min(e.shadow_resolution_scale, 0.5)
        log.append(f"step_down_1: vol_samples={e.volumetric_samples}, shadow_scale={e.shadow_resolution_scale}")
    elif stage == 2:
        e.volumetric_tile_size = "16"
        e.taa_render_samples = min(e.taa_render_samples, 16)
        log.append(f"step_down_2: vol_tile=16, taa={e.taa_render_samples}")
    elif stage == 3:
        e.use_volumetric_shadows = False
        scene.render.use_motion_blur = False
        log.append("step_down_3: volumetric_shadows=False, motion_blur=False")
    elif stage == 4:
        scene.render.resolution_percentage = 75
        e.taa_render_samples = min(e.taa_render_samples, 12)
        log.append("step_down_4: resolution_percentage=75, taa=12")


def render_eevee_clip(
    *,
    scene_script: Path | None,
    output_path: Path,
    duration_s: float = 5.0,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    preflight: bool = False,
    preflight_dir: Path | None = None,
    preflight_frames: list[int] | None = None,
    use_cycles: bool = False,
    budget_s: float | None = None,
    transparent: bool = False,
    force_rebuild_rig: bool = False,
) -> dict[str, Any]:
    _ensure_bpy_interpreter()
    import bpy  # type: ignore

    hw = load_hw_config()
    build_base_studio_rig(bpy, force_rebuild=force_rebuild_rig)
    scene = bpy.context.scene

    total_frames = max(2, int(round(duration_s * fps)))
    scene.frame_start = 1
    scene.frame_end = total_frames

    if scene_script is not None:
        mod = _load_scene_module(scene_script.resolve())
        if hasattr(mod, "build_scene"):
            mod.build_scene(bpy, scene, duration_s=duration_s, fps=fps)
        elif hasattr(mod, "setup"):
            mod.setup(scene)

    if preflight:
        pf_w, pf_h = hw.get("budgets", {}).get("preflight_resolution", [540, 960])
        render_cfg = configure_eevee_from_hw(
            scene, hw, width=pf_w, height=pf_h, fps=fps, use_cycles=use_cycles, preflight=True, transparent=transparent
        )
        out_dir = (preflight_dir or output_path.parent / ".preflight_blender").resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        key_frames = (
            [("f%d" % int(f), max(1, min(total_frames, int(f)))) for f in preflight_frames]
            if preflight_frames
            else [
                ("start", 1),
                ("pivot", max(1, total_frames // 2)),
                ("climax", max(1, total_frames - 1)),
            ]
        )
        t0 = time.perf_counter()
        rendered_files: list[str] = []
        for idx, (label, fnum) in enumerate(key_frames):
            scene.frame_set(fnum)
            frame_path = out_dir / f"preflight_{idx:02d}_{label}.png"
            scene.render.filepath = str(frame_path)
            bpy.ops.render.render(write_still=True)
            rendered_files.append(str(frame_path))
        elapsed = round(time.perf_counter() - t0, 3)
        return {
            "mode": "preflight",
            "duration_s": elapsed,
            "resolution": [pf_w, pf_h],
            "frames": rendered_files,
            "render_cfg": render_cfg,
        }

    render_cfg = configure_eevee_from_hw(
        scene, hw, width=width, height=height, fps=fps, use_cycles=use_cycles, preflight=False, transparent=transparent
    )

    ceiling_15 = float(hw.get("budgets", {}).get("render_ceiling_s_per_15s_3d_beat", 45.0))
    effective_budget = float(budget_s) if budget_s is not None else max(15.0, ceiling_15 * (duration_s / 15.0))

    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="ml_eevee_frames_"))
    step_downs: list[str] = []
    current_stage = 0

    t_render0 = time.perf_counter()
    try:
        for frame_idx in range(1, total_frames + 1):
            scene.frame_set(frame_idx)
            scene.render.filepath = str(tmp_dir / f"frame_{frame_idx:04d}.png")
            bpy.ops.render.render(write_still=True)

            done = frame_idx
            if done >= 8 and done % 10 == 0 and done < total_frames:
                elapsed = time.perf_counter() - t_render0
                projected = (elapsed / done) * total_frames
                if projected > effective_budget * 0.90 and current_stage < 4:
                    current_stage += 1
                    _step_down_eevee(scene, current_stage, step_downs)

        render_elapsed = time.perf_counter() - t_render0

        t_enc0 = time.perf_counter()
        if transparent or output_path.suffix.lower() == ".webm":
            cmd = [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-framerate",
                str(fps),
                "-i",
                str(tmp_dir / "frame_%04d.png"),
                "-c:v",
                "libvpx-vp9",
                "-pix_fmt",
                "yuva420p",
                "-crf",
                "20",
                "-b:v",
                "0",
                str(output_path),
            ]
        else:
            enc_args = list(hw.get("encoder", {}).get("ffmpeg_video_args", ["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p"]))
            keyint = int(hw.get("encoder", {}).get("keyframe_interval_s", 2)) * fps
            cmd = [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-framerate",
                str(fps),
                "-i",
                str(tmp_dir / "frame_%04d.png"),
                "-vf",
                f"scale={width}:{height}:flags=lanczos",
                *enc_args,
                "-g",
                str(keyint),
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        subprocess.run(cmd, check=True)
        encode_elapsed = time.perf_counter() - t_enc0
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    total_elapsed = round(render_elapsed + encode_elapsed, 3)
    return {
        "mode": "render",
        "output_path": str(output_path),
        "frames": total_frames,
        "duration_s": duration_s,
        "fps": fps,
        "resolution": [width, height],
        "render_elapsed_s": round(render_elapsed, 3),
        "encode_elapsed_s": round(encode_elapsed, 3),
        "total_elapsed_s": total_elapsed,
        "budget_s": round(effective_budget, 2),
        "within_budget": total_elapsed <= effective_budget,
        "step_downs": step_downs,
        "encoder": hw.get("encoder", {}).get("video_codec"),
        "render_cfg": render_cfg,
    }


def main() -> None:
    _ensure_bpy_interpreter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene-script", type=Path, help="Python file defining build_scene(bpy, scene, duration_s, fps)")
    parser.add_argument("-o", "--output", type=Path, default=REPO_ROOT / "tools" / "temp" / "eevee_hero.mp4")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--preflight", action="store_true", help="Render 3 low-res (540x960) stills only")
    parser.add_argument("--preflight-dir", type=Path, help="Output folder for preflight PNGs")
    parser.add_argument("--frames", type=str, default=None,
                        help="Comma-separated frame numbers to render as low-res stills instead of the default 3")
    parser.add_argument("--cycles", action="store_true", help="Explicitly opt into Cycles (disabled by default)")
    parser.add_argument("--budget-s", type=float, default=None, help="Hard render budget ceiling in seconds")
    parser.add_argument("--transparent", action="store_true", help="Render RGBA with film_transparent=True")
    parser.add_argument("--rebuild-rig", action="store_true", help="Force rebuild of cached studio_rig.blend")
    parser.add_argument("--json-out", type=Path, help="Optional path to save run metrics JSON")
    args = parser.parse_args()

    result = render_eevee_clip(
        scene_script=args.scene_script,
        output_path=args.output,
        duration_s=args.duration,
        fps=args.fps,
        width=args.width,
        height=args.height,
        preflight=args.preflight or args.frames is not None,
        preflight_dir=args.preflight_dir,
        preflight_frames=([int(x) for x in args.frames.split(",") if x.strip()]
                          if args.frames else None),
        use_cycles=args.cycles,
        budget_s=args.budget_s,
        transparent=args.transparent,
        force_rebuild_rig=args.rebuild_rig,
    )
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
