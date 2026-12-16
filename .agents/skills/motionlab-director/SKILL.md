---
name: motionlab-director
description: Direct a MotionLab film from its brief through style selection, shot planning, mixed-style staging, and direct master delivery.
---

# MotionLab Director

Use [AGENTS.md](../../../AGENTS.md) for the 3-step production loop and technical contracts, and [DIRECTOR-NOTES.md](../../../docs/DIRECTOR-NOTES.md) for narrative craft. On resume, read `production-plan.json`, `hyperframes.json`, editable compositions, and automated audit outputs (`audit_3d_scene.json`, `voice-mix-audit.json`, `master-qc.json`).

## 1. Deliberate Style Selection & Visual Mixing (66 Styles)

Never default lazily to generic dark cards or the same 2–3 familiar styles when another visual language fits the premise better:

1. **Scan & visually inspect moodboards:** Scan [styles-data.json](../../../docs/style-library/styles-data.json) for candidate categories matching the premise, tone, and script beats, then **open and visually inspect the candidate category board images** in `docs/style-library/boards/*.jpg` (via `read_file` or [the Style DNA Library](../../../docs/style-library/index.html)) to judge palette, texture, density, and vibe by eye rather than guessing from text alone.
2. **Select or mix & match by vibe and script:** Choose one primary treatment for a unified piece, or **mix and match styles beat-by-beat** across the timeline when the script's vibe, evidence type, or emotional register shifts—letting the story, not a fixed habit, pick the style from all 66 boards. Give every treatment shift on mixed-style timelines a clear narrative reason, and keep an intentional visual bridge (shared accent hue, grain, or cut grammar) so the film still feels directed as one piece.
3. **Read `STYLE.md` literally:** Read each chosen `vendor/lemo-opuscar/styles/<slug>/STYLE.md` **once** before designing shots and execute its physical grammar, palette, typography, and native moves literally (see [lemo-opuscar-codex](../../../skills/lemo-opuscar-codex/SKILL.md)).

## 2. Pre-Build Hook Brief & Anti-Slop Gate

Before scaffolding scenes, lock the **Hook Brief** inside `production-plan.json` (adapted from *The Hook Book*):

* **Viewer & Opening Shape:** Name who it's for and drop straight into the contradiction/stakes (**familiar object + normal expectation + concrete violating detail** against a fixed reference mark)—never a chronological history summary (*"In 1995..."*) or vague label (*"today we look at..."*). For geopolitical/human stories, anchor the emotional & political tension early rather than reciting dry engineering facts.
* **Persistent Subject on Screen (Mandatory):** Styles and typography alone are never enough—anchor every sequence around a **clear physical subject, character, mascot, or tracked artifact** moving across the timeline so the viewer always has something concrete to follow shot-to-shot (e.g., an object hero, vehicle, currency note, packet/pulse, or protagonist silhouette evolving or reacting to each beat). Every shot in `production-plan.json` must explicitly declare its `subject_state` (where the subject is, what changed since the previous shot, and how the eye tracks it across cuts).
* **Full-Bleed Visual Storytelling (Zero Empty Half-Frames / No Explainer Slides):** Never float small diagrams, bar charts, or boxed posters in empty background space while half the `1080×1920` frame sits blank. Fill the vertical canvas edge-to-edge (`0..1920`) with environmental depth—architecture, streets, foreground silhouettes, moving characters/vehicles, atmospheric layers—so the visual storytelling carries the narrative on mute, and let data/labels live organically inside that living world.
* **Domain-Native Branding & Zero Meta-Labels (Mandatory):** Never stamp style names, tool names, or chapter tutorials on screen (`"01 · Countdown"`, `"Transit Map"`, `"Sand3D .glb"`, `"Octilinear Schematic"`). Every color palette, typeface, stamp, UI panel, and document on screen must belong authentically to the story's own world and industry—keeping one cohesive brand identity across every cut even when styles shift.
* **One Job per Channel & Mute Test:**
  * *Picture:* shows what changed at phone size against a fixed mark (no competing headlines fighting the hero).
  * *Words:* names *only* the missing piece the picture leaves open, in plain words before introducing technical terms.
  * *Sound:* establishes physical state (`latch shutting`, `tick stopping`) using real open-license foley where possible.
  * *Mute Test:* if two openers sound equal, mute both—pick the one that still shows what evidence to watch for.
* **Pay in Installments & Final Proof:** Reveal the first clue early so it raises the next sharper question, and end on a **proof**, **consequence**, or a concrete **DM-send hypothesis** (*"Dad, this is why..."*, not *"make it shareable"*). Apply the **Last-Line Cut Test**—if removing the final VO line makes the visual proof cleaner, end on the picture.
* **Shot budget:** Every shot's ID, cue/time range, focal subject, depth layers, continuous subtle motion (no static holds between cuts), `1–2 s` visual state-change cadence, signature Lemo native move, and matched incoming/outgoing transition.
* **Fact & asset routing:** For reporting, explainers, or archival photos, route research, image resizing (`<= 1600 px`), `FACTS.md` (`KNOWN / UNRESOLVED`), and `CREDITS.md` through [motionlab-research-media](../motionlab-research-media/SKILL.md).

## 3. Production Handoff

* **Script & VO Sheet:** Follow [video-scriptwriting](../video-scriptwriting/SKILL.md).
* **Voice, Captions & Locked Audio:** Follow [motionlab-audio-voice](../motionlab-audio-voice/SKILL.md) (`voice_cues.json` → `voice.wav` + `words.json` → `sound.py` with hybrid Openverse CC0 foley → `sfx_mix.wav` / `mix.wav`).
* **Build, Check & Render:** Build and deliver all films in [motionlab-hyperframes](../motionlab-hyperframes/SKILL.md) (`lint` → `check` → `snapshot` → `render --quality delivery` → `verify_export.py`).
* **3D Beats (strictly when earned):** Reserve 3D for physical mechanisms, exploded teardowns, or terrain/camera choreography—never build 3D props out of habit when real photography + 2D editorial craft is stronger. Pass hero bounds (`1 Three.js unit = 1 meter`) and shot specs to [motionlab-3d-asset-associate](../motionlab-3d-asset-associate/SKILL.md), defaulting to live `.glb` in Three.js WebGL (`hf-seek` + `audit_3d_scene.py`) or fast `BLENDER_EEVEE` clips (avoid heavy Cycles `OPTIX` raytracing).
