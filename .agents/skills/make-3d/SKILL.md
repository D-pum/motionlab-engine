---
name: make-3d
description: Produce a checked Three.js (tier2a) MotionLab explainer using 3d/data-city, 3d/low-poly-world, or 3d/particle-morph with strict input validation, spatial 3D audits, and HyperFrames delivery QC.
---

# /make-3d

Produce a real-time Three.js (`tier2a`) explainer using local `core/presets3d/*.js` via [motionlab-produce](../motionlab-produce/SKILL.md).

## Examples

- `/make-3d Compare 12, 18 and 24 units in 3d/data-city, 15s`
- `/make-3d Scenic valley overview in 3d/low-poly-world, 15s, landscape`
- `/make-3d Reveal word "RESONANCE ENGINE" in 3d/particle-morph, 12s`

## Host Execution

```powershell
& "D:\MotionLab\motionlab-engine\.venv\Scripts\python.exe" "tools/produce_workflow.py" --mode 3d --request "<verbatim user brief>"
```

Validates numeric data / text / `tier2a` preset constraints upfront, provisions local `three` (`0.187.0`) and `core/presets3d/` via `init_episode(..., include_3d=true)`, passes `audit_3d_scene`, and runs full HyperFrames render + `verify_and_preview`.
