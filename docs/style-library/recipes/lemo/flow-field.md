# Flow-field Wind Lines (`lemo/flow-field`)

- **ID:** `lemo/flow-field`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Aerodynamics & flight explainers, Ocean/wind currents, Weather & vortex physics
- **Topic Tags:** flow, wind, aerodynamics, planes, trails, contrails, vector, fluid, weather

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief (material gap: neither recipe code nor reference still present in source kit).

## Look & Palette

Crisp aerodynamic / fluid-dynamics streamline study: deep slate backdrop, deterministic curl/potential vector advection trails colored by speed, clean obstacle silhouette, and explicit measured-vs-illustrative flow labeling.

- **Hexes:** #0B131E · #162536 · #4CE0D2 · #F4B942 · #FF6B4A · #E9F1F7
- **Background:** `#0B131E` · **Primary:** `#162536` · **Accent:** `#4CE0D2` · **Secondary:** `#F4B942` · **Text:** `#E9F1F7`

## Typography & Captions (MotionLab Contract)

- **Display:** Outfit · **Body:** Inter · **Mono:** Space Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Airfoil / sphere obstacle centered at mid-upper safe zone with horizontal streamline trails flowing left-to-right and speed bar below.
- **Landscape (`1920×1080`):** Full-bleed wind-tunnel cross-section with velocity scale bar.

## Motion Rules & Required Action

- **Required Example Motion:** Advect trails through a vector field and identify measured or illustrative flow.
- **Cadence:** `30 fps`
- **Camera Grammar:** Analytical seeded streamline advection integrated deterministically from `t` (never accumulating state across seeks) around a clean wing/cylinder with wake vortices & velocity badge.
- **Transitions:** Clean wind-streak wipe.

## Sound & Audio Mix

- **BPM:** 88-104 · **Instruments:** Filtered airy synth chord, subtle pulse
- **Foley:** Wind tunnel air bed, crisp chime on vortex highlight
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Unlabeled decorative swooshes
- Non-deterministic particle trails that drift on reverse seek
- Missing measured/illustrative flow badge

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__flow-field.js`
- **Preview Image:** `docs/style-library/previews/lemo/flow-field.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog lemo/flow-field)
