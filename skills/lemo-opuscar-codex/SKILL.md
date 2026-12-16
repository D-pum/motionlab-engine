---
name: lemo-opuscar-codex
description: Adapt a selected Lemo-Opuscar visual treatment to a MotionLab episode on the HyperFrames timeline.
---

# Lemo-Opuscar for MotionLab

For a new film or a treatment change use the [MotionLab gates](../../AGENTS.md) and the episode plan (`production-plan.json` / HyperFrames `index.html`). Scan `docs/style-library/styles-data.json` and visually inspect the candidate moodboards in `docs/style-library/boards/*.jpg` to match (or intentionally mix and match) styles to the script's vibe and shot needs. Read each selected `vendor/lemo-opuscar/styles/<style>/STYLE.md` once and implement its physical grammar literally instead of falling back to generic rounded-card layouts. Consult relevant sections of the upstream direction and technique references as needed. Inspect demo material only after saving the original treatment.

Borrow the palette, drawing, lighting, rigs or timing techniques required by the shot. Adapt composition to the planned frame (`1080×1920` by default) and drive scenes on the seekable [HyperFrames](../../.agents/skills/motionlab-hyperframes/SKILL.md) timeline (HTML/CSS/GSAP/Canvas/Three.js `hf-seek`). Keep MotionLab's engine contract, [Kokoro/audio workflow](../../.agents/skills/motionlab-audio-voice/SKILL.md), Stickman captions, and autonomous delivery loop. For pixel-art beats (`pixel-rpg`, `hd-2d`), use the crisp pixel-canvas pattern inside HyperFrames.

Reuse the pinned local library. Consult [source provenance](../../SOURCES.md) when recording the revision and licenses. Lemo code and docs are MIT, demo material is CC BY 4.0 with third-party exceptions. Credit the assets and code actually used.
