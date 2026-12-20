---
name: motionlab-director
description: Direct a MotionLab film from its brief through style selection, shot planning, mixed-style staging, and direct master delivery.
---

# MotionLab Director

Use [AGENTS.md](../../../AGENTS.md) for the canonical production loop and contracts, and [DIRECTOR-NOTES.md](../../../docs/DIRECTOR-NOTES.md) for narrative craft. On resume, read `production-plan.json`, `hyperframes.json`, editable compositions, and automated audit outputs directly.

## 1. Deliberate Style Selection & Visual Mixing (106 Styles: Approved 40 Pack + 66 Lemo)

Never default lazily to generic dark cards or repeat the same 2–3 styles when another visual language fits the premise:

1. **Discover & rank via authoritative registry:** Query [style_registry.py](../../../tools/style_registry.py) (`rank --topic "..."`, `list --shortlisted`, `show <id>`) or inspect [styles-data.json](../../../docs/style-library/styles-data.json) and the offline [Style DNA Library](../../../docs/style-library/index.html) (`Approved 40 Pack`, `Indian Storytelling`, `Explainer & Documentary`, `3D Presets`, or `All Styles` boards in `docs/style-library/boards/*.jpg` and `docs/style-library/previews/.../*.jpg`).
2. **Select explicitly or rank by topic:** Accept exact `<source>/<name>` IDs (case-sensitive on `anidoodle/charcoalErasure` and `anidoodle/paperCraft`), bare legacy slugs, or topic queries. Always give a short reason citing the match and required action when ranking candidates.
3. **Inspect recipe & preview before authoring:** Read each selected style's `recipe_location` (`docs/style-library/recipes/<source>/<slug>.md` or `vendor/lemo-opuscar/styles/<slug>/STYLE.md`) AND inspect its `preview_path` visually before writing scenes. Follow its native palette, movement, framing, and rejection rules literally (see [lemo-opuscar-codex](../../../skills/lemo-opuscar-codex/SKILL.md) for Lemo-66 entries). Pass `style=<id>` into `init_episode` so `production-plan.json` records `style_id`, `style_version`, `style_recipe`, and optional per-shot `style_id` overrides cleanly.

## 2. Pre-Build Hook Brief & Anti-Slop Gate

Before scaffolding scenes, lock the **Hook Brief** inside `production-plan.json`:

* **Contradiction Opener:** Name the audience and open straight on **familiar object + normal expectation + concrete violating detail** against a fixed reference mark—never chronological history (*"In 1995..."*) or vague labels (*"today we look at..."*).
* **Persistent Subject (`subject_state`):** Track one concrete physical object, mascot, or artifact across every cut; declare each shot's `subject_state` (location, change since last cut, eye path).
* **Full-Bleed Living World (Zero SaaS Boxes):** Fill `1080×1920` edge-to-edge with environmental depth; keep data and labels integrated inside the world rather than floating charts on blank halves.
* **Domain-Native Branding (Zero Meta-Labels):** Never stamp tool/style/chapter labels (`"BEAT 1"`, `"Sand3D .glb"`, `"Octilinear Schematic"`). Every element must belong authentically to the story's world.
* **One Job per Channel & Mute Test:** *Picture* shows what changed at phone size against a fixed mark; *Words* supply only what the picture leaves open (plain words before jargon); *Sound* proves physical state. Run the **Mute Test** before keeping an opener.
* **Pay in Installments & Final Proof:** Reveal early clues that open the next sharper question, deliver a concrete proof/consequence or **DM-send hypothesis** (*"Dad, this is why..."*), and apply the **Last-Line Cut Test** (end on the picture alone if the final VO line is redundant).
* **Shot budget, exceptions & fact routing:** Specify ID, cue/time range, focal subject, depth layers, continuous motion (no static holds unless declared as a narrow `qc_exceptions` hold with `"reviewed": true` and `"reviewer"` recorded after visual inspection; blanket exceptions spanning `>= 60%` of duration are rejected), `1–2 s` visual state changes, signature move, and matched transitions. Supports explicit `review_stop` gates (`script`, `voice`, `representative`) when requested. Route reporting/external photos (`FACTS.md` `KNOWN / UNRESOLVED`, `CREDITS.md`, `resize_media <= 1600 px`) through [motionlab-research-media](../motionlab-research-media/SKILL.md).

## 3. Handoff & Specialist Routing

- **2D / Editorial (Default):** Hand off script via [video-scriptwriting](../video-scriptwriting/SKILL.md), audio/captions via [motionlab-audio-voice](../motionlab-audio-voice/SKILL.md), and execution via [motionlab-hyperframes](../motionlab-hyperframes/SKILL.md).
- **3D Beats (Only when physical mechanisms or spatial choreography earn it):** Keep intentionally stylized (including textured stylized models) and untextured treatments intact—UV requirements depend on each material's assigned maps. Route `.glb` / `BLENDER_EEVEE` assets through [motionlab-3d-asset-associate](../motionlab-3d-asset-associate/SKILL.md) and apply [VISUAL-REFINEMENT.md](../../../docs/VISUAL-REFINEMENT.md) (`visual_refinement` defect log, `core/studioStage.js` default lighting with Aloof Desk deferred, `audit_3d_scene` `material_warnings`, `visual_preflight` `540×960` previews + full-resolution `hyperframes_snapshot`/decoded-frame review) before approving.
