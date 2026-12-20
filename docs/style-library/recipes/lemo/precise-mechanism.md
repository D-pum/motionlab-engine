# Color-Coded Mechanism (`lemo/precise-mechanism`)

- **ID:** `lemo/precise-mechanism`
- **Pack:** `explainer-reference-23` · **Category:** Evidence Films
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Watch escapements & gearboxes, Mechanical advantage explainers, Lock & latch physics
- **Topic Tags:** mechanism, gears, watch, clockwork, engineering, ratios, mechanical, torque

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Precision mechanical plate on neutral warm grey `#F2F0EA`: driver, idler, and escapement gears carry consistent subsystem colors (`#DDA82E` power, `#3A9C8C` gear train, `#4E67C8` regulator) with exact interlocking angular ratios.

- **Hexes:** #F2F0EA · #222428 · #DDA82E · #3A9C8C · #4E67C8 · #D6D3C9
- **Background:** `#F2F0EA` · **Primary:** `#222428` · **Accent:** `#DDA82E` · **Secondary:** `#3A9C8C` · **Text:** `#222428`

## Typography & Captions (MotionLab Contract)

- **Display:** Inter · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Centered baseplate with 3 interlocked color-coded gears in safe area and ratio HUD below.
- **Landscape (`1920×1080`):** Horizontal gear train plate with callouts left and right.

## Motion Rules & Required Action

- **Required Example Motion:** Track force through linked moving parts with consistent colours.
- **Cadence:** `30 fps`
- **Camera Grammar:** Exact tooth-count gear ratio rotation (`ω2 = -ω1 * N1/N2`) while a glowing force pulse travels sequentially from gold barrel -> teal train -> indigo escapement.
- **Transitions:** Escapement step cut.

## Sound & Audio Mix

- **BPM:** 120 · **Instruments:** Harp / celesta mechanical pulse
- **Foley:** Crisp watch escapement ticks and brass clicks
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Gear teeth slipping/interpenetrating (wrong ratio)
- Subsystem colors changing between frames
- Parts moving without mechanical link

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__precise-mechanism.js`
- **Preview Image:** `docs/style-library/previews/lemo/precise-mechanism.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/precise-mechanism)
