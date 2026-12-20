# MotionLab engine

MotionLab gives a coding agent the tools to turn a brief into an editable, narrated short. HyperFrames renders the timeline. Chatterbox generates speech on CUDA and Faster-Whisper aligns word timings on CPU; local checks cover layout, 3D placement, audio and the final MP4. The default is a portrait film up to 90 seconds at **1080 × 1920, 30 fps, H.264 and 48 kHz stereo AAC**.

## One-click setup on Windows x64

Double-click [setup.cmd](setup.cmd) in the checkout, or give a coding agent this single command from a new folder with Git available.

```powershell
git clone --depth 1 https://github.com/D-pum/motionlab-engine.git motionlab-engine && .\motionlab-engine\setup.cmd
```

Already cloned? Run `.\setup.cmd` at the root. It uses WinGet for missing Node.js or FFmpeg, installs Python environments (`.venv`, `.venv-chatterbox` when absent, and Blender/Sand3D), HyperFrames, both browsers, and checks all 13 MCP tools. Allow several GB of disk space and internet access. Windows may request approval for system packages.

Setup preserves existing projects and `.mcp.json`. Clients that discover project MCP servers may ask you to trust the new configuration. Any shell agent can start immediately with `.venv\Scripts\python.exe workflows\check_setup.py --init my-short`. Rerun setup after an interrupted download. Other platforms can use the manual steps below.

## Give this to your agent

> Use [D-pum/motionlab-engine](https://github.com/D-pum/motionlab-engine) on main. Read README.md and AGENTS.md first. On Windows run setup.cmd if needed. Check the local installation, then make a 25-second narrated short showing why a bicycle can coast while the pedals stay still. Keep the rear wheel visible as the rider stops pedalling. Choose a style from the boards, verify the explanation, and build the film in productions/coasting/. Inspect snapshots, render, verify the MP4 and return the local master, contact sheet, credits and editable source. Keep the production out of Git.

Replace the premise, length and slug. A premise alone is enough. This [raw README](https://raw.githubusercontent.com/D-pum/motionlab-engine/main/README.md) is a stable starting link for agents. A chat with read access can write a brief using the [brief guide](docs/GEMINI-ENGINE-SOP.md). Rendering requires a writable checkout, a shell, a browser runtime and access to the files. The MCP server runs locally over standard I/O. GitHub hosts the engine source.

**Already in a checkout?** Start at the repository root. Check `git status --short` before updating. On a clean main branch use `git pull --ff-only`. Reuse installed environments, refresh changed dependencies, run the setup check, and read the existing plan before resuming a project. Never scaffold over an existing film.

## 1. Manual installation

Windows x64 and PowerShell 7 are the tested path. Install Git, Node.js **22.19+** with npm, FFmpeg with ffprobe, and CPython **3.14** for the main environment. Install Python **3.11** for Chatterbox CUDA speech and **3.13** for Blender/Sand3D. The Windows Python launcher must see the selected versions. Run commands from the repository root unless shown otherwise.

```powershell
git clone --depth 1 https://github.com/D-pum/motionlab-engine.git
Set-Location motionlab-engine
$env:PYTHONUTF8 = '1'
py -3.14 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install -r requirements.txt
& $py -m playwright install chromium
npm ci
& $py tools/hw_profile.py --refresh
& $py workflows/check_setup.py
```

The last command checks Node, FFmpeg and ffprobe availability, runs the local HyperFrames CLI, opens headless Chromium, starts the real MCP server and checks all **13 tools**. It creates no film unless you pass `--init`. [Hardware detection](tools/hw_profile.py) writes `core/hwConfig.json` locally. Refresh it after moving the checkout or installing Blender. The first install and first render may download packages, browser binaries and fonts. An external HyperFrames skill and a global CLI are optional.

<details>
<summary>Linux and macOS shell equivalents for the base environment</summary>

Use the same Git clone URL, then run these inside the checkout. Hardware acceleration, browser packages and Blender wheels vary by platform. This path has not been tested on this release.

```sh
python3.14 -m venv .venv
py="$PWD/.venv/bin/python"
"$py" -m pip install -r requirements.txt
"$py" -m playwright install chromium
npm ci
"$py" tools/hw_profile.py --refresh
"$py" workflows/check_setup.py
```

On Linux, install the OS libraries required by Chromium if the launch check reports missing libraries. For optional environments use `python3.13 -m venv` and the environment's `bin/python` executable.

</details>

### Local narration (Chatterbox CUDA + Whisper CPU alignment)

Chatterbox (`base` variant by default) is MotionLab's local narration engine. Reproducible installation uses Python **3.11** with an NVIDIA CUDA GPU and the verified package pins in [tools/chatterbox/requirements.txt](tools/chatterbox/requirements.txt) (`torch==2.6.0+cu124`, `torchaudio==2.6.0+cu124`, `chatterbox-tts==0.1.7`, `faster-whisper==1.2.1`, `soundfile==0.14.0`, `resemble-perth==1.0.1`, `setuptools==80.9.0`, `numpy==1.26.4`). Leave an existing working `.venv-chatterbox` untouched; on a clean machine run:

```powershell
py -3.11 -m venv .venv-chatterbox
.\.venv-chatterbox\Scripts\python.exe -m pip install -r tools\chatterbox\requirements.txt
& $py workflows/check_setup.py --voice
```

*Note:* Keep `setuptools==80.9.0` for Perth watermarker compatibility (see [assets/voices/README.md](assets/voices/README.md)). Model weights (`ResembleAI/chatterbox`, optional `ResembleAI/chatterbox-turbo`, and `Systran/faster-whisper-small.en`) cache in the standard HuggingFace Hub cache on first use. Base uses its built-in voice by default; Turbo requires an explicit, permitted 5–10 s reference WAV (`--ref-wav`, never inferred automatically from files in `assets/voices/`). Running `workflows/check_setup.py` without `--voice` still passes on unvoiced installs with no speech runtime. Inline `[PAUSE ...s]` tags split cue IDs (`C01.1`, `C01.2`, ...) while preserving `parent_id` and grouped `parent_cues` spans in `voice_timings.json`. Legacy compatibility aliases under `tools/kokoro/` remain read-compatible only for historical provenance (`text_norm.py` and `make_captions.py` forward to `tools/text_norm.py` and `tools/make_captions.py`; Kokoro speech synthesis is retired).

With supplied narration, place a 48 kHz mono PCM `voice.wav` in the project and supply the transcript in `production-plan.json` under `narration.cues` (or supplied `words.json`). Use `skip_voice=true` so existing `voice.wav` (and any supplied `words.json`) is preserved, or pass `overwrite=true` only when intentionally replacing approved narration. For an unvoiced cut skip speech and captions, use the audited sound bed (`sfx_mix.wav`) and select `bed` in export QC.

### Optional ElevenLabs narration

Chatterbox handles narration by default. To enable ElevenLabs explicitly for a new production, use the project key created by `npx -y @elevenlabs/cli@latest onboard init` and install the optional dependencies.

```powershell
.venv/Scripts/python.exe -m pip install -r requirements-elevenlabs.txt
```

Call the MotionLab MCP tool `generate_voice_and_captions` with `provider="elevenlabs"`. Pass an ElevenLabs voice ID in `voice` (optional `speed` in `[0.7, 1.2]`) or omit it to use ElevenLabs' default voice (`George`). You can also generate the narration from the shell:

```powershell
.venv/Scripts/python.exe tools/make_voice.py productions/my-new-short --provider elevenlabs
```

The provider uses Eleven Multilingual v2 to honor the requested speaking speed and reads `ELEVENLABS_API_KEY` from the process environment or the ignored project `.env`. It sends the new production's cue text to ElevenLabs, writes 48 kHz mono PCM and cue timings, and preserves `pause_after` as silence. A production with existing narration, word timings or a mix cannot be overwritten by the ElevenLabs provider. [ElevenLabs Text to Speech documentation](https://elevenlabs.io/docs/eleven-api/guides/how-to/text-to-speech/migrate-from-openai)

### AE-style motion and camera

New episodes include [core/aeMotion.js](core/aeMotion.js), a seek-safe virtual camera with steep motion curves, shot push, parallax, cut punches and lightweight transition blur/flash. [Camera integration and examples](docs/AE-MOTION.md).

### 3D visual refinement

For applicable physical scenes, the [visual refinement framework](docs/VISUAL-REFINEMENT.md) covers shot-specific refinement, [core/studioStage.js](core/studioStage.js) default lighting (with Aloof Desk baked lightmap adoption deferred), [core/visualRefinement.js](core/visualRefinement.js) surface/dust helpers, [core/poissonPlacement.js](core/poissonPlacement.js) seeded minimum-distance XZ placement (`samplePoissonXZ`), UV readiness checks ([Material readiness and UV audit](docs/VISUAL-REFINEMENT.md#material-readiness-and-uv-audit)), `540×960` visual preflight previews alongside full-resolution snapshot or decoded-frame review, and matched render benchmarks.

### Optional 3D

Use native HTML, CSS, SVG or Canvas for flat scenes. [Three.js camera](core/cameraRig.js) and [studio lighting](core/studioStage.js) support live WebGL scenes. For custom models or EEVEE clips install the separate [Blender and Sand3D environment](workflows/sand3d/README.md).

```powershell
py -3.13 -m venv tools/sand3d/.venv
tools/sand3d/.venv/Scripts/python.exe -m pip install -r workflows/sand3d/requirements.txt
& $py tools/hw_profile.py --refresh
```

## 2. Connect an agent

Register a **stdio** server in the client's MCP settings. Example for clients using `mcpServers` JSON, replacing both absolute paths with your own. Use the root Python even for voice or Blender calls. The server selects the appropriate interpreter for each job.

```json
{
  "mcpServers": {
    "motionlab-engine": {
      "command": "C:/work/motionlab-engine/.venv/Scripts/python.exe",
      "args": ["C:/work/motionlab-engine/workflows/mcp_server.py"],
      "env": { "PYTHONUTF8": "1" }
    }
  }
}
```

Restart the client and list the tools. The client must inherit a PATH with Node, ffmpeg and ffprobe. Paths in tool arguments resolve from the repository root. Use a trusted local client and inspect scripts before executing them. `build_3d_asset` runs Python code. Keep stdio local.

## 3. Build the first film

Follow the canonical workflow and contracts in [AGENTS.md](AGENTS.md), opening [motionlab-director](.agents/skills/motionlab-director/SKILL.md) and [motionlab-hyperframes](.agents/skills/motionlab-hyperframes/SKILL.md) (plus specialist guides only when a shot needs research, 3D, or EEVEE). The example calls below use `productions/coasting`:

| Stage | MCP tool and example arguments | What the tool does |
| --- | --- | --- |
| Scaffold | `init_episode {"slug":"coasting","title":"Why a bicycle coasts","style":"lemo/flow-field"}` | Scaffolds the neutral 4-lane starter (`index.html`, `compositions/s01_scene.html`, optional `sound.py`), resolves registered style IDs through `tools/style_registry.py` (`style_id`/`style_version`/`style_recipe`), auto-enables `include_3d=true` for `tier2a` presets (`3d/low-poly-world`, `3d/data-city`, `3d/particle-morph`), strips upstream `_shared/AGENTS.md`/`CLAUDE.md` copies (preserving custom authored episode docs), provisions shared `core/` modules (`stylePrimitives.js`, `core/presets3d/`), localizes GSAP (`./assets/gsap.min.js`), and writes [production plan](templates/production-plan.json). Default is portrait (`1080×1920`, voiced, 2D); optional flags: `"orientation":"landscape"`, `"voiced":false`, `"include_sound":false`, `"include_3d":true`. (`tools/engine_router.py` provisions `core/` for CLI-created episodes without localizing GSAP.) |
| Research | `resize_media {"target_path":"productions/coasting/assets/media","max_edge":1600}` | Resizes verified open-license photos to display bounds (`<= 1600 px`). |
| Narration | `generate_voice_and_captions {"production_dir":"productions/coasting"}` | Synthesizes 48 kHz `voice.wav`, `voice_timings.json` (preserving `parent_id` and `parent_cues` across `[PAUSE ...s]`), Whisper-aligned `words.json`, and `compositions/captions.html` via Chatterbox Base default (optional `variant="turbo"` + explicit approved `ref_wav`, `exaggeration`, `cfg_weight`, `lead_s`, `broadcast_eq`, or opt-in `provider="elevenlabs"`, or `skip_voice=true`). Refuses to overwrite existing narration unless `overwrite=true`. |
| Optional model | `build_3d_asset {"script_path":"productions/coasting/assets/wheel.py"}` | Runs a Sand3D/`bpy` builder and exports its `.glb` beside it. |
| Early review | `visual_preflight {"target_path":"productions/coasting/index.html","duration":5}` | Captures three `540×960` phone-size preview frames, strip, and report (use `mode="blender"` for EEVEE scripts; use `hyperframes_snapshot` or decoded frames for `1080×1920` review). |
| Live 3D | `audit_3d_scene {"scene_path":"productions/coasting/compositions/wheel.html","duration":5}` | Audits `window.MOTIONLAB_3D_AUDIT`, writes `audit_3d_<scene-stem>.json`, and reports diagnostic `material_warnings` ([UV audit](docs/VISUAL-REFINEMENT.md#material-readiness-and-uv-audit)). Pass `duration` when auditing an undated draft/scaffold. |
| Sound | `audit_audio {"audio_path":"productions/coasting/sfx_mix.wav","mode":"bed"}` | Verifies bed or combined `mix.wav` (`mode="voice_mix"`) loudness and true peak. |
| Checks | `hyperframes_check {"production_dir":"productions/coasting"}` | Validates tier routing, determinism, lint, and runtime layout. |
| Frames | `hyperframes_snapshot {"production_dir":"productions/coasting","at":"0,4,12"}` | Captures full-resolution PNGs for visual inspection. |
| Render | `hyperframes_render {"production_dir":"productions/coasting","quality":"delivery"}` | Renders MP4 (prefer backgrounded local CLI for long delivery renders). |
| Export QC | `verify_and_preview {"video_path":"productions/coasting/master.mp4","voice_path":"productions/coasting/voice.wav","audio_mode":"voice_mix"}` | Runs `verify_export.py` (`-xerror` full decode, `yuv420p` + `48 kHz` stereo check, lit frame 0, full-duration `blackdetect`, EOF-closed `freezedetect`, automatic caption-band isolation or `visual_video`, truncation guard, bounded `qc_exceptions`, fresh contact sheet) and writes `master_qc.json` + `master_sheet.jpg`. |
| Publish bundle / Extras | `export_publish_bundle {"episode_dir":"productions/coasting","clean_mp4":true,"srt":true,"cover":true,"post_copy":true}` | Exports either the default 3-file publish bundle (`<Stem>.mp4`, `<Stem>.png`, `<Stem>.txt`) under `exports/<Safe_Title>/` or strictly requested opt-in deliverables: caption-free `clean_mp4` rendered via isolated HyperFrames stage (`[data-track-kind="captions"]` disabled), UTF-8 `.srt`, lit safe-zone `.png` cover, and user-edit-preserving `.txt` copy. |
| Patch segment | `patch_segment {"production_dir":"productions/coasting","start_sec":4,"end_sec":8}` | Re-renders only the keyframe-aligned window when duration/specs are unchanged, splices via `-c:v copy`, preserves `<stem>.prepatch.mp4`, and requires subsequent `verify_and_preview` QC. |

### One-command workflows & visual style gallery

In Antigravity IDE, slash commands map natively to workspace skills under `.agents/skills/<name>/SKILL.md` (standalone `gemini`/`agy` shell binaries are not assumed):

- **`/make-video <prompt>`** — 2D/editorial single short; auto-ranks styles from [styles-data.json](docs/style-library/styles-data.json) or locks an explicit ID (`mm/*`, `lemo/*`, `anidoodle/*`, `huashu/*`, `motionforge/*`, legacy Lemo slugs), supports portrait/landscape, duration, unvoiced cuts, `--review-stop script|voice|representative`, and `--resume-slug`.
- **`/make-series <prompt>`** — Sequential multi-episode production (`series-manifest.json`), verifying each episode before advancing and reusing completed outputs on resume.
- **`/make-3d <prompt>`** — Live Three.js (`tier2a`) explainer using `3d/data-city`, `3d/low-poly-world`, or `3d/particle-morph` (`core/presets3d/`) with strict input validation and `audit_3d_scene` gating.
- **`/make-ad <prompt>`** — Grounded launch spot with continuous motion and optional opt-in extras (`clean_mp4`, `srt`, `cover`, `post_copy`).

Shell equivalent via [tools/produce_workflow.py](tools/produce_workflow.py):

```powershell
& .venv\Scripts\python.exe tools/style_registry.py list --shortlisted
& .venv\Scripts\python.exe tools/style_registry.py rank --topic "monetary history paper scroll"
& .venv\Scripts\python.exe tools/produce_workflow.py --mode video --request "20s contrail explainer in lemo/flow-field style"
```

Open [docs/style-library/index.html](docs/style-library/index.html) offline in a browser to filter all **106 indexed styles** (`Approved 40 Pack`, `Indian Storytelling`, `Explainer & Documentary`, `3D Presets`, `Legacy Lemo 66`, plus dynamic category filters).

**Authoring summary:** The starter is an editable baseline; the agent authors the script, visuals, and `sound.py` using the contracts in [AGENTS.md](AGENTS.md) and the role skills:

1. Select style(s) from [tools/style_registry.py](tools/style_registry.py) / [styles-data.json](docs/style-library/styles-data.json) + [Style DNA Library](docs/style-library/index.html), read each chosen `docs/style-library/recipes/<source>/<slug>.md` or `vendor/lemo-opuscar/styles/<slug>/STYLE.md` once, and record the `style_id`, `style_version`, `style_recipe`, optional bounded `qc_exceptions` (`kind`, `start`, `end`, `reason`, plus `reviewed: true` & `reviewer` on holds), Hook Brief, Persistent Subject, shots, and per-shot `tier` (`tier1`/`tier2a`/`tier2b`) in `production-plan.json` (plus `FACTS.md`/`CREDITS.md` via [research guide](.agents/skills/motionlab-research-media/SKILL.md) when needed).
2. Write UTF-8 `voice_cues.json` (`[{"id":"C01","text":"...","pause_after":0.3}]`) and generate voice/captions, locking `output.duration_s`, `#root[data-duration]`, and `sound.py DURATION` to the measured cue end + tail.
3. Build scenes in `index.html` and `compositions/` following [patterns.md](.agents/skills/motionlab-hyperframes/references/patterns.md), reuse named registry blocks/components via the pinned CLI when helpful, and compose `sound.py` from [sound-template.md](.agents/skills/motionlab-audio-voice/references/sound-template.md).
4. Validate routing and core helpers with `tools/engine_router.py` (for CLI-created episodes, localize GSAP separately; `hyperframes_check` validates routing without modifying `core/`). Consult [visual refinement examples](docs/VISUAL-REFINEMENT.md#existing-production-examples) before writing custom 3D effects.

## 4. Shell workflow and long renders

PowerShell alternative for an agent with shell access. Run each block at the indicated stage. Skip the creation line if MCP has already created the project. The setup checker can call the server directly without client configuration.

```powershell
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$hf = (Resolve-Path node_modules/hyperframes/bin/hyperframes.mjs).Path
$p = "productions/coasting"
& $py workflows/check_setup.py --init coasting
# Write the plan and voice_cues.json before continuing.
& $py tools/make_voice.py $p
# tools/make_voice.py writes Chatterbox voice.wav, voice_timings.json, and Whisper words.json directly.
# Only run tools/make_captions.py when aligning external voice.wav or ElevenLabs output without words.json.
& $py .agents/skills/motionlab-hyperframes/scripts/build_captions_html.py $p --normalize-display
```

After writing the scenes and sound script, run the checks below. Stop on errors. Inspect the snapshots before rendering. Choose snapshot times within the film.

```powershell
& $py tools/engine_router.py $p   # provisions shared core/ modules; localize GSAP separately if scaffolded directly via hyperframes init
& $py "$p/sound.py"
& $py workflows/audits/audit_audio.py "$p/sfx_mix.wav" --mode bed --json-out "$p/bed-audit.json"
& $py workflows/audits/audit_audio.py "$p/mix.wav" --mode voice_mix --json-out "$p/voice-mix-audit.json"
& $py tools/determinism_check.py $p --skip-hf-check
Push-Location $p
node $hf lint --json
node $hf check --json
node $hf snapshot --at 0,4,12
Pop-Location
```

```powershell
Push-Location $p
node $hf render --quality delivery --fps 30 --workers 2 -o master.mp4
Pop-Location
& $py workflows/audits/verify_export.py "$p/master.mp4" --audio-mode voice_mix --voice "$p/voice.wav" --sheet-out "$p/master_sheet.jpg" --json-out "$p/master_qc.json"
```

Use `--workers 1 --no-browser-gpu` on low-memory or software-only hosts. Add `--gpu --browser-gpu` on supported machines. For long jobs, run the render as a background process in the episode directory and wait for exit code zero before QC. If the export fails, check the plan duration, frame count, audio sample rate and voice offset in the report.

## Delivery and updates

Deliver `master.mp4`, editable source, `mix.wav`, plan, sources, credits, contact sheet, and QC/audit reports, running the Mode 2 cleanup in [AGENTS.md](AGENTS.md) after QC passes. Preserve older productions; for authorized revisions on an existing slug, use MCP `patch_segment` (or `tools/patch_segment.py`) when duration and stream specs are unchanged (preserving `<stem>.prepatch.mp4` and re-running `verify_and_preview` / `verify_export.py`), or a full re-render if duration/specs change.

Productions, render outputs, model files, virtual environments, caches, branding and local hardware settings are ignored. Keep credentials outside Git. Before publishing engine changes review `git diff --cached --stat` and ensure `git ls-files -- productions episodes deliverables renders` is empty. See [verification notes](docs/BACKUP-VERIFICATION.md), [sources and licensing](SOURCES.md) and [upstream revisions](UPSTREAMS.json).
