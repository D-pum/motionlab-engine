---
name: make-series
description: Plan and sequentially produce a multi-episode cohesive MotionLab series, verifying each episode before starting the next and resuming cleanly at the first incomplete episode.
---

# /make-series

Generate 2–5 sequential episodes sharing visual DNA, character continuity, and style rules via [motionlab-produce](../motionlab-produce/SKILL.md).

## Examples

- `/make-series Three 30s stories about Indian crafts, mm/kalamkari`
- `/make-series Two 15s folklore shorts, mm/folk-scroll`

## Host Execution

```powershell
& "D:\MotionLab\motionlab-engine\.venv\Scripts\python.exe" "tools/produce_workflow.py" --mode series --request "<verbatim user brief>"
```

Each episode gets a deterministic unique slug (`<series>-ep01`, `<series>-ep02`, ...) tracked in `productions/<series>-series.json`. Episode `N+1` runs only after Episode `N` passes full QC (`master_qc.json`). Interrupted batches resume automatically at the first incomplete episode without regenerating completed episodes or speech.
