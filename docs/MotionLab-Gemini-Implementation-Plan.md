# Gemini implementation brief for MotionLab

Implement the 40 approved styles, four one-command production workflows, and finishing and QC improvements described below. Work directly in the existing engine. Deliver working integrations, tests and review evidence. This brief governs the requested scope. The older `docs/MOTIONLAB-2.0-IMPLEMENTATION-PLAN.md` is background only. Its VoiceStudio, multilingual expansion, eight-preset rollout and installer proposals are outside this assignment. `docs/GEMINI-ENGINE-SOP.md` describes a creative briefing role. This task is engineering.

## 1. Locate and protect the working project

- Target checkout inspected for this brief — `D:/MotionLab/motionlab-engine`. Verify the repository root, Git status, existing changes, local instructions, package lock and installed runtimes before editing. If another path such as `D:/Motion Lab v2` appears, check its identity before working. Use a single checkout. Preserve unrelated edits and every previous production, including its frozen core files, narration and exports. Keep one writer per production.
- Read-only source kit — `D:/MotionMantra/skill/motion-mantra/`. Use `data/catalog.json`, `styles/indian/*.md`, the three selected files in `three/styles/`, and the relevant workflow references. Inspect `D:/MotionMantra/commands/` for the command pattern. The kit and guide supply reference material. Skip their installer, global command registration and runtime setup.
- Read the current `AGENTS.md`, `README.md`, `SOURCES.md`, `docs/DIRECTOR-NOTES.md`, `docs/VISUAL-REFINEMENT.md` and relevant project skills under `.agents/skills/`. Trace the MCP handlers, pinned CLI, templates, provisioning, audits and tests. Use the Node MCP for workspace inspection where available. Keep credentials, downloaded runtimes, caches, generated test productions and film assets out of Git.
- Deliver in the phases below. Use the repository's existing names and interfaces where possible. File names proposed for new components are suggestions. Run the checks at the end of each phase and fix regressions before continuing. Keep changes reviewable and local.

## 2. Preserve the production contract

| Area | Required behaviour |
|---|---|
| Engine | HyperFrames 0.10.42 through the pinned local CLI and MotionLab MCP. Use local HTML, GSAP, SVG or Canvas for tier1 and MotionLab Three.js within HyperFrames for tier2a. No new production renderer, cloud route, global plugin or upstream CLI update. |
| Voice | Chatterbox Base on CUDA through the existing MCP with CPU Whisper alignment. Preserve exaggeration 0.65, CFG 0.35, 0.20 s lead, broadcast EQ, display normalization, cue IDs and pause splits. Keep the existing supplied-audio path. Add no voice provider, VoiceStudio dependency or cloning behaviour. |
| Timing | Build the timeline and Stickman captions from aligned words. Preserve display text, natural numerals, approved scripts, intentional pauses and the final spoken word. Never overwrite narration implicitly. |
| Output | Default portrait 1080 × 1920, 30 fps, H.264, 48 kHz stereo AAC, up to 90 s. Use landscape 1920 × 1080 on request. Retain current safe zones and minimum rendered type size, the independent caption and audio lanes and one global camera timeline via aeMotion. |
| Sound | Keep audited bed at −43.0 LUFS ±1.5 LU with peak ≤ −22.0 dBFS. Keep bed gain at unity under narration and voice mix at −16.0 LUFS ±1.5 LU with peak ≤ −1.5 dBFS. Reuse audio audit conventions. Exclude the seller's −14 LUFS master and automatic ducking defaults. |
| Delivery | Keep the default master, audit files, contact sheet, project sources, Mode 2 cleanup and keyframe-aligned revision workflow. The extra deliverables are opt-in. No publishing or scheduling. |

## 3. Exact style manifest

Use the case-sensitive source IDs below as stable identifiers. The scope is 14 Indian direction cards, 23 additional visual techniques and 3 executable 3D presets. The previous Style Explorer was a review tool. The table below fully specifies the selection without that HTML file. Do not import the rest of the 320-entry catalogue.

### Indian storytelling · 14

| ID | Style | Required example motion |
|---|---|---|
| `mm/folk-scroll` | Folk Story-Scroll | Unroll a scroll, keep its border fixed and articulate a walking figure. |
| `mm/cutout-puppet` | Paper Cut-out Puppets | Pivot layered paper limbs and compress the puppet on landing. |
| `mm/temple-diorama` | Luminous Temple Diorama | Travel through lamp-lit depth planes as a figure gestures. |
| `mm/painterly-storybook` | Painterly Storybook | Turn a page into a painted scene with a head turn and secondary cloth motion. |
| `mm/cinematic-cel` | Cinematic Cel-Shaded Epic | Stage anticipation, a decisive action and a held pose with follow-through. |
| `mm/chibi-cartoon` | Chibi Cartoon | Show a readable reaction through a hop, squash and recovery. |
| `mm/pixel-mythology` | 16-bit Pixel Mythology | Animate a stepped sprite action and a pixel-aligned wipe at 30 fps output. |
| `mm/madhubani` | Madhubani Line Art | Draw an outline, fill the motifs and grow the border around the action. |
| `mm/warli` | Warli Stick Ritual | Build a rhythmic group dance around a fixed centre with grounded feet. |
| `mm/kalamkari` | Kalamkari Textile | Move between textile registers with a dye reveal and subtle cloth movement. |
| `mm/tanjore-gilded` | Tanjore Gold Relief | Confine moving highlights to gold relief and jewellery on a posed figure. |
| `mm/tholu-shadow` | Leather Shadow Puppets | Swing a jointed silhouette, varying its focus and size with screen distance. |
| `mm/clay-devotional` | Claymation Story | Use stepped clay poses and mouth replacements for one spoken beat. |
| `mm/desi-comic` | Desi Comic Panels | Assemble panels, then show character action inside the selected panel. |

### Explainer and documentary references · 23

| ID | Style | Required example motion |
|---|---|---|
| `lemo/assembly-line-diagram` | Assembly-Line Diagram | Track one object through connected stations and show a bottleneck. |
| `lemo/colored-pencil` | Colored-Pencil Science Illustration | Expose a physical layer with textured pencil strokes and a cutaway. |
| `lemo/dark-documentary` | Radar Sweep Documentary | Reveal a specific clue when a radar sweep reaches its location. |
| `lemo/flat-space-explainer` | Scale Zoom Explainer | Keep a reference object visible as units and scale change. |
| `lemo/flow-field` | Flow-field Wind Lines | Advect trails through a vector field and identify measured or illustrative flow. |
| `lemo/hardcore-info` | Line-Art Cutaway | Expose internals behind a stationary outline while the mechanism moves. |
| `lemo/oscilloscope-math` | Oscilloscope Math | Trace a signal with labelled axes and change one parameter. |
| `lemo/pip-simulation` | Blob Simulation | Demonstrate a seeded rule changing a population. Label the simulation. |
| `lemo/precise-mechanism` | Color-Coded Mechanism | Track force through linked moving parts with consistent colours. |
| `lemo/security-xray` | Security X-ray | Reveal a hidden object through a scan of its container. |
| `lemo/thermal-camera` | Thermal Camera | Reveal a heat pattern with a legend. Clearly mark simulated readings. |
| `anidoodle/charcoalErasure` | Charcoal, erased and redrawn | Erase and redraw one feature while preserving the paper grain. |
| `anidoodle/embroidery` | Hand embroidery | Progressively stitch a path and motif into a textile surface. |
| `anidoodle/paperCraft` | Toy-theatre paper collage | Move actors between paper flats with occlusion and stage depth. |
| `anidoodle/scrapbook` | Archival scrapbook | Place a photograph, letter and date in sequence, with visible provenance. |
| `huashu/t1_3b1b` | 3Blue1Brown Grammar | Transform one mathematical diagram while keeping the reference points stable. |
| `huashu/t3_finance_chart` | Finance Chart Grammar | Build axes, draw the data, then isolate the relevant turning point. |
| `huashu/y2_vox` | Vox Grammar | Link an attributed clipping to a diagram and highlight the exact claim. |
| `motionforge/nature-field-notes` | Nature Field Notes | Move from specimen to detail and attach an observation to the correct feature. |
| `motionforge/history-map-campaign` | History Map Campaign | Animate verified, dated boundary changes with stable map registration. |
| `motionforge/timeline-chronicle` | Timeline Chronicle | Anchor events to dates and reveal a change between two moments. |
| `motionforge/science-lab` | Science Lab | Change one variable in fixed apparatus and make the effect legible. |
| `motionforge/receipt-roll` | Receipt Roll | Print itemized costs and demonstrate that the total reconciles. |

### Three.js presets · 3

| ID | Style | Required example motion |
|---|---|---|
| `3d/particle-morph` | Particle Morph 3D | Resolve a seeded point cloud into a legible word at a narration cue. |
| `3d/data-city` | 3D Data City | Animate correctly labelled towers for a small comparison with a shared scale. |
| `3d/low-poly-world` | Low-Poly 3D World | Move through layered river terrain and check ground contact and occlusion. |

## 4. Phase A — Integrate the library and prove each style

1. Inventory the current library and capture baseline tests. At review time `docs/style-library/styles-data.json` contained 66 Lemo styles. The HTML browser also embedded a separate `STYLES` array. Check for changes and reuse exact matches. Expect 106 unique entries if starting from those 66. Validate the set of 40 approved IDs independently of total count. Resolve legacy slugs and aliases without changing what old plans select. Keep the entire ID as the key, including case in `anidoodle/charcoalErasure` and `anidoodle/paperCraft`. Resolve only known IDs to trusted paths.
2. Create a single authoritative registry with a deterministic build for the existing offline browser and machine-readable data. Preserve the original boards and old fields. Include ID, display name, source and version, topic tags, best uses, evidence type, default tier, palette, typography, framing, motion rules, sound cues, rejection criteria, recipe location, preview path and credit. Distinguish reference, authored direction, runnable preset and verified example. Record provenance and permitted reuse in `SOURCES.md`. Keep the integrated engine independent of the seller's directory.
3. Make a complete local recipe for each style. The 14 Indian cards describe art direction and require artwork and motion. Preserve their distinctive palette, movement, character continuity and rejection rules. Keep MotionLab caption placement and audio rules authoritative. For the 23 references, check actual local availability. A catalogue description or poster alone is insufficient. Where a source recipe is unavailable, author an original HyperFrames treatment from the brief and label its origin. Record any material gaps. Use local assets with documented rights and original examples.
4. Connect discovery to actual production. Update the Director and HyperFrames skills, style-selection guidance and the existing browser. The Director currently expects a Lemo path. Resolve new IDs through the registry, read the selected recipe and inspect the corresponding preview. Support explicit style choice, topic search and automatic ranking with a short reason. Keep the 40 as a filter, including separate Indian and 3D views. Expose the ID and a copyable production request. Generate preview images from the verified examples and label any reference-only images accurately.
5. Trace `templates/production-plan.json`, `workflows/mcp_server.py` and `tools/engine_router.py`. The existing `init_episode(style=...)` stores a string in `plan["format"]`. Preserve this behaviour for existing callers. Add optional structured fields for the chosen style ID, recipe version and per-shot overrides. Resolve the shot override before the episode default. Keep tier choice explicit and compatible with existing routing. Save enough recipe information for reproducible resumes. An unknown explicit ID should prompt a useful correction with close matches.
6. Implement reusable techniques in shared core modules where they remove repetition. Build a parameterized, seekable 4–6 second example for each row in the manifest using a small shared fixture harness. An example must demonstrate the action specified in the table. A title swap or a moving camera over a static image fails. Keep 2D in tier1 where possible. Share mechanisms such as puppet joints, reveal masks, textured paper layers, axes and drawing paths. Use deterministic time and seeded randomness.

**Phase A evidence** — Show a registry diff, all 40 recipe links, 37 non-preset clips and corresponding preview frames. Verify the browser works offline, legacy entries still resolve and each new selection reaches its intended treatment. Complete the remaining three examples in Phase B.

## 5. Phase B — Port only the selected 3D scenes

Use `three/styles/low-poly-world.js`, `data-city.js` and `particle-morph.js` in the source kit as references. Adapt their scene logic to the existing tier2a scene lifecycle. Exclude the seller's standalone renderer, web server, external fonts, absolute imports and private caption stage.

- Inspect `templates/starter_scene_3d.html`, `core/studioStage.js`, `core/storytelling3d.js`, `core/visualRefinement.js`, `core/poissonPlacement.js` and `tools/hyperframes_runtime.py`. Register needed modules in the actual provisioning path, including `CORE_MODULES` where applicable. Preserve the copy-once rule for frozen episodes. Use the pinned local Three.js and localized fonts, one camera timeline, deterministic seeks, guarded timeline registration, updated buffer flags and resource disposal.
- Low-Poly World should accept seed, terrain palette, path and duration. Keep trees grounded on the final mesh, clear of the river and clear of camera paths. Use the existing organic scatter helper when appropriate.
- Data City should accept labelled values and units. Define a supported input range, handle zero data explicitly, prevent silent truncation beyond seven items, test long labels, and reject unsupported negative or non-finite inputs clearly. Check projected labels throughout the camera move.
- Particle Morph should accept text, density, seed and cue times. Measure the actual rendered glyphs, handle long or unsupported text explicitly, and prevent silent clipping or the original ten-character truncation. Prove a stable final hold and a reproducible midpoint.
- Expose `window.MOTIONLAB_3D_AUDIT` with camera, subject, look-at, grounding and occluder data as applicable. Pass MCP `audit_3d_scene` per scene. Resolve applicable UV issues. Check a forward and backward seek sequence, duplicate timestamps, first and last frames and caption clearance. Record reproducible performance measurements for costly effects with matched settings.

**Phase B evidence** — Three audited clips at 1080 × 1920 and 30 fps plus full-resolution stills and seek results. The original kit passed limited 360 × 640 checks with fallback fonts. Repeat verification in MotionLab. Complete an offline gallery of all 40 examples and test one landscape example per preset.

## 6. Phase C — One-command production

Implement four project-scoped Gemini command entry points. Inspect the actual target Gemini host and use its supported command mechanism. Where Gemini CLI is the host, verify local custom command discovery and argument syntax before writing project commands. The seller's Claude Markdown files illustrate the workflow. A Markdown file alone does not establish that the host registered a command. Keep the production instructions in a shared, versioned MotionLab skill or workflow, with thin host adapters. Support equivalent plain-language requests through the Director.

| Command and example | Required behaviour |
|---|---|
| `/make-video Why do planes leave trails? 45s, English, style lemo/flow-field` | Accept a premise, approved script or supplied recording. Resolve a style, generate a complete timed production and deliver a checked master. |
| `/make-series Three 30s stories about Indian crafts, mm/kalamkari` | Plan three distinct hooks and scripts, lock shared characters and visual choices, give each episode a unique slug and run sequentially. Verify episode one before proceeding. Resume at the first incomplete episode. |
| `/make-3d Compare 12, 18 and 24 units in 3d/data-city, 15s` | Select a registered tier2a preset, validate inputs, provision local Three.js with `include_3d=true`, and run full spatial and delivery checks. |
| `/make-ad 20s launch spot for the supplied product brief, include clean video and SRT` | Parse supplied scenes or write a grounded scene list, time it to narration, maintain product and brand continuity, and deliver one checked film with requested extras. Use supported claims and supplied brand facts. |

Treat user input as brief data. Keep free text out of shell interpolation. Share parsing, plan validation, production state, rendering and QC across the four modes. Natural-language control should cover style, orientation, duration, supplied audio, review stops, optional exports and resume. Default to autonomous completion. Ask only about missing essentials. Preserve explicit stage stops and unvoiced requests.

### Shared execution sequence

1. Resolve a new slug or explicit resume target. On resume inspect the production plan, editable compositions, frozen modules and current audit files. Acquire a per-production writer lock. Detect stale or incomplete outputs and validate stage inputs before reuse.
2. Resolve the brief, research factual content and record sources. Use `init_episode` once for new episodes. Preserve the template structure. Write the Hook Brief, Persistent Subject, shot treatments and tiers. Record a character or product reference when continuity matters. Display the plain-text VO sheet, then use `generate_voice_and_captions` for standard narration. Follow the existing supplied-audio path when applicable.
3. Map scenes to actual aligned timings. Build one representative shot first as described in Phase D. Inspect and fix it before scaling the approach to the remaining shots. Keep one persistent subject, real subject motion and separate text, caption and audio lanes.
4. Complete scenes, sound and audits. Run `audit_audio` for bed and mix, `audit_3d_scene` for each applicable scene, `hyperframes_check`, `visual_preflight` and full-resolution `hyperframes_snapshot`. Keep relevant evidence.
5. From the episode directory, run the pinned long delivery encode in the background with `node ../../node_modules/hyperframes/bin/hyperframes.mjs render --quality delivery --fps 30 --workers 2 -o master.mp4` for a fresh target. Follow the current host's verified GPU support and safe retry logic. Use a temporary candidate for replacement renders. Validate before replacing a known-good result.
6. Run `verify_and_preview` with the narration reference when available, inspect the contact sheet and complete Phase D review. Generate requested extras from the same timeline. Gate cleanup on successful QC of every requested output. Preserve `mix.wav`, alignment data needed for exports, the usual project files and any required prepatch backup.
7. Persist resumable stage status, input identity and validated output paths. After interruption, rerun only invalid stages and downstream dependencies. Avoid regenerating approved speech. For authorized fixed-duration revisions use the existing `patch_segment` path, preserve the backup through QC and regenerate affected extras.

**Phase C evidence** — Exercise all four commands through their real host entry points. Include a brand-new production, an interrupted two-episode series that resumes, a 3D brief and an ad with extras. Demonstrate an explicit review stop and a resume that reuses approved audio. Report any host limitation clearly and provide the exact working invocation.

## 7. Phase D — Representative shot and finishing checks

### Before building the full episode

Choose a representative 4–6 second segment with the hardest action, text or framing. For a shorter film, use its full length. Once narration is aligned, use the existing `hyperframes_render` range support for a preview, or a self-contained test composition with the same camera, timing and style. Run the applicable scene checks before this preview. Keep test files separate from delivery outputs.

Inspect the motion in playback and sample the start, peak action and end at phone size and full resolution. Compare against the selected card, checking subject movement, gesture, character identity, props, legibility, safe areas, caption clearance and contact with surfaces. Record the time range, reviewer, observed outcome, evidence paths and any fixes in the episode review. A passing technical audit alone cannot mark visual review complete. Invalidate this result when the scene, timing, style, assets or camera materially change.

### Extend the existing verifier

Work in `workflows/audits/verify_export.py` and expose results through `workflows/mcp_server.py` → `verify_and_preview`. Share checks with `tools/publish_bundle.py` where appropriate. Retain its first-frame check. Preserve current report keys and callers. Continue enforcing full decode, expected resolution, frame count, fps, codecs, 48 kHz audio, loudness, true peak, exact-freeze detection, voice correlation and fresh contact sheets. Confirm stereo and expected pixel format in the delivery path. Supply explicit expectations for outputs outside the episode directory.

- **Full-duration black gaps.** Run FFmpeg black detection or equivalent over the full decoded video, including opening and trailing segments. Start with a 0.30 s threshold and pixel threshold 0.06. Evaluate actual results against a dark scene, intentional black breath frames and a genuine gap. Log start, end, duration and shot. Only excuse the part of a detected interval covered by an explicitly documented intentional transition. Keep the measured interval in the report.
- **Near-freezes.** Retain the exact-frame check. Add low-motion detection using a starting threshold equivalent to FFmpeg `freezedetect=n=0.002:d=2`. Evaluate the underlying visual lane where available so changing captions cannot conceal a stuck shot. Test with subtle compression noise and slow pans. Close open events at decoded EOF using the last frame's end time. The seller's parser misses this case because it only counts completed duration records. Flag unplanned freezes of at least two seconds during narration or an action beat. Route ambiguous quiet holds to visual review. Block sign-off while required reviews are unresolved.
- **Exceptions.** Express deliberate black intervals or holds as narrow plan entries with kind, start, end and reason. Validate bounds against the output duration, map to the correct timebase for preview ranges, and report both measured and excused spans. Preserve the existing exact-freeze policy. Never disable checks for an entire episode to pass a single intended moment.
- **Failure reporting.** Validate analyzer exit codes, parsed measurements and evidence freshness. Report an unavailable check distinctly from a clean result. Fail required checks on analyzer errors, missing output, unreadable media or stale evidence. Return machine-readable intervals, severity, thresholds, associated shot, review state and suggested repair location. Preserve the normal QC JSON, exit status and MCP result conventions.
- **Visual and listening review.** Inspect first, middle and final frames of each shot plus key action frames, the master sheet, captions, scene transitions and the last spoken word. Check continuity, style fidelity and real action. Listen for cue timing, balance and abrupt endings when possible. Record what was actually inspected. Mark unperformed listening or visual review explicitly.

### Opt-in deliverables

Extend the existing `export_publish_bundle` and `tools/publish_bundle.py` paths. Preserve the current default three-file bundle and normal `master.mp4` workflow. Add per-output options for clean MP4, SRT, cover and post copy. Allow a request for any subset. Reuse the existing thumbnail and metadata functions. Preserve the user's edited copy on reruns.

| Output | Implementation and acceptance |
|---|---|
| Caption-free MP4 | Render a separate candidate with only the caption lane disabled. Keep intentional titles, diagrams, shot timing and the locked mix. Avoid mutating the main composition or re-encoding a captioned master to remove text. Check matching frame count, duration, audio sync, loudness and a frame where captions would be visible. |
| UTF-8 SRT | Derive readable groups from the same aligned display words and timing as Stickman. Preserve approved spelling, punctuation, numerals and supported scripts. Validate cue order, non-overlap, bounds and final word. Handle an unvoiced request explicitly. |
| Cover | Use the existing thumbnail path, choose a representative readable frame, allow an explicit timestamp, and validate dimensions, safe framing and absence of accidental black frames. |
| Post copy | Derive a title, short caption and relevant hashtags from the verified episode. Keep editable text, grounded claims and a clear path to the result. |

When the picture is shorter than the audio, correct the planned timeline and rerender the affected shot. Never loop the opening to fill a missing tail. Keep new files staged until verified, scope cleanup to the active episode, and retain requested outputs through Mode 2 cleanup. Report any partial failure without losing the previous good deliverables.

## 8. Acceptance matrix and handoff

Use short synthetic test clips and newly named disposable productions. Protect existing films and avoid staging generated media. Reuse the repository's tests, including `tests/test_engine_workflow.py`, `tests/test_chatterbox_narration.py`, `tests/test_audit_3d_uv.py`, the placement tests and JavaScript motion tests. Add targeted regression coverage where current tests miss the following cases.

| Test | Required evidence |
|---|---|
| Registry and offline browser | Exact 40-ID set, unique IDs, working legacy slugs, 40 linked recipes, 40 rendered examples with contact frames, no broken assets. Select a style from each source and trace the final composition back to that ID. |
| 3D stability | Pass all three spatial audits and repeatable seek tests. Check long text, zero data, excessive item counts, caption visibility, camera intersections and asset disposal. |
| Command discovery | Four invocations through the intended host, equivalent plain-language routing, clear errors on invalid requests, successful resume, no concurrent writers or duplicate speech. |
| Reproduce the prior QC failures | Create a five-second clip with black from 1.00 to 1.52 s. Require a reported black interval. Create a separate clip with a frozen final 2.6 s. Require detection even without an end event. Isolate one fault per fixture with otherwise valid delivery settings. |
| Additional negative controls | Fail unexpected opening and trailing black, a noisy near-freeze behind animated captions, a 25 fps export for a 30 fps plan, 44.1 kHz audio, a bad analyzer exit, stale sheet and truncated narration. Verify an undocumented extension beyond an allowed window is evaluated. |
| Positive controls | A dark moving scene, slow pan, permitted transition, deliberate reviewed hold, normal voiced master and supported unvoiced cut reach the correct outcomes. Preserve prior exact-freeze and sync gates. |
| Packaging | Compare default files with baseline. Check clean-only, SRT-only and all-extras requests, failure and retry, Unicode, matching timestamps, master integrity and preservation of edited text. |
| End-to-end proof | Use one Indian narrative, one technical explainer and one 3D comparison across the command trials. Include an ad and two-episode series. Reuse trials to cover multiple checks. At least one full voiced delivery must exercise real Chatterbox, HyperFrames, audit, preview, QC and cleanup. Confirm a patch in a disposable episode preserves unaffected frames and valid deliverables. |

Update `README.md`, `AGENTS.md`, relevant project skills and the Gemini briefing guide so the new options are discoverable and consistent. Include actual working command examples, style-selection rules, optional files, review stops and the QC exception format. Keep implementation notes distinct from creative brief guidance.

Return a concise change summary, exact working commands, paths to the 40-style gallery and example productions, tests run and results, any remaining limitations and a rollback outline. Distinguish tested features from anything blocked by the host or missing assets. Treat missing requested integrations or failing required checks as unfinished work.
