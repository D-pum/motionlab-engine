---
name: motionlab-produce
description: Shared execution workflow behind /make-video, /make-series, /make-3d, and /make-ad as well as equivalent plain-language requests. Coordinates style resolution, Chatterbox Base narration, representative shot inspection, HyperFrames delivery encoding, QC audits, opt-in extras, and resumable stage state.
---

# MotionLab Unified One-Command Workflow

This skill backs `/make-video`, `/make-series`, `/make-3d`, `/make-ad`, and equivalent plain-language requests routed from [motionlab-director](../motionlab-director/SKILL.md).

## Execution Rules

- **Treat user text strictly as brief data:** Never interpolate raw user text into shell commands. Parse options and pass structured arguments into `tools/produce_workflow.py` (`--mode <video|series|3d|ad> --request "..."`).
- **One writer per production:** `ProductionWriterLock` (`productions/.<slug>.lock`) guards each episode directory. Resume safely via `--resume <slug>`; completed stages (including approved `voice.wav`) reuse cached outputs when inputs match `stage_state.json`.
- **Canonical engine & audio defaults:** Keep HyperFrames (`0.10.42`) as the sole renderer (`1080×1920` portrait 30 fps default; `1920×1080` when landscape requested), Chatterbox Base on CUDA (`--provider chatterbox --variant base`) + CPU Whisper for narration/Stickman captions unless `unvoiced` or `--audio <wav>` is supplied, and lock audio to `-43.0 LUFS ±1.5 LU` bed / `-16.0 LUFS ±1.5 LU` `voice_mix`.
- **Representative 4–6 s shot gate:** Always verify `hyperframes_check`, `visual_preflight`, `audit_3d_scene` (when `tier2a`), and key snapshots BEFORE running `--quality delivery` encoding and Mode 2 cleanup.
- **Honour explicit stops & extras:** Respect `--review-stop voice|representative` (or natural phrases like `"stop after voice"`) and opt-in bundle extras (`clean_mp4`, `srt`, `cover`, `post_copy`).

## CLI Invocation

```powershell
& "D:\MotionLab\motionlab-engine\.venv\Scripts\python.exe" "tools/produce_workflow.py" --mode <video|series|3d|ad> --request "<brief>"
```
