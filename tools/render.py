"""Use the shared Viz3D master renderer with a production-plan.json."""
import argparse
import json
import runpy
import sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("folder", type=Path)
p.add_argument("--preview", action="store_true")
p.add_argument("--landscape", action="store_true")
p.add_argument("--start", type=float, default=0)
p.add_argument("--end", type=float)
p.add_argument("--audio", type=Path)
p.add_argument("--output", type=Path)
p.add_argument("--software", action="store_true")
p.add_argument("--serve", action="store_true")
a = p.parse_args()

plan = json.loads((a.folder / "production-plan.json").read_text(encoding="utf-8-sig"))
out_cfg = plan.get("output", {})
duration = out_cfg.get("duration_s") or plan.get("duration_s") or plan.get("duration")
fps = int(out_cfg.get("fps", 60))
width = 1920 if a.landscape else int(out_cfg.get("width", 1080))
height = 1080 if a.landscape else int(out_cfg.get("height", 1920))

audio = a.audio
if audio is None:
    audio = a.folder / ("mix.wav" if (a.folder / "mix.wav").is_file() else "audio_mix.wav")

out = a.output or (a.folder / ("preview_motion.mp4" if a.preview else "preview_sfx.mp4"))
renderer = Path(__file__).resolve().parents[1] / "workflows/viz3d/render.py"
sys.argv = [
    str(renderer),
    str(a.folder / "index.html"),
    "--duration", str(duration),
    "--fps", str(fps),
    "--width", str(width),
    "--height", str(height),
    "--audio", str(audio),
    "--output", str(out),
    "--start", str(a.start),
]
if a.end is not None:
    sys.argv += ["--end", str(a.end)]
if a.software:
    sys.argv.append("--software")
if a.serve:
    sys.argv.append("--serve")

sys.path.insert(0, str(renderer.parent))
runpy.run_path(str(renderer), run_name="__main__")
