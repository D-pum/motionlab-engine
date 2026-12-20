# Thermal Camera (`lemo/thermal-camera`)

- **ID:** `lemo/thermal-camera`
- **Pack:** `explainer-reference-23` · **Category:** Evidence Films
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Heat loss & insulation audits, Thermal runaway & electronics heat, Urban heat island explainers
- **Topic Tags:** thermal, infrared, heat, energy, insulation, climate, camera, simulated

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Calibrated IR thermal imaging style using the Ironbow palette (deep violet -> magenta -> fiery orange -> white-hot), diagonal/vertical comparison wipe against visible geometry, temperature legend, and explicit simulated-reading disclosure.

- **Hexes:** #0E0A2A · #581280 · #CA345C · #F69424 · #FFF8C6 · #E8EDF2
- **Background:** `#0E0A2A` · **Primary:** `#581280` · **Accent:** `#F69424` · **Secondary:** `#CA345C` · **Text:** `#E8EDF2`

## Typography & Captions (MotionLab Contract)

- **Display:** IBM Plex Mono · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Building/component facade centered in safe zone with vertical/bottom Ironbow °C color bar and `SIMULATED READING` tag.
- **Landscape (`1920×1080`):** Split visible/thermal diagonal sweep across urban facade.

## Motion Rules & Required Action

- **Required Example Motion:** Reveal a heat pattern with a legend. Clearly mark simulated readings.
- **Cadence:** `30 fps`
- **Camera Grammar:** Split-line sweeps across architectural/device scene exposing glowing thermal leak plumes while spot reticle samples rising temperature values along the °C scale bar.
- **Transitions:** Shutter calibration click cut.

## Sound & Audio Mix

- **BPM:** 80-95 · **Instruments:** Sparse crystalline synth drone
- **Foley:** IR shutter NUC click, soft thermal scan sweep
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Missing temperature color scale legend
- Unmarked simulated readings implying real IR capture

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__thermal-camera.js`
- **Preview Image:** `docs/style-library/previews/lemo/thermal-camera.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/thermal-camera)
