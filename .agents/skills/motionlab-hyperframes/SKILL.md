---
name: motionlab-hyperframes
description: >-
  Build, verify, and deliver MotionLab 2D, editorial, and hybrid 2D+3D Shorts
  in HyperFrames (the sole MotionLab engine). Use when creating or editing any
  production under productions/<slug>/, bridging MotionLab voice/captions/audio
  and 3D spatial audit contracts with the HyperFrames CLI.
---

# MotionLab HyperFrames Production

MotionLab's production engine is **HyperFrames** (`1080×1920`, `30 fps`, H.264 + `48 kHz` AAC, up to `90 s`; `1920×1080` only when requested). Read [AGENTS.md](../../../AGENTS.md), [DIRECTOR-NOTES.md](../../../docs/DIRECTOR-NOTES.md), and the global HyperFrames skill if installed. Where generic `/hyperframes` defaults conflict with MotionLab (e.g., 16:9 default, skipping VO/captions, or pausing at Studio preview), **root `AGENTS.md` wins**: synthesize Kokoro voiceover + Stickman captions and deliver `master.mp4` autonomously unless the user asks for an unvoiced cut or a preview stop.

Use [patterns.md](./references/patterns.md) for copy-ready 4-lane skeletons, Three.js `hf-seek`, Blender video lanes, crisp pixel-canvas rules, and the Self-Heal Error Map.

## Tool Routing (`motionlab-engine` MCP + Windows CLI)

Prefer `motionlab-engine` MCP tools (`init_episode`, `generate_voice_and_captions`, `hyperframes_check`, `hyperframes_snapshot`, `audit_3d_scene`, `audit_audio`, `verify_and_preview`). For long `--quality delivery` MP4 encodes, run the CLI in the background so Chrome GPU captures don't hit MCP timeouts:

```powershell
node "node_modules/hyperframes/bin/hyperframes.mjs" <command>
```

Search `hyperframes-registry` (`catalog` / `add`) before hand-coding common transitions, overlays, or charts.

## Step 1: Scaffold & Lock Timing First

1. Scaffold `productions/<slug>/` via `motionlab-engine` MCP (`init_episode(slug=...)`) or CLI:
   ```powershell
   node "node_modules/hyperframes/bin/hyperframes.mjs" init productions/<slug> --skip-skills --non-interactive --resolution portrait
   ```
2. Write `voice_cues.json`, generate `voice.wav` + `voice_timings.json` + `words.json` + `compositions/captions.html` via `motionlab-engine` MCP (`generate_voice_and_captions`), and build `sfx_mix.wav` + `mix.wav` via [motionlab-audio-voice](../motionlab-audio-voice/SKILL.md).
3. Derive scene `data-start` / `data-duration` in `index.html` directly from `voice_timings.json` cue boundaries, and lock `#root data-duration` and `sound.py DURATION` to `last_cue_end + tail` (never truncate final syllables).

## Step 2: 4-Lane Composition Architecture

Follow [patterns.md](./references/patterns.md):

* **Multi-Platform Shorts Safe-Box (`1080×1920`, IG Reels + TikTok + YT Shorts):** Keep primary visuals inside `left: 118px; right: 210px; top: 295px; height: 850px` (and keep elements in the `y: 950–1650` zone within `width <= 600px` / `right >= 260px` to clear TikTok's right icon rail). Reserve `top: 1180px; height: 170px; left: 118px; right: 210px` for Stickman captions so the bottom `570px` stays clear of Reels/TikTok descriptions. Keep **rendered screen text `>= 28px`** everywhere (scale SVG `<text>` font-size to `>= 34–38` inside smaller `viewBox` boxes).
* **Lane 1 (`data-track-kind="graphics"`, `z-index: 1`):** Sequential scene sub-compositions (`compositions/s01_*.html` .. `s0N_*.html`) or Blender-rendered `<video>` hero clips.
* **Lane 2 (`data-track-kind="graphics"`, `z-index: 20`):** Transition overlays (`compositions/flash_cut.html`, `0.25 s` at `cutTime - 0.05`).
* **Lane 3 (`data-track-kind="captions"`, `z-index: 30`):** `compositions/captions.html` generated from `words.json`:
  ```powershell
  .venv/Scripts/python.exe .agents/skills/motionlab-hyperframes/scripts/build_captions_html.py productions/<slug> --normalize-display
  ```
* **Lane 4 (Audio, `data-track-index="4"`):** `<audio id="master-mix" class="clip" src="mix.wav" data-start="0" data-duration="<DURATION>" data-track-index="4" data-volume="1"></audio>`.

## Visual Craft & Determinism Rules

* **Implement the chosen `STYLE.md` literally:** Read `vendor/lemo-opuscar/styles/<slug>/STYLE.md` once and execute its physical grammar, typography, and native moves. Never default to generic rounded dark SaaS cards.
* **No static holds:** Every shot needs continuous life (photo Ken Burns `1.0 -> 1.06`, SVG stroke draw, clockwork/playhead drift, or progressive chart/matrix builds) and a visual state change every `1–2 s`.
* **Media, facts & credits:** Source/resize photos (`<= 1600 px`), verify claims in `FACTS.md`, and log attributions in `CREDITS.md` per [motionlab-research-media](../motionlab-research-media/SKILL.md).
* **HyperFrames contract:** Wrap scenes in `<template>` with `#root { position: absolute; inset: 0; overflow: hidden; }`; use `gsap.fromTo(...)` (never `from(...)`); register `window.__timelines[id] = tl` last; zero `Date.now()`, unseeded `Math.random()`, `repeat: -1`, or runtime network fetches; keep all edits explicit UTF-8.

## 3D Scenes Inside HyperFrames (Three.js + Blender/Sand3D)

When a shot earns physical 3D:
1. Build low-poly blockout -> beveled high-fidelity `.glb` hero models (`build_3d_asset` MCP or Sand3D/`bpy`, or fast `BLENDER_EEVEE` `<video>` clips) via [motionlab-3d-asset-associate](../motionlab-3d-asset-associate/SKILL.md).
2. For live Three.js `<canvas>` sub-compositions (`antialias: true`, `RoomEnvironment`, no RTX raytracing), drive motion from `hf-seek`, expose `window.MOTIONLAB_3D_AUDIT`, and pass `audit_3d_scene` via `motionlab-engine` MCP before rendering:
   ```powershell
   .venv/Scripts/python.exe workflows/audits/audit_3d_scene.py productions/<slug>/compositions/<scene>.html --duration <S> --output productions/<slug>/audit_3d_scene.json
   ```

## Step 3: Verify, Inspect, and Deliver

Run `hyperframes_check` and `hyperframes_snapshot` via `motionlab-engine` MCP (or run CLI inside `productions/<slug>/`):

```powershell
$hf = "../../node_modules/hyperframes/bin/hyperframes.mjs"
node $hf lint --json
node $hf check --json
node $hf snapshot --at 1,8,20,38,55,70
```

1. Resolve every `lint` and `check` error using the Self-Heal Error Map in [patterns.md](./references/patterns.md).
2. Inspect snapshot PNGs visually (`read_file` or returned `hyperframes_snapshot` images) for safe-box framing, phone-size legibility, UTF-8 glyphs, and caption contrast.
3. Render delivery master via backgrounded CLI (omit GPU flags on software hosts, `--gpu --browser-gpu --workers 2` on 16 GB Windows laptops, with `window.__timelines[id]` registered under `if (window.gsap)` on `hf-seek` scenes so workers never stall 45 s):
   ```powershell
   node $hf render --quality delivery --gpu --browser-gpu --workers 2 -o master.mp4
   ```
4. Verify full decode, stream specs, LUFS loudness, voice sync, and contact sheet via `verify_and_preview` MCP (or CLI):
   ```powershell
   ../../.venv/Scripts/python.exe ../../workflows/audits/verify_export.py master.mp4 --voice voice.wav --audio-mode voice_mix --sheet-out master_sheet.jpg --json-out master_qc.json
   ```
   Inspect `master_sheet.jpg` visually, then run the **Mode 2 (Instant Re-render Ready) cleanup** inside `productions/<slug>/`: keep `mix.wav` + editable source + `master.mp4` + QC/docs, and remove `.hyperframes/`, `.hf-snap/`, `voice.wav`, `sfx_mix.wav`, `mix.m4a`, `*_decode.log`, episode `AGENTS.md`/`CLAUDE.md`, unused `compositions/components/`, and any `0`-byte files.
