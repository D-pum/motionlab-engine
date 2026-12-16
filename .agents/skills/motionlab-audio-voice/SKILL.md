---
name: motionlab-audio-voice
description: >-
  Generate Kokoro ONNX voiceovers, Stickman word-level timings (words.json),
  procedural music/foley beds via tools/music_sfx.py, and LUFS-locked audio
  mixes verified by workflows/audits/audit_audio.py. Use for every voiced or
  scored MotionLab film.
---

# MotionLab Voice, Captions & Audio Mastering

Call the shared helpers in `tools/` and `workflows/audits/` directly from repo root—never copy `make_voice.py` or `make_captions.py` boilerplate into episode folders.

## Python Environment Split (Critical)

* **Kokoro TTS (`make_voice.py`)** requires `tools/kokoro/.venv/Scripts/python.exe`.
* **Captions, procedural audio & audit (`make_captions.py`, `sound.py`, `audit_audio.py`)** require `.venv/Scripts/python.exe`.

## Step 1: Narration & Word Timings

**Preferred (`motionlab-engine` MCP):** Run `generate_voice_and_captions(production_dir="productions/<slug>", voice="bm_george", speed=1.10, normalize_display=True)` once `voice_cues.json` is written—it runs `make_voice.py`, `make_captions.py`, and `build_captions_html.py` across the right `.venv` environments in one call (`skip_voice=True` if reusing user-supplied `voice.wav`).

**CLI equivalent / manual rules:**
1. Write `productions/<slug>/voice_cues.json` as `[{"id": "C01", "text": "...", "pause_after": 0.30}, ...]`.
   * **Natural notation (`text_norm.py`):** Write clean numerals, dates, times, currencies, ranges, and standard acronyms (`"66%"`, `"2026"`, `"May 11, 1998"`, `"₹75,000"`, `"36–48%"`, `"999"`, `"RBI"`, `"IPO"`, `"APR"`) in `voice_cues.json`—do **not** manually spell numbers into alphabet words (`"one-forty-nine"`, `"twenty twenty-six"`). `tools/kokoro/make_voice.py` automatically normalizes them for natural Kokoro speech via `tools/kokoro/text_norm.py`, while `make_captions.py` + `build_captions_html.py` keep captions in clean numerals and dates.
   * Approved default voices: `bm_george` (default), `bf_isabella`, `am_michael`. Default speaking speed is **`--speed 1.10`** (`1.08–1.15` for natural documentary/Cannae delivery with `0.80–1.20 s` `pause_after` before major pivots; avoid rushing past `1.18` unless deliberate). Audition samples live in `tools/kokoro/samples/`.
2. Synthesize `voice.wav` (`48 kHz` mono PCM) and `voice_timings.json`:
   ```powershell
   tools/kokoro/.venv/Scripts/python.exe tools/kokoro/make_voice.py productions/<slug> --voice bm_george --speed 1.10
   ```
   *(Skip this step if the user supplied `voice.wav` or requested an unvoiced cut.)*
3. **Duration Lock Rule:** Read `total_duration_s` from `voice_timings.json` (or `ffprobe` on supplied `voice.wav`) and set `DURATION = round(last_cue.end_s + tail_s, 2)` (`tail_s = 0.65` default, or **`1.5–2.0 s`** ambient/wind tail for Cannae-mode dramatic endings). Use that exact `DURATION` in `sound.py` and `#root[data-duration]` so endings never clip speech.
4. Generate word-level Stickman timings `words.json`:
   ```powershell
   .venv/Scripts/python.exe tools/kokoro/make_captions.py productions/<slug>
   ```
   Convert `words.json` into `compositions/captions.html` via [build_captions_html.py](../motionlab-hyperframes/scripts/build_captions_html.py).

## Step 2: Hybrid Openverse CC0 Foley, Procedural Score & Locked Mix (`sound.py`)

Write a concise `productions/<slug>/sound.py` importing `tools/music_sfx.py` (`S`) and `workflows/audits/audit_audio.py` (`check_audio`)—see [sound-template.md](./references/sound-template.md) and pick genre-appropriate instruments from [sound-palettes.md](./references/sound-palettes.md).

* **Prefer real open-source CC0 foley over bare sine/noise hits:** Query Openverse Audio (`https://api.openverse.org/v1/audio/?q=<term>&license=cc0,pdm`) or Wikimedia Commons for real-world foley (shutters, wind/room tone, mechanical ticks, diesel/machinery, paper stamps, sub-booms), save small `.mp3`/`.wav` stems under `productions/<slug>/assets/sfx/`, log every clip's title, author, URL, and CC0/PDM license in `CREDITS.md`, and slice/normalize them via `S.load_audio(...)` + `S.place(...)` in `sound.py`. (Optionally layer real sampled instruments from `vendor/lemo-opuscar/core/audio/sampler.py` when an instrument pack is installed.)
* **Match music and foley to exact timeline cues:** Trigger CC0 foley stems plus `S.whoosh`, `S.thunk`, `S.ting`, and instrument entries (`S.pad_chord`, `S.marimba`, `S.pluck`, `S.bass_note`, `S.brass`, `S.drum`) at the exact cut timestamps from `voice_timings.json` and visual beats, leaving a `0.2–0.3 s` silence suck-out before major climax impacts.
* **Two mandatory audited outputs:**
  1. `sfx_mix.wav` (`bed` mode): **`-43.0 LUFS ±1.5 LU`**, True Peak **`<= -22.0 dBFS`** (`bed-audit.json`). (Adjust `volume=-27.0dB` if rich CC0 foley beds push above `-41.5 LUFS`.)
  2. `mix.wav` (`voice_mix` mode): **`-16.0 LUFS ±1.5 LU`**, True Peak **`<= -1.5 dBFS`** (`voice-mix-audit.json`), using loudness-normalised speech and the audited stereo bed mixed at unity. Adjust the voice gain if needed and repeat the mix audit.
* **Delete intermediate raw stems** (`_bed_raw.wav`, `_mix_raw.wav`, temporary `_24k.wav`) immediately inside `sound.py` once `check_audio` passes.

## Standalone Audits (`motionlab-engine` MCP or CLI)

Prefer `audit_audio(audio_path="productions/<slug>/sfx_mix.wav", mode="bed")` and `audit_audio(audio_path="productions/<slug>/mix.wav", mode="voice_mix")` via `motionlab-engine` MCP, or run directly:

```powershell
.venv/Scripts/python.exe workflows/audits/audit_audio.py productions/<slug>/sfx_mix.wav --mode bed --json-out productions/<slug>/bed-audit.json
.venv/Scripts/python.exe workflows/audits/audit_audio.py productions/<slug>/mix.wav --mode voice_mix --json-out productions/<slug>/voice-mix-audit.json
```
