# 3D Data City (`3d/data-city`)

- **ID:** `3d/data-city`
- **Pack:** `three-preset-3` · **Category:** 3D (Three.js)
- **Source / Version:** `motionmantra-3d` · `1.0.0`
- **Default Tier:** `tier2a` · **Evidence Type:** `runnable_preset`
- **Best For:** Comparative numeric breakdowns, Financial & economic rankings, Volume/capacity visual proofs
- **Topic Tags:** 3d, data, city, towers, finance, comparison, ranking, statistics

## Origin & Material Gaps

Adapted from MotionMantra three/styles/data-city.js into MotionLab tier2a preset core/presets3d/dataCity.js with strict input validation, zero handling, multi-row >7 layout, and spatial audit.

## Look & Palette

Tier 2A Three.js preset rendering comparative values as rising glowing city towers inside an opaque urban skyline, validating inputs (rejecting negative/non-finite data, handling zeros and >7 items cleanly), and projecting safe-zone labels.

- **Hexes:** #070B16 · #F29E1F · #E0457B · #58C4DD · #141B33 · #FFFFFF
- **Background:** `#070B16` · **Primary:** `#141B33` · **Accent:** `#F29E1F` · **Secondary:** `#58C4DD` · **Text:** `#FFFFFF`

## Typography & Captions (MotionLab Contract)

- **Display:** Outfit · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Towers arranged in camera-safe arc or multi-row grid above caption band; projected labels clamped clear of edges and caption band.
- **Landscape (`1920×1080`):** Wide skyline sweep with generous horizontal tower spacing.

## Motion Rules & Required Action

- **Required Example Motion:** Animate correctly labelled towers for a small comparison with a shared scale.
- **Cadence:** `30 fps`
- **Camera Grammar:** Smooth orbital camera sweep around rising comparative towers while projected labels track tower caps smoothly inside safe zone.
- **Transitions:** Skyline whip cut.

## Sound & Audio Mix

- **BPM:** 108-120 · **Instruments:** Driving synth bass + arpeggio
- **Foley:** Subtle rising hydraulic hum + pop as each tower locks
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Silent truncation beyond 7 items
- Negative or non-finite values silently rendered
- Labels colliding with caption band or off-screen

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/3d__data-city.js`
- **Preview Image:** `docs/style-library/previews/3d/data-city.jpg`
- **Credit:** MotionMantra 3D Style Reference + MotionLab Tier 2A Adapter
