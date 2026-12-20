---
name: make-video
description: Produce one complete checked MotionLab video from a topic premise, script, or supplied narration recording (supports style IDs, portrait/landscape, duration, unvoiced cuts, review stops, extras, and resume).
---

# /make-video

Produce a single finished HyperFrames short or widescreen film using the shared workflow in [motionlab-produce](../motionlab-produce/SKILL.md).

## Examples

- `/make-video Why do planes leave trails? 45s, English, style lemo/flow-field`
- `/make-video Monsoon folk tale, 20s, mm/folk-scroll, stop after voice`
- `/make-video Product teaser, 15s, landscape, unvoiced`

## Host Execution

Parse the user's request strictly as structured data (no shell string interpolation) and invoke or drive:

```powershell
& "D:\MotionLab\motionlab-engine\.venv\Scripts\python.exe" "tools/produce_workflow.py" --mode video --request "<verbatim user brief>"
```

If an explicit `<source>/<name>` style ID fails resolution, surface the `UnknownStyleError` close matches cleanly without guessing. On `--review-stop`, pause and preserve `voice.wav` and `stage_state.json` for `--resume`.
