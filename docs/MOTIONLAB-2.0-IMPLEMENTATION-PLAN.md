# MotionLab 2.0 — Creative Studio

**Implementation plan | 20 December 2026 | Proposed**

## 1. Product decision

MotionLab 2.0 will combine a broad creative library, language-aware narration, reusable artistic templates, and a beginner-friendly studio experience with our existing HyperFrames rendering and production backend.

The release has three workstreams.

| Workstream | Outcome |
|---|---|
| Creative system | Source-aware style catalog, original visual guides, reusable components, per-shot art direction and style adherence |
| Narration | Direct Chatterbox multilingual extension, optional VoiceStudio integration, existing voice cloning and ElevenLabs support |
| Product readiness | Modular installer, creator-facing workflow, searchable visual catalog, illustrated guide, verified publishing outputs |

### Evidence from the Kolkata comparison

| Measurement | MotionMantra | MotionLab |
|---|---:|---:|
| Delivery render | Approximately 120 s for visuals | 42.6 s external stopwatch (38.4 s renderer telemetry), complete master |
| Project creation to final QC | 7 m 38 s | 8 m 03 s |
| Runtime | 21.3 s | 21.3 s |
| Frame count, resolution and fps | 639, 1080 × 1920, 30 | 639, 1080 × 1920, 30 |
| Verification | Passed after color-range and loudness corrections | Passed full decode and six voice correlation checks |

MotionLab's GPU rendering was faster on these independently authored films. A matched-composition regression test is separate. Creative authoring is the next major efficiency and quality opportunity.

Evidence files: [MotionLab render timing](D:/MotionLab/motionlab-engine/productions/kolkata-siberia-era-comparison/comparison-render-time.json), [export QC](D:/MotionLab/motionlab-engine/productions/kolkata-siberia-era-comparison/master_qc.json), [synchronized comparison](D:/MotionMantra/05_output/2026-12-20_kolkata-siberia-era/side_by_side.mp4).

## 2. Architecture and protected interfaces

    Brief + brand + language
                |
    MotionLab director + production plan
          |                       |
    Style router/catalog      Voice provider
          |                       |
    Style recipe + assets     WAV + word timestamps
          |                       |
          +---- Native scene composition ----+
                           |
                Existing HyperFrames timeline
                           |
            RTX / NVENC, native Three.js, EEVEE
                           |
              Existing QC + style-specific review
                           |
                 Master + editable source + bundle

### 2.1 Production foundation

Preserve HyperFrames 0.10.42, Three.js 0.187.0, existing lockfile, the native HTML/CSS/GSAP/SVG/Canvas tier1 path, audited live Three.js tier2a path and optional Blender EEVEE tier2b. Preserve the seekable camera, AE motion, studio lighting, visual refinement, UV and spatial validation, seeded placement, hardware encoder fallback, segment patching and all current audio/export gates.

The four-lane timeline and current default 1080 × 1920, 30 fps output remain canonical. The existing 16:9 option and versioned per-episode core copies remain usable. All style and voice integrations produce inputs to that pipeline. Isolate runtime incompatibilities inside adapters before considering changes to renderer dependencies.

### 2.2 Implementation boundaries

| Existing area | Planned change |
|---|---|
| docs/style-library | Generalize catalog, board browser, style search and preview status |
| vendor/ and UPSTREAMS.json | Pin reviewed upstream recipes/components, notices, revisions and licenses |
| .agents/skills/motionlab-director | Rank styles, load cards, record art direction and enforce style review |
| .agents/skills/motionlab-hyperframes | Mount creative components in the existing timeline and tier contracts |
| templates/production-plan.json | Optional creative, style-version, language and voice metadata with legacy defaults |
| tools/make_voice.py | Extend existing provider dispatcher, retain public flags and output semantics |
| tools/tts_chatterbox_worker.py | Add multilingual variant and language-aware alignment |
| workflows/mcp_server.py | Extend existing narration tool with optional provider, language, model and profile controls |
| tools/text_norm.py and build_captions_html.py | Native-language pronunciation, fonts, segmentation and creative caption presets |
| workflows/audits | Add a separate style review report; preserve technical gates |
| setup.cmd and workflows/check_setup.py | Modular installation, provider discovery, actionable diagnostics |
| tools/publish_bundle.py and documentation | Consistent delivery, captions, clean master when appropriate, guide |

Reference: [MotionLab README](D:/MotionLab/motionlab-engine/README.md), [production contract](D:/MotionLab/motionlab-engine/AGENTS.md), [package](D:/MotionLab/motionlab-engine/package.json), [MCP server](D:/MotionLab/motionlab-engine/workflows/mcp_server.py).

## 3. Voice strategy — Chatterbox and VoiceStudio

### 3.1 Current installation evidence

MotionLab currently uses Python 3.11, Chatterbox TTS 0.1.7, PyTorch 2.6.0 CUDA 12.4 and Faster-Whisper 1.2.1. Its canonical worker uses the English Base or Turbo model; its word aligner uses small.en. Base accepts a permitted reference recording for cloning and Turbo requires an explicitly approved reference under MotionLab's existing contract.

Inspection of the installed Python package confirmed mtl_tts.py already includes ChatterboxMultilingualTTS, a language_id argument and 23 supported languages including Hindi. The cached files observed on this machine contain Base and Turbo weights; the multilingual V2 weight set is absent. The existing installed API is V2-era and does not expose the newer V3 selector.

Upstream Chatterbox documents a 23-language multilingual model, newer Multilingual V3, and an MIT-labelled dedicated Hindi V3 model. Bengali, Tamil, Telugu and Marathi are absent from its general 23-language list. The upstream repository also describes Chatterbox as retired research, so its working versions should be pinned rather than treated as a continuously maintained dependency.

The current hardware profile reports RTX 3050 Laptop GPU with 4 GB VRAM, 8 CPU cores and approximately 15 GB system RAM. Actual speed, quality and memory must be measured locally.

Sources: [pinned local dependencies](D:/MotionLab/motionlab-engine/tools/chatterbox/requirements.txt), [current worker](D:/MotionLab/motionlab-engine/tools/tts_chatterbox_worker.py), [hardware profile](D:/MotionLab/motionlab-engine/core/hwConfig.json), [Chatterbox upstream](https://github.com/resemble-ai/chatterbox), [Hindi model card](https://huggingface.co/ResembleAI/Chatterbox-Multilingual-hi).

### 3.2 Provider comparison

| Capability | Chatterbox direct | VoiceStudio |
|---|---|---|
| Role | Family of TTS models and direct inference API | Local application/service managing multiple speech engines |
| Voice cloning | Existing supported reference-audio workflow | Saved voice profiles and cloning where selected engine supports it |
| English | Existing Base/Turbo integration | Depends on installed engine and voice |
| Hindi | Supported by multilingual model, dedicated Hindi V3 upstream | Supported only by a compatible installed engine/model |
| Additional Indic languages | General model lacks Bengali, Tamil, Telugu, Marathi | Potentially broader through model selection; each language and model requires verification |
| Voice design | Reference conditioning and expressive controls | Selected engines provide reference-free design and instructions |
| Runtime | Isolated local CUDA worker | Independent API process with its own model runtimes |
| Maintenance | Pin archived working variants | Pin compatible app/API release and test updates |
| Commercial considerations | Check exact code, weights, tokenizer and reference provenance | AGPL application plus model-specific licenses |

**Recommendation.** Keep Chatterbox Base/Turbo. Implement direct Chatterbox multilingual as the first Hindi upgrade. Integrate VoiceStudio as an optional speech provider for voice management, model discovery, model-specific voice design and broader language coverage. Do not replace a working provider until a fixed benchmark demonstrates a better route.

VoiceStudio's advertised 646-language catalog describes OmniVoice. It does not establish that other engines support 646 languages. Its current README says default OmniVoice weights are CC BY-NC, so using that model as the default for a commercial MotionLab workflow would require separate rights. The service can still be valuable with a separately cleared model.

Sources: [VoiceStudio README](https://github.com/debpalash/VoiceStudio/blob/main/README.md), [language catalog](https://github.com/debpalash/VoiceStudio/blob/main/docs/languages.md), [engine guides](https://github.com/debpalash/VoiceStudio/blob/main/docs/engines/README.md), [API documentation](https://github.com/debpalash/VoiceStudio/blob/main/docs/agentic-voice.md), [license notice](https://github.com/debpalash/VoiceStudio/blob/main/LICENSE-NOTICE.md).

### 3.3 Proposed narration routes

| Requested use | First candidate | Additional option |
|---|---|---|
| English | Existing Chatterbox Base | Turbo with permitted reference |
| Hindi | Direct multilingual V2 on existing dependency stack | Dedicated Hindi V3 in new isolated environment |
| Hinglish and Indian English | Compare multilingual Hindi/English and suitable VoiceStudio engine | Existing explicitly selected ElevenLabs |
| Bengali, Tamil, Telugu, Marathi, Gujarati | Discover and validate commercially suitable installed VoiceStudio engine or dedicated Indic model | Approved supplied narration, or existing provider when explicitly selected |
| User-provided narration | Existing supplied-audio path | Multilingual word alignment when required |
| Reference-free character voices | VoiceStudio model with verified voice-design support | Approved existing provider |

AI4Bharat IndicF5 is a useful benchmark candidate for direct regional speech because its model card lists 11 Indian languages and MIT. Upstream code/weights/data licensing questions remain open, so evaluate and clarify terms before admitting it to a commercial preset. [Model card](https://huggingface.co/ai4bharat/IndicF5) · [License clarification](https://github.com/AI4Bharat/IndicF5/issues/35)

### 3.4 Direct Chatterbox multilingual implementation

1. Record the current Base and Turbo behaviors, checkpoint hashes, sample rate, cue timing, memory and representative English audio. Reuse existing regression tests.
2. Extend the existing worker with an explicit multilingual variant, language code and pinned model selection. Keep imports optional and preserve old Base/Turbo flags, default behavior and cloning controls.
3. Implement optional pinned multilingual model download and readiness checks. Verify actual expected files. Retried/interrupted downloads must preserve existing environments and cached working models.
4. Evaluate the installed V2 API first on the 4 GB RTX GPU. Evaluate V3 general and dedicated Hindi in a separate pinned environment; promote the better proven route. Release model memory before visual rendering.
5. Extend the make_voice.py dispatcher and MCP tool with optional language/model parameters, validating variant/provider combinations before invocation.
6. Synthesize and validate each cue into a staging directory, preserve parent IDs and PAUSE splits, join at actual PCM sample boundaries, and retain exact cue durations and intentional silence.
7. Commit voice.wav, voice_timings.json and words.json only after all required artifacts are complete and validated. Existing approved narration remains protected by current skip_voice/overwrite semantics.

### 3.5 VoiceStudio provider adapter

Create a small MotionLab-owned adapter aligned with the existing provider dispatcher. A prospective location is tools/voice_providers/voicestudio.py. Reuse cue assembly, trim, normalization and existing artifact output logic.

| Integration | Contract |
|---|---|
| Backend discovery | Configurable REST address, default http://localhost:3900 |
| Health | GET /health; report service unavailable clearly |
| Runtime schema | GET /openapi.json and supported capability discovery endpoints |
| Model capabilities | Use GET /v1/audio/capabilities or /.well-known/voicestudio-speech and discovered engine routes |
| Voice profiles | GET /v1/audio/voices, stable discovered profile/model IDs |
| Speech | POST /v1/audio/speech; send model, voice, input, WAV output and documented model-supported controls |
| Errors | Distinguish unavailable backend, missing model, 401/403, unsupported language, ambiguous voice, timeout and invalid response |
| Validation | Decode/probe returned WAV, verify sample rate, duration and actual audio; reject non-audio HTTP bodies |
| Privacy | Loopback by default; credentials in local settings/environment; remote and paid calls explicitly selected |

The API is evolving. Pin and test a VoiceStudio application release. Discover its real installed capabilities and fields; compatibility aliases are not model-quality guarantees. Handle bounded per-cue retries and safe resume. Preserve the user's chosen model/profile and avoid silently changing a voice upon failure.

The existing MCP tool should accept new optional provider, language, model and stable profile controls. For example, the intended interface is provider=voicestudio, language=hi, voice=<discovered profile>, model=<approved installed engine>. Existing callers omitting these parameters retain the same Chatterbox behavior.

A reusable voice profile stores provider, model/revision, profile ID, language, relevant pronunciation and reference provenance. VoiceStudio remains a separately installed supported companion. Cloning references require permission and remain outside distributed packs.

### 3.6 Multilingual alignment and caption system

The current text_norm.py is English-oriented. make_captions.py is an approximate English/syllable-based fallback, not a general acoustic aligner. Its results should not establish accurate Indic word timings.

- Keep the existing canonical voice.wav (48 kHz mono PCM), voice_timings.json cue/parent-cue structure and words.json array of w, s, e fields.
- Separate approved display text, spoken pronunciation text, primary language, per-cue language span and desired caption script.
- Use a suitable multilingual Whisper/Faster-Whisper model on non-English input, benchmark CPU small multilingual, and permit a larger verified model where needed. VoiceStudio transcription is optional when its word timings satisfy the same contract. Preserve raw and corrected text separately.
- Reconcile ASR tokens with the approved narration per cue. Detect omitted, substituted or hallucinated words and flag low-confidence Bengali/Hindi names and numbers. Clearly label approximate fallback timing.
- Add language-aware number/currency/acronym normalization and optional pronunciation mapping. Keep English behavior for old callers.
- Add licensed local fonts for Devanagari, Bengali and supported Indic scripts, with notices. Test grapheme clusters, conjuncts, combining marks, shaping, line breaks, word highlighting and actual rendered pixel widths.
- Preserve existing Stickman caption presets. Add explicit style-selectable bold comic, restrained clean, serif story, native-script storytelling and kinetic treatments.
- Generate SRT from the same approved chunk timings. Offer a clean master using the existing separate caption lane when requested.

### 3.7 Voice quality and performance gate

Test the same scripts and permitted voice references with hidden provider labels. Include English, Devanagari Hindi, Roman and mixed-script Hinglish, Bengali slang and regional-language samples as candidates become available. Measure cold/warm synthesis, real-time factor, peak VRAM/RAM, script coverage, truncation, artifacts, pronunciation, accent, naturalness, emotional delivery and speaker similarity. Use native speakers for language-specific ratings.

Proposed per-model and per-language release criteria:

- All representative cues produce valid, complete audio with monotonic timestamps and final words present.
- Median native-listener intelligibility and pronunciation at least 4/5, including important names and quantities.
- At least 95% of manually sampled caption boundaries within 100 ms of the spoken word. Estimated timing is identified for review.
- Test an actual RTX 3050/4 GB run, service downtime, unsupported languages, model unavailability, retry, overwrite and supplied-audio behavior.
- No unintentional paid calls or unauthorized reference voices. Missing new capabilities leave existing voice paths working.
- Every final sample passes existing MotionLab voice-sync, loudness and MP4 technical verification.

## 4. Creative style system

### 4.1 Library coverage

The competitor's catalog contains 320 entries, including upstream entries, Indian cards, eight ready 3D templates and five specialist recipes. MotionLab currently contains 66 Lemo styles. The target is to cover all creative families through verified native recipes.

| Source | Catalog entries to reconcile | Integration |
|---|---:|---|
| Lemo-Opuscar | 99 | Preserve 66 current entries, audit remaining styles and adapt from permitted revisions or original equivalents |
| Anidoodle | 32 | Adapt visual/material behavior and deterministic brush, texture and drawing primitives |
| Huashu Art Motion | 62 | Reconcile catalog rows with actual upstream art styles and explainer grammars |
| MotionForge | 100 | Adapt common creator/niche looks and reusable scene components |
| Indian pack | 14 | MotionLab-native art cards, original recipe/example assets and reusable primitives |
| 3D templates | 8 | Native Three.js scene templates using existing tier2a and audit contract |
| Specialist entries | 5 | Native recipes for launch, math, collage, reference analysis and brand adaptation |

These counts are inventory input, not guaranteed released styles. Deduplicate semantic overlaps and verify source availability, pin, rights, renderer compatibility and demonstration. Huashu's current upstream description lists 35 art styles and 9 explainer grammars, so its 62 catalog rows need exact mapping.

Sources: [MotionMantra catalog](D:/MotionMantra/skill/motion-mantra/data/catalog.json), [MotionLab catalog](D:/MotionLab/motionlab-engine/docs/style-library/styles-data.json), [Lemo](https://github.com/lemomo-ai/lemo-opuscar), [Anidoodle](https://github.com/alexgreensh/anidoodle), [Huashu](https://github.com/alchaincyf/huashu-art-motion), [MotionForge](https://github.com/aykutucesai/motionforge).

### 4.2 Versioned, authoritative style cards

Generalize the current styles-data.json and style browser. Keep existing slugs and fields usable by compatibility aliases/adapters. Use stable source-qualified IDs and record the selected version in production-plan.json and shot metadata.

| Card section | Required content |
|---|---|
| Identity and suitability | ID, aliases, source revision, title, topic tags, formats, compatible tier and intended audience |
| Visual style | Palette, materials, texture, treatment, ink/line and lighting rules |
| Character system | Silhouette, proportions, clothing/prop continuity and permitted poses/expressions |
| Composition | Layout, framing, camera grammar, safe zones and typography |
| Motion | Cadence, pose-to-pose motion, timing, signature reveals and transitions |
| Caption/audio | Script-appropriate treatment, music/foley palette and emphasis behavior |
| Implementation | Native recipe, component dependencies, local asset/font requirements, format variants |
| Reference | Original/authorized stills and verified animation fixture |
| Failure criteria | Concrete rejection examples and corrective direction |
| Provenance | Source, exact revision, file-level rights, credits and approval status |

Track discovered, adapted, verified and commercially cleared evidence independently. Only route an unavailable style by explicit, explained equivalent treatment. Never market a name-only index row as a working style.

### 4.3 Adapters and reusable components

Keep each source's vetted creative code pinned and isolated. Adapt source material as core-independent modules or composition recipes. No dependency on the upstream full renderer is needed for the final timeline.

| Library | Adaptation and demonstration |
|---|---|
| Lemo-Opuscar | Extend current adapter by rights-cleared versions; reuse artistic technique, not demo story assets; showcase blueprint, documentary, graphic and map treatments |
| Anidoodle | Adapt deterministic Canvas stroke, paper, watercolor, embroidery, ink and collage material primitives to seekable MotionLab scenes |
| Huashu | Distinguish art-history looks from editing grammar; adapt math morphs, chart reveals, science diagrams and collage via GSAP/Canvas |
| MotionForge | Adapt reusable style components, 2D layouts, product and data scenes, brand parameters and validated 3D assets into native tier contracts |
| Indian pack | Build original local art direction, modular puppets, props, line/material treatments and sample motion |

Every imported reusable file has a source commit, applicable notice, required assets and exact integration entry point. Local resources and fonts are resolved before render. Existing projects continue using their frozen assets and style choices.

### 4.4 Style adherence workflow

1. Rank verified styles by topic, format, audience, language, visual goal and resource availability. Return three visually distinct choices if the user delegates selection.
2. Load the selected complete card and reference board. Record per-shot style versions and a common character/brand continuity specification.
3. Author the representative 4–6-second scene using the normal HyperFrames composition. It must demonstrate a signature real action, character/material behavior and caption integration.
4. Inspect start/middle/end frames plus full-resolution snapshots against palette, typography, texture, composition, identity, motion and style-specific rejection criteria. Fix the representative shot before producing its siblings.
5. Complete the production with the selected style grammar. Preserve the native camera, timeline, audio and safe-zone contracts.
6. Run technical QC and a separate style-review report. Record the card revision, deviations, visual evidence and corrections. The director should resolve failures automatically within scope.

Automated checks can measure bounds, resources, declared colors, fonts, seek repeatability, geometry and export properties. Visual judgment is required for expressive movement, character identity, material fidelity and cultural accuracy. Record that judgment against an explicit rubric with actual frames. Continuous ambient movement and declared limited-animation cadence should be distinguished from unintended frozen shots.

### 4.5 Original Indian style pack — 14 treatments

Create independent MotionLab-native cards, components and examples for these general artistic treatments. Use the purchased kit for understood functional coverage, and include its exact materials only with documented redistribution rights.

| Treatment | Native recipe / acceptance sample | Tier |
|---|---|---|
| Desi illustrated comic | Thick ink, halftone, pose/expression rigs, forceful impact lettering and panel transitions; winter meme | tier1 |
| Folk narrative scroll | Patterned scroll border, profile characters, layered jointed figures, lateral reveal | tier1 |
| Paper cutout puppetry | Fibrous edges, cut layers, hinged knees/elbows and cloth motion, contact shadows | tier1 |
| Temple miniature | Sculptural architecture, lantern light, carved materials and restrained camera | tier1 / tier2a |
| Watercolor storybook | Washes, bristle behavior, layered scenery and gentle character action | tier1 |
| Cel-shaded epic | Hero silhouettes, cel bands, shadow geometry, sharp action timing | tier1 / tier2a |
| Chibi comedy | Consistent head/body ratio, expression poses, prop gags and readable gestures | tier1 |
| Pixel mythology quest | Logical pixel grid, sprite moves, true pixel edges and parallax | tier1 |
| Madhubani line art | Grounded motifs, dense line patterns and local body-part coordinates | tier1 |
| Warli mural motion | Geometric figures, collective choreography, ritual paths and circle movement | tier1 |
| Kalamkari textile | Dye palette, cloth motifs, nested outlines and patterned reveal | tier1 |
| Tanjore gilded illustration | Gold relief, ornamental material, symbolic light and restrained devotional motion | tier1 / tier2a |
| Leather shadow performance | Articulated translucent silhouettes, light plane staging and theater transitions | tier1 |
| Clay narrative | Soft modeled volume, contact lighting, textured surfaces, stepped poses and continuity | tier2a / tier2b |

Prioritize the Desi illustrated comic treatment. Recreate the Kolkata six-beat story under its own native card with the exact script, then produce a second different comedy using the same primitives. This validates reuse and adherence rather than a one-off composition. Establish cultural/reference provenance and visual continuity for all mythology or devotional styles.

### 4.6 Eight native 3D presets

| Preset | Template input and acceptance |
|---|---|
| Particle morph | Seeded points, source/target shape, palette, exact formation timing |
| Extruded typography | Local font, word, bevel, depth and per-word impact; test glyphs and overflow |
| Product orbit | GLB or generated hero model, features and palette; native studio lighting and spatial audit |
| Data city | Named values, units and correct relative heights; readable labels and camera |
| Dot globe | Coordinates and routes; correct geodesics, data source, framing |
| Low-poly world | Terrain, prop and vegetation assets, seeded placement, grounded model checks |
| Space explainer | Body scale or labelled illustrative mode, orbital motion and depth |
| Neon tunnel | Speed, ring spacing, camera, title placement; bounded effects and render budget |

Implement these as ordinary MotionLab Three.js tier2a compositions using its pinned runtime, spatial audit interface, deterministic seek and hardware profile. Test material/UV readiness, camera framing and actual GPU peak memory. Allow native 2D/3D hybrid shots. The final master uses the same existing index, captions and audio lanes.

Specialist entries should become creative workflows for native product launches, mathematical transformations, paper-collage documentaries, reference-style analysis and brand adaptation. Evaluate upstream reusable primitives and external references as appropriate, with the final output owned by HyperFrames.

## 5. Customer-facing product improvements

### 5.1 Style browser and guide

Generate the style browser from the unified source of truth. Keep offline search, categories, board browsing and style IDs. Add topic recommendations, source/tier tags, available/verified/experimental status, comparison previews and a short creative instruction for each treatment.

Create a MotionLab-authored illustrated guide with actual preview frames, install instructions, provider selection, Hindi and native-caption examples, style choices, 3D workflows, troubleshooting and exact output locations. Use our own demonstrations and documented permitted source material. Keep guide generation synchronized with verified catalog metadata.

### 5.2 Creator workflow

Build simple prompt aliases or commands on top of the current MCP and CLI flow: make-video, make-3d, styles, voice-setup and doctor. Later add brand presets, multi-episode series, ad/promo workflow and style-reference decoding as orchestrated use cases. All deliverables still have the standard editable production folder, technical audit and publish bundle.

### 5.3 Modular install and first run

Continue the working Windows installer. Extend optional style-pack installation, voice providers, native-script fonts and pinned model downloads. A healthy core setup works when optional features are absent. Offer clearly logged repair and discovery commands that preserve approved projects, user configurations and voice references.

Report only actually installed capabilities. Validate reachability, selected model/weights, language, required font, GPU/CPU, local browser, encoder and source assets. Provide offline operation after required downloads. Document macOS/Linux manual installation before claiming verified platform support. Test clean Windows installations with and without an NVIDIA GPU.

## 6. Commercial implementation and source rights

Commercial source and output rights are tracked at file/model level. Separate application code, model weights, tokenizer, documentation, media, fonts and personal voice references.

| Source | Status and action |
|---|---|
| Existing Lemo revision 9eb7739a0fca4c6990fe966cb8b87b1930f7193a | Exact upstream LICENSE is MIT. Preserve notice and verify asset-specific exceptions. Lemo 2.0+ docs moved to CC BY-NC with specific film-making permission; product redistribution of the newer docs needs separate rights. |
| Anidoodle | Upstream states Apache-2.0. Retain license/notice and audit third-party inputs. |
| Huashu | Upstream identifies MIT. Review characters/likeness and demo/reference exclusions. |
| MotionForge | Upstream identifies MIT and lists separate dependency terms. Review videos, maps, fonts and samples. |
| MotionMantra original material | Purchased kit distinguishes original cards/scripts/guide and upstream licenses. Inspect purchase terms for explicit commercial redistribution rights; otherwise independently create MotionLab equivalents. |
| VoiceStudio | AGPL-3.0 application with a separate commercial-license offering. Use separate installed service and MotionLab-owned API adapter; review bundling/embedding obligations if chosen. |
| VoiceStudio weights | Default OmniVoice weights declared non-commercial; evaluate compatible individually cleared engines and tokenizers for commercial use. |
| Chatterbox | Pin and verify required code, weights and tokenizers; current Hindi model card is MIT-labelled. Preserve relevant notices and permitted voice provenance. |

Sources: [Lemo pinned license](https://github.com/lemomo-ai/lemo-opuscar/blob/9eb7739a0fca4c6990fe966cb8b87b1930f7193a/LICENSE), [Lemo license change announcement](https://github.com/lemomo-ai/lemo-opuscar/releases), [VoiceStudio notice](https://github.com/debpalash/VoiceStudio/blob/main/LICENSE-NOTICE.md), [VoiceStudio model policy](https://github.com/debpalash/VoiceStudio/blob/main/docs/engine-acceptance.md), [MotionMantra README](D:/MotionMantra/README.md).

Create a release manifest with exact upstream revision/hash, permitted components, license/notice, credit and availability. Add applicable notices to package and original reference media. Restrictive/unknown model rights remain excluded from the commercial provider presets pending clearance. A user-owned licensed or consented voice reference is required for cloning. Never distribute the customer's recordings as reusable voice assets.

## 7. Implementation roadmap

Each phase is independently testable. The first useful milestone is native Hindi narration and an original MotionLab Indian comic style. Full style adaptation is larger than catalog indexing; measure the first two adapters before estimating broad migration effort.

| Phase | Work | Exit gate |
|---|---|---|
| 0. Freeze baseline | Read git status, archive baseline test and render metrics, rights inventory, current plan schema | Existing pipeline evidence recorded and personal productions preserved |
| 1A. Hindi direct voice | Multilingual Chatterbox V2, isolated V3/Hindi test, optional weights and multilingual Whisper route | Verified Hindi sample with native-speaker and resource benchmarks |
| 1B. VoiceStudio | Local API adapter, capability discovery, profile selection, timeouts, retries and skip-voice compatibility | Mock API tests and actual installed backend smoke pass without affecting Base/Turbo |
| 1C. Language presentation | Script/pronunciation mapping, shaping/fonts, caption presets, SRT and code-switch tests | Hindi and Hinglish captions verified visually and against speech; regional claims gated on demonstrated model support |
| 2. Creative registry | Versioned schema, catalog merge, visual browser, router and style-specific review | Existing 66-style entries and aliases load; native implementation of first added style |
| 3. Indian vertical slice | Original Desi Comic recipe, Kolkata replay, separate comic story, reusable puppet/effects | Art direction adheres to card, varied real movement and passing master |
| 4. Library expansion | Adapt permitted additional Lemo, Anidoodle, Huashu, MotionForge, 14 native Indian and eight native 3D treatments | Every advertised recipe has verified fixture, provenance and native render |
| 5. Product packaging | Modular setup, doctor, beginner guide, brand profiles and consistent output artifacts | Fresh Windows install, optional absence and interrupted repair tests |
| 6. Release candidate | Regression, controlled renderer benchmark, independent artistic/voice review, release notices | Verified commercial capability set, reproducibility, documented rollback |

Phases 1A and 2 can progress independently. Phase 4 depends on the style schema and proof from the vertical slice. VoiceStudio is optional and does not block the direct Hindi work.

## 8. Acceptance and regression tests

### 8.1 Protected production behavior

- Run the existing AE, placement, 3D UV, engine workflow, Chatterbox and starter tests before and after changes.
- Keep existing user productions, old plan fields, frozen core copies and narration read-compatible. New fixtures use dedicated slugs and no unrelated staging/cleanup.
- Verify timeline seek A→B→A, static determinism checks, actual snapshots, runtime layout, contrast and tier-specific geometry audits.
- Preserve current GPU and CPU fallback routing, AAC/H.264 specifications, voice-sync, loudness and exact-frame QC.
- Test keyframe-aligned segment patching with unchanged-frame checks and backup integrity.
- Preserve audio and existing projects during aborted/retried generation, caption-only operations and model failure.

### 8.2 Style fixture criteria

Each style listed as verified requires a 4–6-second authored motion fixture, original or rights-cleared reference image/clip, full-resolution review, native stage/tier and rights record. Validate no missing assets or runtime network requests, deliberate character/material action, correct safe zones and captions, deterministic timeline behavior, technical QC and measured render time.

For limited animation, compare intentional pose cadence with the declared style motion rules. Test landscape and other formats separately before marking them supported for that style.

### 8.3 Controlled renderer benchmark

Benchmark identical deterministic authored compositions on the current and 2.0 engine with the same assets, audio, dimensions, duration, worker count, encoder, GPU settings and cache state. Include a simple 2D composition, live Three.js and hybrid production. Record startup, capture, encode, assembly, elapsed time, peak memory and exact output frame/voice-synchronization results. Use cold and warm runs. Investigate material unexplained regressions and document expensive optional effects.

Retain a separate practical same-script independent-animation comparison against MotionMantra. It measures total creator experience and artistic outputs, while matched-composition testing isolates renderer performance.

### 8.4 New targeted test coverage

| Area | Tests |
|---|---|
| Speech | Model/variant/language routing, provider validation, bad audio body, timed-out backend, missing model, ambiguous profile, consent/reference and overwrite protection |
| Alignment | Parent-cue spans, multilingual timestamps, approved text reconciliation, pause preservation, Unicode shaping and native-script word highlighting |
| Creative registry | Stable IDs/aliases, missing source assets, duplicate rows, ranking, compatibility and rights-status filtering |
| Scene templates | Seek repeatability, expected signature motion, visual sample and existing 2D/3D/render/QC checks |
| Installer | Clean/working environment, absent optional model, repair, offline cache, failure recovery, original project data intact |
| Export | Existing publication checks, new SRT and optional clean master completeness |

## 9. Release readiness

A new customer on a documented supported machine must be able to install the studio, select a verified style and appropriate language/model, create an editable video and receive the intended publishing artifacts with a passing master. Voice/model rights and style asset provenance must be recorded, advertised languages and styles must be demonstrated, and the guide must contain the actual troubleshooting path.

**Open items** include confirmation of purchased MotionMantra redistribution rights, language-model license and performance evidence, actual Huashu entry mapping, and the validated V3/Hindi dependency stack. These do not block original creative recipe authoring or direct V2 evaluation.

The core engineering decision is stable. MotionLab's existing HyperFrames/RTX/NVENC renderer, native GSAP/Three.js/EEVEE workflows, deterministic timeline, segment patching and quality audits are the foundation. New creative recipes and speech providers are extensions into that production contract.
