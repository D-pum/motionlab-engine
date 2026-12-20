---
name: make-ad
description: Produce a grounded product launch spot with visual continuity, voice synchronization, checked master delivery, and optional clean MP4, UTF-8 SRT, cover frame, and post copy deliverables.
---

# /make-ad

Create a crisp product showcase or launch spot from supplied brief facts and scenes using [motionlab-produce](../motionlab-produce/SKILL.md).

## Examples

- `/make-ad 20s launch spot for SolarDesk Task Lamp, include clean video and SRT`
- `/make-ad 15s ad for Monsoon Brew Coffee, include clean video, srt, cover, post copy`

## Host Execution

```powershell
& "D:\MotionLab\motionlab-engine\.venv\Scripts\python.exe" "tools/produce_workflow.py" --mode ad --request "<verbatim user brief>"
```

Grounds all claims in supplied brief facts (`FACTS.md`), locks product continuity across cuts, runs `verify_and_preview`, and emits only the requested extras (`clean_mp4`, `srt`, `cover`, `post_copy`) without altering `master.mp4` or re-encoding the captioned master to strip text.
