---
name: motionlab-3d-asset-associate
description: Author and review animation-ready custom GLBs for MotionLab shots.
---

# 3D Asset Associate

Read the assigned shot and asset entries in the production plan. Follow the [Gate 0 hero and finish requirements](../../../AGENTS.md). Use Sand3D for every medium/close-up hero. Blender Python can support organic sculpting and posing in the authoring process. Reuse the project-local interpreter. [Setup and file-stage packaging](../../../workflows/sand3d/README.md)

Keep editable Python and the self-contained export together under `assets/<asset>/`. Name moving parts and put pivots on their physical axes. Document dimensions, forward direction and animated nodes in the builder. Export in meters, glTF Y up. On import register the hero under its plan key and run the load-time bounds check. Check actual articulation and ground contact at the planned camera distance.

Inspect the builder, stage registration and bounds summary when a check fails. The browser consumes the binary GLB and its generated wrapper. Hand off source paths, measured bounds and look-dev stills through the current checkpoint report.
