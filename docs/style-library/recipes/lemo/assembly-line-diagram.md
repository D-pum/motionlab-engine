# Assembly-Line Diagram (`lemo/assembly-line-diagram`)

- **ID:** `lemo/assembly-line-diagram`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Supply-chain & process explainers, Queue & bottleneck visualizations, Body/system anatomy tours
- **Topic Tags:** assembly, factory, conveyor, bottleneck, supply-chain, process, systems, diagram

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Industrial cutaway diagram on warm cream drafting ground: numbered factory stations linked by moving conveyor belts, pressure gauges, and queued crates piling up at a bottleneck station.

- **Hexes:** #F4EFE4 · #1E283A · #E2553E · #E2A93B · #3A7D7C · #D6CEC0
- **Background:** `#F4EFE4` · **Primary:** `#1E283A` · **Accent:** `#E2553E` · **Secondary:** `#E2A93B` · **Text:** `#1E283A`

## Typography & Captions (MotionLab Contract)

- **Display:** Oswald · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Elevated conveyor rail across middle safe frame linking 3 numbered stations with overhead queue gauge.
- **Landscape (`1920×1080`):** Wide multi-station cross-section factory track.

## Motion Rules & Required Action

- **Required Example Motion:** Track one object through connected stations and show a bottleneck.
- **Cadence:** `30 fps`
- **Camera Grammar:** Follow highlighted crate across Station 01 -> Station 02 -> stalled Station 03 while upstream crates compress, gauge needle hits red, and throughput counter drops.
- **Transitions:** Conveyor belt wipe and mechanical relay clunk.

## Sound & Audio Mix

- **BPM:** 112-124 · **Instruments:** Modular marimba pulse + bassline
- **Foley:** Conveyor hum, pneumatic stamp, warning alarm tick
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Disconnected floating boxes
- Unmoving crates
- Bottleneck shown only in text without queue buildup

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__assembly-line-diagram.js`
- **Preview Image:** `docs/style-library/previews/lemo/assembly-line-diagram.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/assembly-line-diagram)
