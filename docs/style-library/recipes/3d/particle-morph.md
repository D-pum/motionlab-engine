# Particle Morph 3D (`3d/particle-morph`)

- **ID:** `3d/particle-morph`
- **Pack:** `three-preset-3` · **Category:** 3D (Three.js)
- **Source / Version:** `motionmantra-3d` · `1.0.0`
- **Default Tier:** `tier2a` · **Evidence Type:** `runnable_preset`
- **Best For:** 3D kinetic hooks & word reveals, Brand/title intros, AI & neural data metaphors
- **Topic Tags:** 3d, particles, morph, logo, title, tech, ai, hook

## Origin & Material Gaps

Adapted from MotionMantra three/styles/particle-morph.js into MotionLab tier2a preset core/presets3d/particleMorph.js with glyph measurement, long-text wrapping, and spatial audit.

## Look & Palette

Tier 2A Three.js preset adapting MotionMantra's particle morph to MotionLab's local Three.js runtime, deterministic hf-seek, dynamic glyph measurement (no 10-character truncation), and MOTIONLAB_3D_AUDIT.

- **Hexes:** #07060F · #F29E1F · #E0457B · #58C4DD · #FFFFFF
- **Background:** `#07060F` · **Primary:** `#F29E1F` · **Accent:** `#E0457B` · **Secondary:** `#58C4DD` · **Text:** `#FFFFFF`

## Typography & Captions (MotionLab Contract)

- **Display:** Archivo Black · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `kinetic-punch` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Centered particle cloud inside 1080x1920 safe zone; final word scaled to fit width with clear caption band below.
- **Landscape (`1920×1080`):** Wide 1920x1080 framing with wider glyph bounds and smooth hold.

## Motion Rules & Required Action

- **Required Example Motion:** Resolve a seeded point cloud into a legible word at a narration cue.
- **Cadence:** `30 fps`
- **Camera Grammar:** Seeded Fibonacci sphere -> swirling torus knot -> deterministic morph locking cleanly into measured text glyphs at cue timestamp with stable final hold.
- **Transitions:** Particle dispersion or crisp match cut.

## Sound & Audio Mix

- **BPM:** 110-124 · **Instruments:** Warm analog swell + sub impact
- **Foley:** Whoosh swirl, resonant lock chime at word resolve
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Silent 10-character text truncation
- Unmeasured clipped glyphs
- Non-deterministic Math.random()
- Missing MOTIONLAB_3D_AUDIT

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/3d__particle-morph.js`
- **Preview Image:** `docs/style-library/previews/3d/particle-morph.jpg`
- **Credit:** MotionMantra 3D Style Reference + MotionLab Tier 2A Adapter
