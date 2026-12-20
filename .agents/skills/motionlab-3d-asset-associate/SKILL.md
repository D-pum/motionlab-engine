---
name: motionlab-3d-asset-associate
description: Author animation-ready custom GLBs and fast EEVEE GPU Blender hero clips for MotionLab HyperFrames shots.
---

# 3D Asset Associate

Read the shot/asset spec in `production-plan.json` and follow [AGENTS.md](../../../AGENTS.md) and [VISUAL-REFINEMENT.md](../../../docs/VISUAL-REFINEMENT.md). Reserve 3D for physical mechanics, exploded teardowns, or spatial choreography. Use `tools/sand3d/.venv/Scripts/python.exe` ([Sand3D setup](../../../workflows/sand3d/README.md)), which bundles `sand3d==1.6.3` and `bpy==5.2.4`.

## Modeling Quality & Material Workflow

1. **Metric blockout first:** Establish true proportions (`1 Three.js unit = 1 meter`, glTF Y-up) and clearance against `min_bounds_m` / `max_bounds_m`.
2. **Beveled refinement:** Upgrade blockout shapes via `bpy` / `bmesh` (`bmesh.ops.bevel`, smooth shading, seams, gaskets, fasteners, physical joint axes) so silhouettes catch highlights—no raw un-beveled cubes.
3. **Materials & UV readiness:** Author calibrated PBR or stylized materials (put `import bpy` before `import bmesh` in headless scripts). UV requirements depend on assigned maps: verify `uv`–`uv3` / glTF `TEXCOORD_0`–`TEXCOORD_1` (`aoMap` defaults to `uv`) when assigning UV-dependent maps, inspect exported `.glb` channels and shared materials for baked maps, and keep intentionally untextured materials map-free while preserving the option for textured stylized models (see [Material readiness and UV audit](../../../docs/VISUAL-REFINEMENT.md#material-readiness-and-uv-audit)).
4. **Refinement & verification:** Apply [VISUAL-REFINEMENT.md](../../../docs/VISUAL-REFINEMENT.md) from the shot's base frame and `visual_refinement` record (`core/studioStage.js` default lighting with Aloof Desk lightmap deferred; `core/visualRefinement.js`; `core/poissonPlacement.js` `samplePoissonXZ` for organic scatter only). Review `audit_3d_scene` `material_warnings` alongside `visual_preflight` `540×960` phone-size previews and full-resolution `hyperframes_snapshot` captures or decoded frames, benchmarking costly effects at matched render settings.

## Delivery Paths

1. **Live Interactive `.glb` in HyperFrames Three.js (Default):** Keep Python source and `.glb` under `productions/<slug>/assets/<asset>/`, build via MCP `build_3d_asset` (or Sand3D Python), import pinned local Three.js (`core/vendor/three/`, `antialias: true`, `ACESFilmicToneMapping`, `core/studioStage.js`, `2048×2048` shadow map, zero CDN fetches), register `window.MOTIONLAB_3D_AUDIT.assets`, and pass MCP `audit_3d_scene`. HTTP serving loads `.glb` directly via `GLTFLoader`; use `embed_glb.py` only for `file://`.
2. **Fast `BLENDER_EEVEE` Hero Clip (When Blender shading/volumes are needed):** Render `1080×1920`, `30 fps` clips via [blender-rtx-render.md](./references/blender-rtx-render.md) / `tools/blender_eevee.py` (fixed `--quality-stage`) and mount as `<video class="clip" muted ...>`. Avoid Cycles `OPTIX` unless explicitly requested.
