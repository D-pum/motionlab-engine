# Reconquista Viz3D workflow

[Project gates and approval stops](../../AGENTS.md) govern this stage. Run commands from the repository root. Open only the section for the current task.

## Set up the episode

Set `$film = 'productions/<your-slug>'` to a new directory. Create it, then copy the two JSON templates into it. Keep the plan and checkpoint together.

```powershell
New-Item -ItemType Directory -Path $film -ErrorAction Stop
Copy-Item templates/production-plan.json, templates/production-state.json -Destination $film
```

Fill the plan's `output.duration_s` in seconds. Key each hero in `assets` by the exact stage registration name. Example shape for one asset: `"wheel": {"min_m": [0.89, 0.89, 0.11], "max_m": [0.91, 0.91, 0.13]}`. Replace example values with the asset's physical bounds in W, H, D order. Give each narrated cue `start_s`, `end_s` and exact `text`. Give each shot a stable ID, frame range and the Director's shot decisions. Use IDs to request or apply revisions.

In `production-state.json`, keep each approval as the user decision, gate, reviewed revision and report path. Set the gate status to `awaiting_approval` when the review files are ready and to `blocked` for a missing required input. On approval update `last_approved`, retain the corresponding entry in `approvals`, and clear accepted deltas. Increment the revision when reviewed work changes. Mark affected approvals stale until the new evidence is reviewed. Keep full reports per revision (for example `gate3-r2.md`), with working relative links. Use distinct output filenames for review revisions.

### Targeted inspection on resume

Start with the named source and summary paths from the checkpoint. When a source location is unknown, limit discovery to editable file types within the one film. This example includes files under the Git-ignored production directory and excludes the browser payloads.

```powershell
rg --files --no-ignore-vcs --ignore-file .rgignore -g '*.py' -g '*.html' -g '*.js' -g '!*.glb.js' $film
```

Read individual plan entries and audit outcomes before detailed logs. For example, select one shot or the scene result per viewport.

```powershell
((Get-Content -Raw "$film/production-plan.json" | ConvertFrom-Json).shots) | Where-Object id -eq $shotId
((Get-Content -Raw "$film/audit_scene.json" | ConvertFrom-Json).audits) | Select-Object dimensions, passed, deterministic_seek
```

## Stage and audit contracts

Use [the stage template](../../templates/stage.html) for the API and terrain-normal example. Set the production entry point's runtime URL to `../../workflows/viz3d/viz3d.js`. Replace the demonstration geometry with original assets. Expose `OPENER.ready/resize/seek` and `VIZ3D_AUDIT.camera/terrainHeight/occluders/assets/getLookAt/getGroundedAssets`. Register every planned hero and all relevant obstructions. Use a load-time bounds check before marking the stage ready. Inspect only editable scene and builder sources when diagnosing geometry. Use the [Sand3D loading instructions](../sand3d/README.md#load-an-asset-on-the-file-stage) for generated script packaging.

## Audit and render commands

Use the planned dimensions, fps and duration, and version output paths before a revised review. Use the full-length audited WAV starting at time zero, including for a preview taken from mid-film. Set `$film` to the current episode and initialize the following variables in each new shell. Then run the block for the current gate.

```powershell
$python = '.venv/Scripts/python.exe'
$out = (Get-Content -Raw "$film/production-plan.json" | ConvertFrom-Json).output
$renderArgs = @("$film/index.html", '--duration', $out.duration_s, '--fps', $out.fps, '--width', $out.width, '--height', $out.height)
```

### Gate 2

The summary JSON includes pass status, per-asset dimensions and failures.

```powershell
& $python workflows/viz3d/audit_scene.py "$film/index.html" --both --output "$film/audit_scene.json"
if ($LASTEXITCODE -ne 0) { throw "Check the preceding command before continuing." }
& $python workflows/viz3d/audit_audio.py "$film/sfx_mix.wav" --mode bed --json-out "$film/bed-audit.json"
```

### Narrated Gate 3

Mix the supplied voice first. Set `$start` and `$end` in seconds around the planned cut. Submit the resulting preview for approval.

```powershell
& $python workflows/viz3d/audit_audio.py "$film/mix.wav" --mode voice_mix --json-out "$film/voice-mix-audit.json"
if ($LASTEXITCODE -ne 0) { throw "Check the preceding command before continuing." }
& $python workflows/viz3d/render.py @renderArgs --audio "$film/mix.wav" --start $start --end $end --output "$film/preview.mp4"
```

### Gate 4

Run after explicit Gate 3 approval of the reviewed revision.

```powershell
& $python workflows/viz3d/render.py @renderArgs --audio "$film/mix.wav" --output "$film/master.mp4"
if ($LASTEXITCODE -ne 0) { throw "Check the preceding command before continuing." }
& $python workflows/viz3d/verify_export.py "$film/master.mp4" --plan "$film/production-plan.json" --voice "$film/voice.wav" --audio-mode voice_mix --decode-log "$film/master-decode.log" --sheet-out "$film/gate4_master_sheet.jpg" --json-out "$film/master-qc.json"
```

Check each command's exit status before continuing. For an unvoiced cut use the audited bed as render audio and `--audio-mode bed` for the export (omit `--voice`). `verify_export.py` runs FFmpeg full decode (`-xerror`), `ffprobe` stream checks, `audit_audio.py`, consecutive-freeze detection, 8 kHz voice correlation sync, and contact-sheet extraction in one command. `audit_scene.py` also checks editable `.html`/`.js`/`.json` files for UTF-8 and `U+FFFD` glyph corruption.

Both `audit_scene.py` and `render.py` accept `--serve` (local read-only HTTP server rooted at the workspace so stages can `fetch()` `.glb` files directly without `.glb.js` wrappers) and `--software` (SwiftShader WebGL with automatic `libx264` fallback in `render.py` when hardware WebCodecs H.264 is unavailable).
