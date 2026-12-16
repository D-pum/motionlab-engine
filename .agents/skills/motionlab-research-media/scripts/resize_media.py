"""Resize downloaded images under a media directory to <= max_edge using ffprobe/ffmpeg.

Avoids oversized multi-megapixel source images inside productions/<slug>/assets/.
Requires ffmpeg and ffprobe on PATH (zero extra Python package dependencies).

Usage:
  .venv/Scripts/python.exe .agents/skills/motionlab-research-media/scripts/resize_media.py productions/<slug>/assets/media --max-edge 1600
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def probe_size(path: Path) -> tuple[int, int]:
    raw = subprocess.check_output([
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "json",
        str(path),
    ])
    streams = json.loads(raw.decode("utf-8")).get("streams", [])
    if not streams:
        raise RuntimeError(f"No image stream found in {path}")
    return int(streams[0]["width"]), int(streams[0]["height"])


def resize_one(path: Path, max_edge: int, dry_run: bool = False) -> str:
    w, h = probe_size(path)
    long_edge = max(w, h)
    if long_edge <= max_edge:
        return f"OK   {path.name}: {w}x{h} (<= {max_edge}px)"

    scale_expr = (
        f"scale='if(gte(iw,ih),{max_edge},-2)':'if(gte(iw,ih),-2,{max_edge})'"
    )
    if dry_run:
        return f"PLAN {path.name}: {w}x{h} -> max edge {max_edge}px"

    tmp = path.with_name(f".__tmp_{path.name}")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", scale_expr]
    if path.suffix.lower() in {".jpg", ".jpeg"}:
        cmd.extend(["-q:v", "2"])
    cmd.append(str(tmp))
    try:
        subprocess.run(cmd, check=True)
        tmp.replace(path)
    finally:
        if tmp.exists():
            tmp.unlink()

    nw, nh = probe_size(path)
    return f"DONE {path.name}: {w}x{h} -> {nw}x{nh}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Image file or directory to resize")
    parser.add_argument("--max-edge", type=int, default=1600, help="Maximum long edge in pixels (default: 1600)")
    parser.add_argument("--dry-run", action="store_true", help="Report images needing resize without modifying files")
    args = parser.parse_args()

    target = args.target.resolve()
    if not target.exists():
        parser.error(f"Path not found: {target}")

    files = (
        [target]
        if target.is_file()
        else sorted(p for p in target.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    )
    if not files:
        print(f"No images found under {target}")
        return

    for f in files:
        print(resize_one(f, args.max_edge, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
