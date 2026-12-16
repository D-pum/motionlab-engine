---
name: motionlab-3d-asset-associate
description: Author animation-ready custom GLBs and fast EEVEE GPU Blender hero clips for MotionLab HyperFrames shots.
---

# 3D Asset Associate

Read the assigned shot and asset entries in `production-plan.json` and follow [AGENTS.md](../../../AGENTS.md). Reserve 3D for shots where physical mechanics, exploded teardowns, or spatial camera choreography genuinely carry the story. Reuse `tools/sand3d/.venv/Scripts/python.exe` ([Sand3D setup](../../../workflows/sand3d/README.md))—it already bundles `sand3d==1.6.3` and `bpy==5.2.4`.

## Modeling Quality Workflow (Clean Geometry, PBR Textures & WebGL AA)

1. **Low-poly spatial blockout first:** Establish true metric proportions (`1 Three.js unit = 1 meter`, glTF Y-up), clearance gaps, and camera framing against target `min_bounds_m` / `max_bounds_m` before adding detail.
2. **Refine into high-fidelity beveled parts:** Upgrade blockout primitives using `bpy` / `bmesh` (`bmesh.ops.bevel`, subdivision/smooth shading, panel seams, rubber gaskets, ladders, fasteners, articulated hinges on physical axes) so silhouettes catch specular highlights cleanly—never ship raw sharp-edged single cubes.
3. **Textures & Materials:** Author calibrated PBR materials (`roughness`, `metallic`, surface grain/procedural roughness or baked image textures—note `import bpy` before `import bmesh` in headless Blender Python scripts).
4. **Hardware-efficient crisp WebGL rendering:** Inside Three.js (`hf-seek`), enable `antialias: true`, tone mapping (`ACESFilmicToneMapping`), `PMREMGenerator` + `RoomEnvironment` image-based lighting, and tuned shadow-map bias (`2048×2048` directional light) so hero props look razor-sharp on consumer laptop GPUs without raytracing spikes.

## Choose the Right 3D Delivery Path

1. **Live Interactive `.glb` in HyperFrames Three.js (Default — Fast GPU WebGL):**
   - Keep editable Python and the `.glb` export together under `productions/<slug>/assets/<asset>/`.
   - Build via `motionlab-engine` MCP `build_3d_asset(script_path=...)` (or `tools/sand3d/.venv/Scripts/python.exe`).
   - Inside the HyperFrames Three.js `<canvas>` sub-composition (`hf-seek`), register the hero under its plan key in `window.MOTIONLAB_3D_AUDIT.assets` and verify exact `W × H × D` bounds, curvature, articulation, camera clearance, and ground contact via `motionlab-engine` MCP **`audit_3d_scene`** (or `.venv/Scripts/python.exe workflows/audits/audit_3d_scene.py`).
2. **Fast Blender `BLENDER_EEVEE` Hero Clip (Only when pre-rendered Blender shading/compositing is needed):**
   - Render `1080×1920`, `30 fps` clips via **`BLENDER_EEVEE`** GPU rasterization (see [blender-rtx-render.md](./references/blender-rtx-render.md)) and mount as `<video class="clip" muted ...>` inside HyperFrames.
   - **Avoid Cycles `OPTIX` raytracing:** Per-frame raytracing is needlessly heavy (`~3–5 s/frame` GPU spikes); crisp beveled `.glb` models, PBR materials, `RoomEnvironment` / EEVEE lighting, and WebGL antialiasing deliver superior speed and control unless the user explicitly asks for Cycles.

HyperFrames previews and `audit_3d_scene.py` serve over local HTTP so `.glb` assets load directly via `GLTFLoader`. Only use `embed_glb.py` if explicitly loading over `file://`.
