# Line-Art Cutaway (`lemo/hardcore-info`)

- **ID:** `lemo/hardcore-info`
- **Pack:** `explainer-reference-23` · **Category:** Evidence Films
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Hardware & smartphone teardowns, Engine/pump cutaways, Architectural section explainers
- **Topic Tags:** cutaway, teardown, engineering, hardware, line-art, internals, architecture

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Precision industrial drafting look on warm studio white `#F4F3EE`: crisp ink exterior shell stays completely stationary while a clean cutaway window opens to reveal animated color-highlighted internals.

- **Hexes:** #F4F3EE · #191B1F · #FF4D1A · #8B939C · #D8D6CE · #2D6A7A
- **Background:** `#F4F3EE` · **Primary:** `#191B1F` · **Accent:** `#FF4D1A` · **Secondary:** `#2D6A7A` · **Text:** `#191B1F`

## Typography & Captions (MotionLab Contract)

- **Display:** Inter · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Centered isometric/orthographic housing inside safe zone; callout labels pinned cleanly with thin leader ticks.
- **Landscape (`1920×1080`):** Headline left, technical cutaway assembly right.

## Motion Rules & Required Action

- **Required Example Motion:** Expose internals behind a stationary outline while the mechanism moves.
- **Cadence:** `30 fps`
- **Camera Grammar:** Exterior shell contour stays locked in paper space; animated cutaway clip-mask slides open to reveal reciprocating pistons/flywheel/signal path accented in signal orange #FF4D1A.
- **Transitions:** Clean orthographic cross-section wipe.

## Sound & Audio Mix

- **BPM:** 100-116 · **Instruments:** Dry plucked strings, tight marimba click
- **Foley:** Precision metal latch, quiet mechanical piston tick
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Whole exterior outline jumping/wobbling during cutaway
- Static internal diagram with zero moving parts

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__hardcore-info.js`
- **Preview Image:** `docs/style-library/previews/lemo/hardcore-info.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/hardcore-info)
