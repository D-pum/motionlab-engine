---
name: motionlab-audio-voice
description: >-
  Generate Chatterbox CUDA voiceovers with Faster-Whisper word-level timings
  (words.json), fallback Stickman timings for supplied audio, procedural
  music/foley beds via tools/music_sfx.py, and LUFS-locked audio mixes verified
  by workflows/audits/audit_audio.py. Use for every voiced or scored MotionLab film.
---

# MotionLab Voice, Captions & Audio Mastering

Follow [AGENTS.md](../../../AGENTS.md) for default Chatterbox Base settings, caption placement, and audio audit targets; call shared scripts in `tools/` and `workflows/audits/` directly without copying boilerplate into episodes.

## Python Environment Split

* **Chatterbox TTS + Whisper Alignment (`tools/tts_chatterbox_worker.py`):** `.venv-chatterbox/Scripts/python.exe` (Python 3.11 + CUDA, invoked automatically by `tools/make_voice.py` and MCP `generate_voice_and_captions`)
* **Voice CLI Entry, ElevenLabs, Fallback Align, Captions, `sound.py` & `audit_audio.py`:** `.venv/Scripts/python.exe`

## Step 1: Narration & Word Timings

* **Preferred (`motionlab-engine` MCP):** Write `productions/<slug>/voice_cues.json` (`[{"id": "C01", "text": "...", "pause_after": 0.30}, ...]`), then call `generate_voice_and_captions(production_dir="productions/<slug>", normalize_display=True)`.
  * Default: `provider="chatterbox"`, `variant="base"`, `exaggeration=0.65`, `cfg_weight=0.35`, `lead_s=0.20`, `broadcast_eq=True` (writes `48 kHz` mono `voice.wav`, `voice_timings.json`, Whisper-aligned `words.json`, and `compositions/captions.html`).
  * `variant="turbo"` requires an explicit permitted 5–10 s `ref_wav` path; never infer cloning permission merely from files in `assets/voices/` and never pass Kokoro `voice`/`speed` options to Chatterbox.
  * Existing approved narration outputs (`voice.wav`, `voice_timings.json`, `words.json`, `mix.wav`) are protected against accidental overwrite unless `overwrite=True` is passed explicitly. Pass `skip_voice=True` to build captions from supplied `voice.wav` (preserving existing `words.json` if supplied, or aligning via `tools/make_captions.py` fallback when `words.json` is absent).
* **Cue notation (`tools/text_norm.py`):** Write clean numerals, dates, times, currencies, ranges, and standard acronyms (`"66%"`, `"2026"`, `"May 11, 1998"`, `"₹75,000"`, `"36–48%"`, `"999"`, `"RBI"`, `"IPO"`, `"APR"`)—do not spell numbers out as words. `tools/tts_chatterbox_worker.py` normalizes them via `tools/text_norm.py` at synthesis time while preserving clean authored text in `voice_cues.json` and `voice_timings.json` (`parent_id` and `parent_cues` preserve cue mapping across `[PAUSE ...s]` splits, e.g. `0.80–1.20 s` silence before pivots).
* **Duration Lock:** Set `DURATION = round(last_cue.end_s + tail_s, 2)` (`tail_s = 0.65` default, `1.5–2.0 s` for dramatic ambient tails) from `voice_timings.json` (or `ffprobe` on supplied `voice.wav`) and match `sound.py` and `#root[data-duration]`.
* **CLI equivalent:**
  ```powershell
  .venv/Scripts/python.exe tools/make_voice.py productions/<slug>
  # Fallback only when reusing external voice.wav or ElevenLabs without words.json (do NOT overwrite Chatterbox words.json):
  # .venv/Scripts/python.exe tools/make_captions.py productions/<slug>
  .venv/Scripts/python.exe .agents/skills/motionlab-hyperframes/scripts/build_captions_html.py productions/<slug> --normalize-display
  ```

## Step 2: Foley, Procedural Score & Locked Mix (`sound.py`)

Write `productions/<slug>/sound.py` from [sound-template.md](./references/sound-template.md) and [sound-palettes.md](./references/sound-palettes.md), importing `tools/music_sfx.py` (`S`) and `workflows/audits/audit_audio.py` (`check_audio`):

* **Openverse CC0 foley + score:** Query Openverse Audio (`https://api.openverse.org/v1/audio/?q=<term>&license=cc0,pdm`) or Wikimedia Commons for real foley under `productions/<slug>/assets/sfx/`, log attributions in `CREDITS.md`, place via `S.load_audio(...)` + `S.place(...)` with `S.whoosh`/`S.thunk`/`S.ting` and `S` instruments aligned to `voice_timings.json` cuts (leaving `0.2–0.3 s` pre-climax breath), and remove `_bed_raw.wav`/`_mix_raw.wav` inside `sound.py`.
* **Mandatory audio audits:** Verify `sfx_mix.wav` (`bed` mode: `-43.0 LUFS ±1.5 LU`, TP `<= -22.0 dBFS`, `bed-audit.json`) and `mix.wav` (`voice_mix` mode: `-16.0 LUFS ±1.5 LU`, TP `<= -1.5 dBFS`, `voice-mix-audit.json`) via MCP `audit_audio` or `workflows/audits/audit_audio.py` (`ebur128=peak=true`), keeping the audited bed at unity under voice.
