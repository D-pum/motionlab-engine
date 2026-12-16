"""Detect local CPU/RAM/GPU/FFmpeg/Blender hardware and cache core/hwConfig.json."""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO_ROOT / "core" / "hwConfig.json"
SAND3D_PYTHON = REPO_ROOT / "tools" / "sand3d" / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
HYPERFRAMES_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"


def _run(cmd: list[str], timeout: float = 10.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)


def _detect_ram_gb() -> float:
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return round(stat.ullTotalPhys / (1024 ** 3), 2)
    elif sys.platform == "darwin":
        rc, out, _ = _run(["sysctl", "-n", "hw.memsize"])
        if rc == 0 and out.isdigit():
            return round(int(out) / (1024 ** 3), 2)
    else:
        meminfo = Path("/proc/meminfo")
        if meminfo.is_file():
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return round(kb / (1024 ** 2), 2)
    return 8.0


def _detect_cpu() -> dict[str, Any]:
    logical = os.cpu_count() or 4
    physical = logical
    model = platform.processor() or platform.machine()
    if sys.platform == "win32":
        ps = (
            "Get-CimInstance Win32_Processor | "
            "Select-Object Name,NumberOfCores,NumberOfLogicalProcessors | ConvertTo-Json -Compress"
        )
        rc, out, _ = _run(["powershell", "-NoProfile", "-Command", ps], timeout=8.0)
        if rc == 0 and out:
            try:
                data = json.loads(out)
                if isinstance(data, list):
                    data = data[0]
                model = data.get("Name", model).strip()
                physical = int(data.get("NumberOfCores") or physical)
                logical = int(data.get("NumberOfLogicalProcessors") or logical)
            except (json.JSONDecodeError, ValueError, TypeError):
                pass
    elif sys.platform == "darwin":
        rc, out, _ = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if rc == 0 and out:
            model = out
        rc2, out2, _ = _run(["sysctl", "-n", "hw.physicalcpu"])
        if rc2 == 0 and out2.isdigit():
            physical = int(out2)
    return {"model": model, "physical_cores": physical, "logical_threads": logical}


def _detect_gpus() -> dict[str, Any]:
    gpus: list[dict[str, Any]] = []
    cuda_available = False
    metal_available = sys.platform == "darwin"
    vulkan_available = shutil.which("vulkaninfo") is not None

    if shutil.which("nvidia-smi"):
        rc, out, _ = _run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ],
            timeout=6.0,
        )
        if rc == 0 and out:
            cuda_available = True
            for line in out.splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 2:
                    vram_mb = int(float(parts[1])) if parts[1].replace(".", "", 1).isdigit() else None
                    gpus.append(
                        {
                            "name": parts[0],
                            "vendor": "nvidia",
                            "vram_gb": round(vram_mb / 1024.0, 2) if vram_mb else None,
                            "driver": parts[2] if len(parts) > 2 else None,
                            "discrete": True,
                        }
                    )

    if sys.platform == "win32":
        ps = (
            "Get-CimInstance Win32_VideoController | "
            "Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress"
        )
        rc, out, _ = _run(["powershell", "-NoProfile", "-Command", ps], timeout=8.0)
        if rc == 0 and out:
            try:
                items = json.loads(out)
                if isinstance(items, dict):
                    items = [items]
                existing = {g["name"].lower() for g in gpus}
                for item in items:
                    name = (item.get("Name") or "").strip()
                    if not name or name.lower() in existing:
                        continue
                    raw_ram = item.get("AdapterRAM") or 0
                    gpus.append(
                        {
                            "name": name,
                            "vendor": "amd" if "amd" in name.lower() or "radeon" in name.lower() else (
                                "intel" if "intel" in name.lower() else "other"
                            ),
                            "vram_gb": round(int(raw_ram) / (1024 ** 3), 2) if raw_ram else None,
                            "driver": item.get("DriverVersion"),
                            "discrete": "nvidia" in name.lower() or "rx " in name.lower(),
                        }
                    )
            except (json.JSONDecodeError, ValueError, TypeError):
                pass
        if not vulkan_available and Path(os.environ.get("WINDIR", "C:\\Windows"), "System32", "vulkan-1.dll").is_file():
            vulkan_available = True

    primary = next((g for g in gpus if g.get("discrete")), gpus[0] if gpus else {"name": "software", "vram_gb": 0})
    return {
        "adapters": gpus,
        "primary": primary,
        "apis": {
            "cuda": cuda_available,
            "metal": metal_available,
            "vulkan": vulkan_available,
            "d3d11": sys.platform == "win32",
        },
    }


def _probe_ffmpeg() -> dict[str, Any]:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return {"available": False, "version": None, "working_h264_encoders": []}

    _, ver_out, _ = _run(["ffmpeg", "-version"], timeout=5.0)
    version = ver_out.splitlines()[0] if ver_out else "unknown"

    _, enc_out, _ = _run(["ffmpeg", "-hide_banner", "-encoders"], timeout=5.0)
    candidates = ["h264_videotoolbox", "h264_nvenc", "h264_amf", "h264_qsv", "libx264"]
    listed = [c for c in candidates if c in enc_out]

    working: list[str] = []
    for codec in listed:
        rc, _, _ = _run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=640x360:d=0.1",
                "-c:v",
                codec,
                "-f",
                "null",
                "-",
            ],
            timeout=10.0,
        )
        if rc == 0:
            working.append(codec)

    return {"available": True, "version": version, "working_h264_encoders": working}


def _probe_blender() -> dict[str, Any]:
    info: dict[str, Any] = {
        "bpy_python": str(SAND3D_PYTHON) if SAND3D_PYTHON.is_file() else None,
        "blender_cli": shutil.which("blender"),
        "version": None,
        "eevee_available": False,
    }
    py_exe = SAND3D_PYTHON if SAND3D_PYTHON.is_file() else (Path(sys.executable) if sys.executable else None)
    if py_exe and py_exe.is_file():
        rc, out, _ = _run(
            [
                str(py_exe),
                "-c",
                "import bpy; s=bpy.context.scene; s.render.engine='BLENDER_EEVEE'; "
                "print(bpy.app.version_string + '|' + str(hasattr(s, 'eevee')))",
            ],
            timeout=15.0,
        )
        if rc == 0 and "|" in out:
            ver, has_eevee = out.splitlines()[-1].split("|", 1)
            info["version"] = ver.strip()
            info["eevee_available"] = has_eevee.strip() == "True"
    return info


def _probe_hyperframes() -> dict[str, Any]:
    if not HYPERFRAMES_CLI.is_file():
        return {"cli_path": None, "version": None}
    rc, out, _ = _run(["node", str(HYPERFRAMES_CLI), "--version"], timeout=8.0)
    return {
        "cli_path": str(HYPERFRAMES_CLI),
        "version": out.strip() if rc == 0 and out else "unknown",
    }


def build_hw_config() -> dict[str, Any]:
    cpu = _detect_cpu()
    ram_gb = _detect_ram_gb()
    gpu_info = _detect_gpus()
    ffmpeg_info = _probe_ffmpeg()
    blender_info = _probe_blender()
    hf_info = _probe_hyperframes()

    working = ffmpeg_info.get("working_h264_encoders", [])
    if sys.platform == "darwin" and "h264_videotoolbox" in working:
        selected_codec = "h264_videotoolbox"
        ffmpeg_args = ["-c:v", "h264_videotoolbox", "-q:v", "65", "-pix_fmt", "yuv420p"]
        hf_gpu = True
    elif "h264_nvenc" in working:
        selected_codec = "h264_nvenc"
        ffmpeg_args = [
            "-c:v",
            "h264_nvenc",
            "-preset",
            "p4",
            "-tune",
            "hq",
            "-rc",
            "vbr",
            "-cq",
            "18",
            "-b:v",
            "0",
            "-pix_fmt",
            "yuv420p",
        ]
        hf_gpu = True
    elif "h264_amf" in working:
        selected_codec = "h264_amf"
        ffmpeg_args = ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "18", "-qp_p", "18", "-pix_fmt", "yuv420p"]
        hf_gpu = True
    elif "h264_qsv" in working:
        selected_codec = "h264_qsv"
        ffmpeg_args = ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", "18", "-pix_fmt", "yuv420p"]
        hf_gpu = True
    else:
        selected_codec = "libx264"
        ffmpeg_args = ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p"]
        hf_gpu = False

    primary_vram = gpu_info.get("primary", {}).get("vram_gb") or 0
    logical_cores = cpu["logical_threads"]
    has_hw_gpu = bool(gpu_info["apis"]["cuda"] or gpu_info["apis"]["metal"] or primary_vram >= 2)

    # Optimal concurrent Chrome workers: prevent VRAM/pagefile thrash on 16 GB / 4 GB VRAM laptops.
    if ram_gb <= 8.5 or not has_hw_gpu:
        workers = 1
        low_memory = ram_gb <= 8.5
    elif ram_gb <= 18.0 or (0 < primary_vram <= 4.5):
        workers = 2
        low_memory = False
    else:
        workers = min(4, max(2, logical_cores // 4))
        low_memory = False

    chromium_flags = ["--headless=new", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-webgl"]
    if has_hw_gpu:
        if sys.platform == "win32":
            chromium_flags += ["--use-gl=angle", "--use-angle=d3d11", "--force_high_performance_gpu"]
        elif sys.platform == "darwin":
            chromium_flags += ["--use-gl=angle", "--use-angle=metal"]
        chromium_flags.append("--disable-software-rasterizer")
    else:
        chromium_flags += ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

    # Blender Eevee tuning within 16-32 TAA samples
    if primary_vram >= 8.0:
        taa_samples = 32
        vol_samples = 48
        vol_tile = "8"
        shadow_scale = 1.0
    elif primary_vram >= 3.5:
        taa_samples = 24
        vol_samples = 32
        vol_tile = "8"
        shadow_scale = 0.75
    else:
        taa_samples = 16
        vol_samples = 24
        vol_tile = "16"
        shadow_scale = 0.5

    return {
        "schema_version": 1,
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "cpu": cpu,
        "ram_gb": ram_gb,
        "gpu": gpu_info,
        "ffmpeg": ffmpeg_info,
        "blender": blender_info,
        "hyperframes": hf_info,
        "encoder": {
            "video_codec": selected_codec,
            "ffmpeg_video_args": ffmpeg_args,
            # HyperFrames v0.10.42 --gpu (NVENC) ignores --keyframe-interval 2; use --browser-gpu + libx264 for 2s-GOP masters,
            # while Blender/FFmpeg encodes directly use h264_nvenc with -g 60.
            "hyperframes_gpu": False if selected_codec == "h264_nvenc" else hf_gpu,
            "keyframe_interval_s": 2,
            "audio_codec": "aac",
            "audio_sample_rate": 48000,
            "audio_bitrate": "192k",
        },
        "chromium": {
            "gpu_enabled": has_hw_gpu,
            "browser_gpu": has_hw_gpu,
            "workers": workers,
            "low_memory_mode": low_memory,
            "flags": chromium_flags,
        },
        "blender_eevee": {
            "engine": "BLENDER_EEVEE",
            "taa_render_samples": taa_samples,
            "volumetric_tile_size": vol_tile,
            "volumetric_samples": vol_samples,
            "use_volumetric_shadows": True,
            "volumetric_shadow_samples": 16,
            "shadow_resolution_scale": shadow_scale,
            "use_motion_blur": True,
            "motion_blur_shutter": 0.5,
            "max_clips_per_short": 2,
            "recommended_clip_s": [4.0, 8.0],
        },
        "threejs_tier2a": {
            "fov_default": 32,
            "allow_transmission": False,
            "shadow_map_size": 2048 if primary_vram >= 3.5 else 1024,
            "msaa_samples": 2 if primary_vram >= 3.5 else 0,
            "bloom_enabled": True,
            "grain_hz": 12.0,
        },
        "budgets": {
            "render_ceiling_s_per_15s_3d_beat": 45.0,
            "preflight_max_s": 5.0,
            "preflight_resolution": [540, 960],
            "delivery_resolution": [1080, 1920],
            "fps": 30,
        },
    }


def load_hw_config(path: Path = DEFAULT_OUT, refresh: bool = False) -> dict[str, Any]:
    if refresh or not path.is_file():
        cfg = build_hw_config()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        return cfg
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output JSON path (default: core/hwConfig.json)")
    parser.add_argument("--refresh", action="store_true", help="Force re-detection even if hwConfig.json exists")
    args = parser.parse_args()

    cfg = load_hw_config(args.out, refresh=True if args.refresh or not args.out.is_file() else True)
    print(
        f"hwConfig saved -> {args.out}\n"
        f"  CPU: {cfg['cpu']['model']} ({cfg['cpu']['physical_cores']}C/{cfg['cpu']['logical_threads']}T), RAM: {cfg['ram_gb']} GB\n"
        f"  GPU: {cfg['gpu']['primary'].get('name')} ({cfg['gpu']['primary'].get('vram_gb')} GB VRAM)\n"
        f"  Encoder: {cfg['encoder']['video_codec']} | HF workers: {cfg['chromium']['workers']} | browser_gpu: {cfg['chromium']['browser_gpu']}\n"
        f"  Blender: {cfg['blender'].get('version')} | EEVEE TAA={cfg['blender_eevee']['taa_render_samples']}, "
        f"vol_tile={cfg['blender_eevee']['volumetric_tile_size']}, motion_blur={cfg['blender_eevee']['use_motion_blur']}"
    )


if __name__ == "__main__":
    main()
