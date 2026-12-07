---
name: motionlab-16bit
description: Plan and animate 16-bit pixel-art treatments with indexed palettes and original sprites on the MotionLab Viz3D stage.
---

# MotionLab 16-bit

## Start at the planned pixel beat

Follow [the production gates](../../../AGENTS.md). Render the pixel framebuffer as an insert on the shared Viz3D timeline. Use the episode checkpoint and the affected shot entries. On first choosing the treatment, consult the [Lemo style adapter](../../../skills/lemo-opuscar-codex/SKILL.md) and the selected pixel-RPG style. Preserve treatment-before-demo ordering. Reuse installed dependencies and record the actual upstream revision.

## Pixel decisions in the episode plan

Add the logical framebuffer, integer scale, stage rectangle and safe areas, palette roles and protected indices, lighting ramps, sprite sizes, font paths and glyph coverage. Record per-shot actions, palette changes, integer camera moves, transition parameters and matched positions. Choose a storytelling system that serves the subject, such as inventory for allocation or an overworld for geography.

## Visual contract
- Render a genuine logical pixel framebuffer and enlarge with nearest-neighbor sampling.
- For full portrait use 180x320 at 6x for 1080x1920. For the preferred 3:4 stage use 180x240 at 6x for 1080x1440 within that portrait. Freeze stage placement and safe rectangles. Never stretch a landscape demo into portrait.
- Use an indexed framebuffer and about 32 fixed colors. Reserve one or two protected colors when continuity needs them. Preserve warm and dark ramps; map color reductions by luminance rather than palette rank.
- Round sprite, camera and each parallax layer to logical pixels. Disable smoothing throughout enlargement. Use integer zoom steps or mosaic transitions instead of fractional scene scaling.
- Use palette ramps, 1-pixel outlines and ordered Bayer dithering. Avoid photographic texture, blur, bloom, scanlines and alpha-blended palette fades in the pixel scene.
- Create original sprites around 20-34 logical pixels tall with recognizable silhouettes and consistent lighting. Use 32x32 portraits when facial acting serves the story. Reuse rigs and sprite sheets.
- Show meaningful state changes: interaction, transfer, transformation, choice, accumulation or consequence. Moving a still image alone does not meet the motion standard.
- Keep floors, hands, props and important action clear of UI and captions. Inspect readability at phone size.

## Motion and transitions
Use the episode output frame rate. Animate walks at 8 fps and fire/blink cycles up to 12 fps. Evaluate movement from absolute frame/time so seeks reproduce identically. Avoid accumulated real-time simulation and unseeded randomness.

Include anticipation, action, reaction and settle within planned timing. Move cameras and parallax each output frame while remaining on the pixel grid. Use occlusion, layered parallax and palette lighting for depth.

Choose transitions in planning: protected-color object match, integer side-scroll continuation, mosaic reveal, Bayer dissolve or stepped palette fade. Compute both endpoints of a match. Use encounter swirls only for justified conflict. Preserve object identity and screen position; do not add arbitrary effects while executing.

## Text and sound
Reserve platform-safe space for user captions. Plan functional in-world dialogue UI only where the story needs it.

For pixel dialogue use a licensed local font, integer sizes, measured wrapping and adequate reading time. Verify glyph coverage. For Hindi/Bengali use a shaping-capable font/renderer and preserve grapheme clusters. If suitable pixel lettering is unavailable, use the planned readable overlay fallback. Never silently transliterate or display missing-glyph boxes.

Drive animation, audio and in-world dialogue from the planned timeline. Synchronize cues to the supplied recording.

Default to restrained atmosphere and purposeful Foley. Pixel visuals do not require constant text blips or arcade beeps. Use original chiptune music only when planned. Apply the native mix checks; keep speech clear and peaks unclipped.

## Execute the frozen plan
Use selected upstream framebuffer, palette, font, UI and rig mechanisms where permitted. Follow treatment-before-demo restrictions. Preserve licenses. Do not copy demo plots, characters, shot sequences or melodies.

Use the shared Viz3D preview, audit and render commands. Record pixel-specific changes and review frames in the same episode checkpoint and gate report.

Do not reopen style selection, rewrite approved narration or redesign accepted scenes during execution. Allow technical reasoning needed to implement the plan. When an unforeseen blocker invalidates it, append one scoped amendment with reason and affected scenes, then resume. Do not substitute weaker work merely to finish.

## Ordered repairs
| Failure | Remedy order |
|---|---|
| Blurred pixels | Disable smoothing; remove fractional transforms; verify integer enlargement; inspect re-export |
| Camera shimmer | Round each layer independently; remove subpixel presentation transforms |
| Muddy palette | Check LUT/ramp mapping; restore warm/dark entries; repair affected palette |
| Text overflow | Measure and rewrap; split within existing timing if readable; use planned overlay fallback; amend timing only if needed |
| Missing asset | Use frozen substitute; otherwise create an original equivalent preserving story function and record it |
| Render failure | Diagnose failing wrapper/dependency/stage; repair it and retain completed outputs |
| Static motion | Restore planned state change, anticipation and reaction; inspect affected range |

Never repeat an unchanged failing command. Retry when a repair or new evidence changes the outcome. After applicable remedies are exhausted, report the exact blocker. Do not run open-ended repair loops.

## Quality and completion
Run a representative look pass covering the opening, smallest text, palette extremes, key transformation and distinct transition mechanisms. Inspect motion clips as well as stills. Repair changed sections and adjacent boundaries, preserving accepted work.

Inspect the complete final film for clarity, pacing, acting, pixel stability, text readability, continuity and sound. Verify dimensions, fps, duration, codecs, full decode, required audio and unintended black/silent intervals. Honor intentionally planned darkness and silence.

Deliver the playable MP4, planned script, editable source and reproducible commands. Report missing voice and limitations accurately. Keep files local and accessible. Use remote backup/versioning at requested milestones, not per scene or as a prerequisite to local delivery.

## Provenance
Adapt the pixel method from `lemomo-ai/lemo-opuscar/styles/pixel-rpg/STYLE.md` at the pinned revision and the existing MotionLab adapter. Preserve MIT notices for reused code/docs, CC BY attribution for reused demo media and actual asset/font licenses. This skill bundles instructions, not a renderer, fonts or sprites. Do not claim demonstrated visual quality until a film is rendered and reviewed.
