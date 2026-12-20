# Security X-ray (`lemo/security-xray`)

- **ID:** `lemo/security-xray`
- **Pack:** `explainer-reference-23` · **Category:** Evidence Films
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Hidden-defect & smuggling explainers, Dual-energy scanning physics, Inside-the-box reveals
- **Topic Tags:** xray, security, scanner, airport, hidden, battery, inspection, physics

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Airport dual-energy X-ray monitor look: deep dark `#0B0F14` bay, organic-orange / mixed-green / dense-metal-blue false-color absorption, conveyor scan window, and specification card.

- **Hexes:** #0B0F14 · #151D26 · #E88B2E · #3BB54A · #2C7DF0 · #E6EDF3
- **Background:** `#0B0F14` · **Primary:** `#151D26` · **Accent:** `#2C7DF0` · **Secondary:** `#E88B2E` · **Text:** `#E6EDF3`

## Typography & Captions (MotionLab Contract)

- **Display:** IBM Plex Mono · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Conveyor X-ray viewport in upper safe zone with material legend (`ORGANIC / MIXED / METAL`) and readout card cleanly stacked.
- **Landscape (`1920×1080`):** Scanner monitor left, readout panel middle, telemetry rail right.

## Motion Rules & Required Action

- **Required Example Motion:** Reveal a hidden object through a scan of its container.
- **Cadence:** `30 fps`
- **Camera Grammar:** Opaque suitcase enters scan bay -> vertical X-ray scan curtain sweeps across container revealing internal dense-blue metal object + classification lock.
- **Transitions:** Scanner curtain wipe.

## Sound & Audio Mix

- **BPM:** 96-108 · **Instruments:** Low clinical ambient hum
- **Foley:** Conveyor belt whir, scanner beep, clear chime
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Hidden object visible outside scan curtain
- Missing dual-energy material color logic

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__security-xray.js`
- **Preview Image:** `docs/style-library/previews/lemo/security-xray.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/security-xray)
