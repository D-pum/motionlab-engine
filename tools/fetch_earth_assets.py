"""One-time offline asset fetcher for NASA Visible Earth 2K Blue Marble & landmass/specular mask.

Downloads public-domain NASA Blue Marble & specular mask and normalizes both to
exact 2048x1024 equirectangular assets:
  - assets/textures/earth_2k.jpg
  - assets/textures/earth_mask_2k.png
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "assets" / "textures"
EARTH_COLOR_OUT = OUT_DIR / "earth_2k.jpg"
EARTH_MASK_OUT = OUT_DIR / "earth_mask_2k.png"

COLOR_URL = "https://commons.wikimedia.org/wiki/Special:FilePath/Land_shallow_topo_2048.jpg?width=2048"
MASK_URL = "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/textures/planets/earth_specular_2048.jpg"


def _download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "MotionLab-AssetFetch/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dest.write_bytes(resp.read())


def _probe_image(path: Path) -> tuple[int, int]:
    out = subprocess.check_output(
        [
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
        ],
        stdin=subprocess.DEVNULL,
    ).decode("utf-8")
    stream = json.loads(out)["streams"][0]
    return int(stream["width"]), int(stream["height"])


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ml_earth_") as tmp:
        tmp_dir = Path(tmp)
        raw_color = tmp_dir / "raw_color.jpg"
        raw_mask = tmp_dir / "raw_mask.jpg"

        _download(COLOR_URL, raw_color)
        _download(MASK_URL, raw_mask)

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(raw_color),
                "-vf",
                "scale=2048:1024:flags=lanczos",
                "-q:v",
                "2",
                str(EARTH_COLOR_OUT),
            ],
            check=True,
            stdin=subprocess.DEVNULL,
        )

        # Normalize monochrome specular/landmask (white=ocean glint, black=landmass) to 2048x1024 lossless PNG
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(raw_mask),
                "-vf",
                "scale=2048:1024:flags=lanczos,format=gray",
                str(EARTH_MASK_OUT),
            ],
            check=True,
            stdin=subprocess.DEVNULL,
        )

    cw, ch = _probe_image(EARTH_COLOR_OUT)
    mw, mh = _probe_image(EARTH_MASK_OUT)
    print(
        json.dumps(
            {
                "earth_2k_jpg": {"path": str(EARTH_COLOR_OUT), "size": EARTH_COLOR_OUT.stat().st_size, "dims": [cw, ch]},
                "earth_mask_2k_png": {"path": str(EARTH_MASK_OUT), "size": EARTH_MASK_OUT.stat().st_size, "dims": [mw, mh]},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
