---
name: motionlab-hyperframes
description: >-
  Build, verify, and deliver MotionLab 2D, editorial, and hybrid 2D+3D Shorts
  in HyperFrames (the sole MotionLab engine). Use when creating or editing any
  production under productions/<slug>/, bridging MotionLab voice/captions/audio
  and 3D spatial audit contracts with the HyperFrames CLI.
---

# MotionLab HyperFrames Production

Follow [AGENTS.md](../../../AGENTS.md) for the canonical 3-step loop, safe-zone limits, audio LUFS targets, and Mode 2 cleanup, and use [patterns.md](./references/patterns.md) for copy-ready 4-lane skeletons, Three.js `hf-seek`, Blender `<video>` lanes, pixel-canvas rules, and the Self-Heal Error Map.

## Tool Routing & Upstream Skill Overrides

- **MCP + pinned local CLI (`0.10.42`):** Prefer `motionlab-engine` MCP tools (`init_episode`, `generate_voice_and_captions`, `hyperframes_check`, `hyperframes_snapshot`, `audit_3d_scene`, `audit_audio`, `patch_segment`, `verify_and_preview`). For direct commands or long `--quality delivery` MP4 encodes, always run the repo-pinned CLI:
  ```powershell
  node "node_modules/hyperframes/bin/hyperframes.mjs" <command>          # from repo root
  node "../../node_modules/hyperframes/bin/hyperframes.mjs" <command>    # from productions/<slug>/
  ```
- **Upstream HyperFrames skills:** Reuse upstream/global HyperFrames skills (`/hyperframes`, `/hyperframes-cli`, `/hyperframes-registry`, `/media-use`, `/style-sampling`, `/figma`) strictly for composition techniques and registry ideas, executing them under MotionLab's pinned CLI and contract:
  - **Never** run `<SKILLS>/hyperframes/scripts/plugin-cli.mjs`, bare `npx hyperframes`, `--cli-version latest`, usage beacons (`events`), `skills update`, or `upgrade` (those bypass `0.10.42` in `package.json`).
  - **Never** adopt upstream `1920×1080` defaults, drop VO/Stickman captions unless an unvoiced cut was requested, pause at `hyperframes preview`, emit desktop-app ("Framey" / `open` / `catch-up`) prompts, or route renders to `cloud`/`lambda`/`cloudrun` unless the user explicitly requests them. Preserve any user-requested review stop.

## Local Registry Workflow (`catalog` & `add`)

Before hand-coding named transitions, overlays, or charts, search the HyperFrames registry (`452` indexed items) using the pinned CLI—never download an entire category or tag by default:

```powershell
node "node_modules/hyperframes/bin/hyperframes.mjs" catalog --query "<english move>" --type block --json
node "node_modules/hyperframes/bin/hyperframes.mjs" add <exact-item-name> --dir "productions/<slug>" --no-clipboard --json
```

- **Pinning & resolution:** `productions/<slug>/hyperframes.json` configures `registry` (`https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry`) and install paths (`compositions/`, `compositions/components/`, `assets/`). `add` fetches named item files over HTTPS (while `catalog` searches cached manifests offline), updates `hyperframes.json` (`registryItems`), and records SHA-256 checksums in `hyperframes.lock.json` so local edits are preserved unless `--force` is passed.
- **Pass exact item names only** (never a bare tag like `add captions`, which pulls all items with that tag), adapt installed markup for MotionLab's `1080×1920` safe-box, zero CDN fetches, and guarded `window.__timelines`, and remove unused `compositions/components/` during Mode 2 cleanup.

## Step 1: Scaffold & Lock Timing

1. Scaffold `productions/<slug>/` via `motionlab-engine` MCP (`init_episode(slug=..., style=...)`, which resolves registered style IDs through `tools/style_registry.py` into `style_id`/`style_version`/`style_recipe` while preserving legacy `format`, auto-enables `include_3d=true` for `tier2a` presets unless overridden, strips upstream `_shared/AGENTS.md`/`CLAUDE.md` copies while preserving custom authored episode docs, provisions `core/` including `stylePrimitives.js` + local `./assets/gsap.min.js`, and writes the neutral 4-lane `index.html`, `compositions/s01_scene.html`—or Three.js `tier2a` starter scaffold—and optional `sound.py`). CLI `init productions/<slug> --skip-skills --non-interactive --resolution portrait` still requires `tools/engine_router.py`, manual GSAP localization, and deleting upstream `_shared` `AGENTS.md`/`CLAUDE.md` copies.
   - `build_captions_html.py` uses offline bundled HyperFrames font families by default (zero remote `fonts.googleapis.com` links) and accepts `--font-family` / `--font-file` for explicit local `@font-face` fonts under `assets/fonts/`.
2. Generate `voice.wav`, `voice_timings.json`, `words.json`, and `compositions/captions.html` via `generate_voice_and_captions` and build audio via [motionlab-audio-voice](../motionlab-audio-voice/SKILL.md).
3. Derive `index.html` scene `data-start` / `data-duration` from `voice_timings.json`, locking `#root[data-duration]` and `sound.py DURATION` to `last_cue_end + tail`.

## Step 2: Build, Composition Contract & Specialist Branches

- **4-lane root & contract:** Follow [patterns.md](./references/patterns.md) (`Lane 1` `graphics`, `Lane 2` transitions, `Lane 3` `captions`, `Lane 4` `audio`). Keep `#root { position: absolute; inset: 0; overflow: hidden; }` inside `<template>`, use `gsap.fromTo(...)` (never `from(...)`), register `window.__timelines[id] = tl` last, zero `Date.now()` / unseeded `Math.random()` / `repeat: -1` / runtime network fetches, keep continuous motion (`1–2 s` state shifts, literal `STYLE.md` execution, no generic SaaS boxes), and keep all edits explicit UTF-8.
- **2D (`tier1`) vs. 3D (`tier2a` / `tier2b`):** For 2D beats, stay in native HTML/CSS/GSAP/Canvas + `core/aeMotion.js`. Only when a shot earns physical 3D:
  1. Provision `core/` + local Three.js (`0.187.0`) via `init_episode` or `tools/engine_router.py` (older episodes keep frozen `core/` copies; `engine_router.py` does not localize GSAP) and author `.glb` heroes or `BLENDER_EEVEE` clips per [motionlab-3d-asset-associate](../motionlab-3d-asset-associate/SKILL.md).
  2. Drive Three.js scenes from absolute `hf-seek` time using `core/studioStage.js` default lighting (`Aloof Desk` lightmap deferred), `window.MOTIONLAB_3D_AUDIT.assets`/`getAssets(t)`, `.needsUpdate = true` on mutated buffers, and `samplePoissonXZ` (`core/poissonPlacement.js`) where organic scatter is needed.
  3. Run `audit_3d_scene` (writing `audit_3d_<scene-stem>.json`) before rendering, resolving actionable `material_warnings` on UV-mapped materials while preserving both untextured/map-free materials and textured stylized models (see [Material readiness and UV audit](../../../docs/VISUAL-REFINEMENT.md#material-readiness-and-uv-audit)).
  4. For refinement passes, follow [VISUAL-REFINEMENT.md](../../../docs/VISUAL-REFINEMENT.md), inspect `visual_preflight` `540×960` phone-size previews (saving each `report_path`/`strip_path` reference), inspect full-resolution `hyperframes_snapshot` captures or decoded frames for `1080×1920` review, and benchmark costly effects with matched settings.

## Step 3: Verify, Render, Deliver & Patch

1. Run `hyperframes_check` + `hyperframes_snapshot` (or inside `productions/<slug>/`: `node $hf lint --json`, `node $hf check --json`, `node $hf snapshot --at ...`), fixing errors via the Self-Heal Error Map in [patterns.md](./references/patterns.md) and inspecting full-resolution snapshots visually.
2. Render delivery MP4 via backgrounded CLI inside `productions/<slug>/` (`--gpu --browser-gpu --workers 2` on supported 16 GB Windows hosts, omitting GPU flags on software hosts; register guarded `window.__timelines[id]` under `if (window.gsap)` on `hf-seek` scenes):
   ```powershell
   node "../../node_modules/hyperframes/bin/hyperframes.mjs" render --quality delivery --gpu --browser-gpu --workers 2 -o master.mp4
   ```
3. Run `verify_and_preview` (or `verify_export.py` — validates `-xerror` decode, `yuv420p`, `48 kHz` stereo, lit frame 0, full-duration `blackdetect`, EOF-closed `freezedetect`, automatic caption-band isolation or `--visual-video`, narration truncation, narrow `qc_exceptions` with reviewed holds, and fresh contact sheets), inspect `master_sheet.jpg`, optionally export opt-in deliverables via `export_publish_bundle` (`clean_mp4` rendered cleanly with `[data-track-kind="captions"]` disabled in an isolated stage, UTF-8 `srt`, `cover`, `post_copy`), and perform Mode 2 cleanup per [AGENTS.md](../../../AGENTS.md).
4. **Authorized revisions (`patch_segment`):** When duration, resolution, and fps remain unchanged, call `patch_segment` (or `tools/patch_segment.py`) to align `[start_sec, end_sec]` outward to keyframes, re-render that window (software default for GOP alignment), splice via `-c:v copy` (re-muxing `mix.wav`), preserve `<stem>.prepatch.mp4` after `-xerror` decode verification, and re-run `verify_and_preview` + contact-sheet inspection before clearing the backup.
