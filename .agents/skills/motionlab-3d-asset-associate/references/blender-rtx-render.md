# Blender (`bpy 5.2.4`) Fast EEVEE GPU Hero-Clip Rendering

Default to **`BLENDER_EEVEE`** GPU rasterization for pre-rendered Blender hero clips (fast, smooth GPU utilization, zero heavy Cycles `OPTIX` per-frame raytracing overhead). Only enable `CYCLES` (`OPTIX`) if the user explicitly requests raytraced caustics/refraction.

## Fast EEVEE GPU Helper

```python
import bpy

def configure_render_engine(
    scene: bpy.types.Scene,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    samples: int = 24,
    transparent: bool = False,
) -> str:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.film_transparent = transparent
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = samples
    return "BLENDER_EEVEE"
```

## Outputting HyperFrames-Ready Hero Clips

* **Opaque 3D shot (`1080×1920`, `30 fps`, H.264):** Render PNG frames or FFmpeg MP4 (`image_settings.file_format = 'PNG'`, then encode `ffmpeg -framerate 30 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 hero.mp4`) and mount `<video class="clip" src="assets/renders/hero.mp4" muted ...>` on HyperFrames Lane 1.
* **Transparent overlay clip:** Set `transparent=True`, render RGBA PNGs (`color_mode = 'RGBA'`), and encode with alpha (`libvpx-vp9` `.webm` with `-pix_fmt yuva420p`) or composite over matched background color.
* **Clean up raw PNG frames** once the encoded `.mp4` / `.webm` is verified visually via `read_file` / `ffprobe`.
