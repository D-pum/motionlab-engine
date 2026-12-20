# Radar Sweep Documentary (`lemo/dark-documentary`)

- **ID:** `lemo/dark-documentary`
- **Pack:** `explainer-reference-23` · **Category:** Edit & Documentary
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Aviation, space & maritime mysteries, Signal detection stories, Nighttime telemetry reconstructions
- **Topic Tags:** radar, documentary, night, telemetry, astronomy, aviation, mystery, dark

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Low-key nocturnal telemetry documentary look: deep obsidian terrain/sky, subtle star/elevation contours, sweeping cyan radar beam, and coordinate clues that ignite the instant the sweep passes over them.

- **Hexes:** #070A0F · #121A24 · #70D6EE · #E6ECF2 · #D94A38 · #4F6072
- **Background:** `#070A0F` · **Primary:** `#121A24` · **Accent:** `#70D6EE` · **Secondary:** `#D94A38` · **Text:** `#E6ECF2`

## Typography & Captions (MotionLab Contract)

- **Display:** Inter · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Centered polar radar reticle over dark terrain contour in safe area; coordinate box cleanly aligned top-left.
- **Landscape (`1920×1080`):** Wide horizon radar scope with dish/terrain silhouette left and sweep right.

## Motion Rules & Required Action

- **Required Example Motion:** Reveal a specific clue when a radar sweep reaches its location.
- **Cadence:** `30 fps`
- **Camera Grammar:** Constant angular radar beam sweep; clue blip stays hidden until beam azimuth crosses target angle, then blooms with distance ring and locked coordinates.
- **Transitions:** Hard black telemetry cut.

## Sound & Audio Mix

- **BPM:** 68-82 · **Instruments:** Low analog sub drone, sparse sonar ping
- **Foley:** Radar sweep hum, crisp target lock ping
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Clue visible before sweep reaches it
- Bright neon arcade UI clutter

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__dark-documentary.js`
- **Preview Image:** `docs/style-library/previews/lemo/dark-documentary.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/dark-documentary)
