# MotionLab engine

MotionLab gives a coding agent the tools to turn a brief into an editable, narrated short. HyperFrames renders the timeline. Kokoro generates speech, the caption tools time the words, and local checks cover layout, 3D placement, audio and the final MP4. The default is a portrait film up to 90 seconds at **1080 × 1920, 30 fps, H.264 and 48 kHz stereo AAC**.

## One-click setup on Windows x64

Double-click [setup.cmd](setup.cmd) in the checkout, or give a coding agent this single command from a new folder with Git available.

```powershell
git clone --depth 1 https://github.com/D-pum/motionlab-engine.git motionlab-engine && .\motionlab-engine\setup.cmd
```

Already cloned? Run `.\setup.cmd` at the root. It uses WinGet for missing Node.js or FFmpeg, installs Python environments, HyperFrames, both browsers, Kokoro models and Blender/Sand3D, then checks all 11 MCP tools. Allow several GB of disk space and internet access. Windows may request approval for system packages.

Setup preserves existing projects and `.mcp.json`. Clients that discover project MCP servers may ask you to trust the new configuration. Any shell agent can start immediately with `.venv\Scripts\python.exe workflows\check_setup.py --init my-short`. Rerun setup after an interrupted download. Other platforms can use the manual steps below.

## Give this to your agent

> Use [D-pum/motionlab-engine](https://github.com/D-pum/motionlab-engine) on main. Read README.md and AGENTS.md first. On Windows run setup.cmd if needed. Check the local installation, then make a 25-second narrated short showing why a bicycle can coast while the pedals stay still. Keep the rear wheel visible as the rider stops pedalling. Choose a style from the boards, verify the explanation, and build the film in productions/coasting/. Inspect snapshots, render, verify the MP4 and return the local master, contact sheet, credits and editable source. Keep the production out of Git.

Replace the premise, length and slug. A premise alone is enough. This [raw README](https://raw.githubusercontent.com/D-pum/motionlab-engine/main/README.md) is a stable starting link for agents. A chat with read access can write a brief using the [brief guide](docs/GEMINI-ENGINE-SOP.md). Rendering requires a writable checkout, a shell, a browser runtime and access to the files. The MCP server runs locally over standard I/O. GitHub hosts the engine source.

**Already in a checkout?** Start at the repository root. Check `git status --short` before updating. On a clean main branch use `git pull --ff-only`. Reuse installed environments, refresh changed dependencies, run the setup check, and read the existing plan before resuming a project. Never scaffold over an existing film.

## 1. Manual installation

Windows x64 and PowerShell 7 are the tested path. Install Git, Node.js **22.19+** with npm, FFmpeg with ffprobe, and CPython **3.14** for the main environment. Install **3.13** alongside it for local speech or Blender. The Windows Python launcher must see the selected versions. Run commands from the repository root unless shown otherwise.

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

The last command checks Node, FFmpeg and ffprobe availability, runs the local HyperFrames CLI, opens headless Chromium, starts the real MCP server and checks all **11 tools**. It creates no film unless you pass `--init`. [Hardware detection](tools/hw_profile.py) writes `core/hwConfig.json` locally. Refresh it after moving the checkout or installing Blender. The first install and first render may download packages, browser binaries and fonts. An external HyperFrames skill and a global CLI are optional.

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

### Local narration

Install once for voiced work. The [Kokoro model-files-v1.0 release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) provides the two files used here, about 354 MB combined. Keep them local. The check hashes both before use.

```powershell
py -3.13 -m venv tools/kokoro/.venv
$voice = (Resolve-Path tools/kokoro/.venv/Scripts/python.exe).Path
& $voice -m pip install -r tools/kokoro/requirements.txt
$base = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0'
foreach ($name in 'kokoro-v1.0.onnx','voices-v1.0.bin') {
    $path = Join-Path 'tools/kokoro' $name
    if (!(Test-Path -LiteralPath $path)) { Invoke-WebRequest "$base/$name" -OutFile $path }
}
& $py workflows/check_setup.py --voice
```

With supplied narration, place a 48 kHz mono PCM `voice.wav` in the project and supply the transcript in `production-plan.json` under `narration.cues`. Use `skip_voice=true` and remove stale generated timings from the working copy when the recording changes. Word timings are estimated. Check difficult names and pauses against the recording. For an unvoiced cut skip speech and captions, use the audited sound bed and select `bed` in export QC.

### Optional ElevenLabs narration

Kokoro handles narration by default. To enable ElevenLabs for a new production, use the project key created by `npx -y @elevenlabs/cli@latest onboard init` and install the optional dependencies.

```powershell
.venv/Scripts/python.exe -m pip install -r requirements-elevenlabs.txt
```

Call the MotionLab MCP tool `generate_voice_and_captions` with `provider="elevenlabs"`. Pass an ElevenLabs voice ID in `voice` or omit it to use George. You can also generate the narration from the shell.

```powershell
.venv/Scripts/python.exe tools/kokoro/make_voice.py productions/my-new-short --provider elevenlabs
```

The provider uses Eleven Multilingual v2 to honor the requested speaking speed and reads `ELEVENLABS_API_KEY` from the process environment or the ignored project `.env`. It sends the new production's cue text to ElevenLabs, writes 48 kHz mono PCM and cue timings, and preserves `pause_after` as silence. A production with existing narration, word timings or a mix cannot be overwritten by the ElevenLabs provider. [ElevenLabs Text to Speech documentation](https://elevenlabs.io/docs/eleven-api/guides/how-to/text-to-speech/migrate-from-openai)

### AE-style motion and camera

New episodes include [core/aeMotion.js](core/aeMotion.js), a seek-safe virtual camera with steep motion curves, shot push, parallax, cut punches and lightweight transition blur/flash. [Camera integration and examples](docs/AE-MOTION.md).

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

Read [AGENTS.md](AGENTS.md), the [director skill](.agents/skills/motionlab-director/SKILL.md) and [directing notes](docs/DIRECTOR-NOTES.md). Open only the references needed for the brief. Pick a unique slug. The following calls use the same example folder throughout.

| Stage | MCP tool and example arguments | What the agent does |
| --- | --- | --- |
| Scaffold | `init_episode {"slug":"coasting","title":"Why a bicycle coasts"}` | Creates the HyperFrames starter and [production plan](templates/production-plan.json). Default orientation is portrait. Pass `"orientation":"landscape"` for 1920 × 1080. |
| Research | `resize_media {"target_path":"productions/coasting/assets/media","max_edge":1600}` | If using photos, verify rights and save sources and credits before resizing local copies. |
| Narration | `generate_voice_and_captions {"production_dir":"productions/coasting","voice":"bm_george","speed":1.1}` | Write cues first. Read `voice_timings.json` and `words.json`, then mount `compositions/captions.html`. |
| Optional model | `build_3d_asset {"script_path":"productions/coasting/assets/wheel.py"}` | Author a Blender builder and export its GLB beside it. |
| Early review | `visual_preflight {"target_path":"productions/coasting/index.html","duration":5}` | Inspect three sample frames. For an EEVEE script use `mode="blender"`. |
| Live 3D | `audit_3d_scene {"scene_path":"productions/coasting/compositions/wheel.html","duration":5}` | Expose `window.MOTIONLAB_3D_AUDIT` and fix scale, grounding, occlusion and seek errors. |
| Sound | `audit_audio {"audio_path":"productions/coasting/sfx_mix.wav","mode":"bed"}` | Repeat with `mix.wav` and `voice_mix` for narration. |
| Checks | `hyperframes_check {"production_dir":"productions/coasting"}` | Fix determinism, lint, layout and runtime failures. |
| Frames | `hyperframes_snapshot {"production_dir":"productions/coasting","at":"0,4,12"}` | Inspect readable text, caption clearance, movement and joins. Request small batches. |
| Render | `hyperframes_render {"production_dir":"productions/coasting","quality":"delivery"}` | For long renders use the CLI below to avoid an MCP timeout. |
| Export | `verify_and_preview {"video_path":"productions/coasting/master.mp4","voice_path":"productions/coasting/voice.wav","audio_mode":"voice_mix"}` | Read `master_qc.json` and inspect `master_sheet.jpg` and sampled frames before delivery. |

**Authoring is the agent's job.** The starter contains a placeholder. These tools do not turn a title into finished scenes on their own.

1. Choose the hook, persistent subject and ending. Read the [script guide](.agents/skills/video-scriptwriting/SKILL.md) and [hook examples](docs/The%20Hook%20Book.md). Browse [66 indexed styles](docs/style-library/styles-data.json) and [visual boards](docs/style-library/boards), then read the chosen `vendor/lemo-opuscar/styles/<slug>/STYLE.md`. Record shots, timings, style and hero sizes in the plan. Follow the [research guide](.agents/skills/motionlab-research-media/SKILL.md) for `FACTS.md` and `CREDITS.md`.
2. Write UTF-8 `productions/coasting/voice_cues.json`. The generator uses this first, then falls back to `narration.cues` in the plan. Preserve approved wording. Defaults are British `bm_george` at 1.10×, with `bf_isabella` and `am_michael` also available.

```json
[
  {"id":"C01","text":"The pedals stop. The wheel keeps turning.","pause_after":0.3},
  {"id":"C02","text":"Listen for the click inside the hub.","pause_after":0}
]
```

3. Use the recorded cue boundaries to set shot lengths. Set `output.duration_s`, the root timeline and the audio duration to the same value, including the ending. Replace the placeholder in `index.html` using the [four-lane layout](.agents/skills/motionlab-hyperframes/references/patterns.md). Keep only one root HTML entry point. Register seekable timelines, use local assets and inspect the first frame. Reserve the caption band at y=1180–1350, with 118 px left and 210 px right clearance on portrait video.
4. Write episode-local `sound.py` with the [sound template](.agents/skills/motionlab-audio-voice/references/sound-template.md) and [audio guide](.agents/skills/motionlab-audio-voice/SKILL.md). Compose real music or effects in the empty functions. Target −43 LUFS ±1.5 and ≤−22 dBTP for the bed, −16 LUFS ±1.5 and ≤−1.5 dBTP for the voice mix. Keep the verified bed at its own level under the voice.
5. Check the [HyperFrames workflow](.agents/skills/motionlab-hyperframes/SKILL.md) and [3D guide](.agents/skills/motionlab-3d-asset-associate/SKILL.md) as needed. Assign `tier1`, `tier2a` or `tier2b` in each shot's `tier` field for native, Three.js or EEVEE work. `tools/engine_router.py` validates the plan and copies shared 3D helpers for live scenes.

## 4. Shell workflow and long renders

PowerShell alternative for an agent with shell access. Run each block at the indicated stage. Skip the creation line if MCP has already created the project. The setup checker can call the server directly without client configuration.

```powershell
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$hf = (Resolve-Path node_modules/hyperframes/bin/hyperframes.mjs).Path
$p = "productions/coasting"
& $py workflows/check_setup.py --init coasting
# Write the plan and voice_cues.json before continuing.
tools/kokoro/.venv/Scripts/python.exe tools/kokoro/make_voice.py $p --voice bm_george --speed 1.10
& $py tools/kokoro/make_captions.py $p
& $py .agents/skills/motionlab-hyperframes/scripts/build_captions_html.py $p --normalize-display
```

After writing the scenes and sound script, run the checks below. Stop on errors. Inspect the snapshots before rendering. Choose snapshot times within the film.

```powershell
& $py tools/engine_router.py $p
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

Deliver the local `master.mp4`, editable project, `mix.wav`, plan, sources, credits, contact sheet and reports. Follow the cleanup instructions in [AGENTS.md](AGENTS.md) only after QC. Preserve previous films. For revisions, reopen the same slug, read the plan and reports, then rerun the affected checks.

Productions, render outputs, model files, virtual environments, caches, branding and local hardware settings are ignored. Keep credentials outside Git. Before publishing engine changes review `git diff --cached --stat` and ensure `git ls-files -- productions episodes deliverables renders` is empty. See [verification notes](docs/BACKUP-VERIFICATION.md), [sources and licensing](SOURCES.md) and [upstream revisions](UPSTREAMS.json).
