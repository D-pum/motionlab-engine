# Blob Simulation (`lemo/pip-simulation`)

- **ID:** `lemo/pip-simulation`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Natural selection & game theory, Epidemiology / spread rules, Probability & market distributions
- **Topic Tags:** simulation, population, agents, evolution, statistics, probability, blobs

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Warm minimalist simulation stage `#F6EFE4` with hundreds of color-coded seeded agents sorting into histogram buckets or spatial zones as a rule parameter visibly alters group proportions.

- **Hexes:** #F6EFE4 · #1C2331 · #4C6EF5 · #EE5A52 · #F2A93B · #37B28E
- **Background:** `#F6EFE4` · **Primary:** `#1C2331` · **Accent:** `#EE5A52` · **Secondary:** `#4C6EF5` · **Text:** `#1C2331`

## Typography & Captions (MotionLab Contract)

- **Display:** Outfit · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Simulation arena + live stacked bar/bucket readout centered inside safe zone, clear label top-left.
- **Landscape (`1920×1080`):** Wide 8-bucket population distribution floor with KPI counter top-right.

## Motion Rules & Required Action

- **Required Example Motion:** Demonstrate a seeded rule changing a population. Label the simulation.
- **Cadence:** `30 fps`
- **Camera Grammar:** Seeded deterministic trajectory updates for ~120 agents; rule switch at midpoint visibly shifts blue/coral traits across buckets while counter updates smoothly.
- **Transitions:** Clean generation reset snap.

## Sound & Audio Mix

- **BPM:** 104-118 · **Instruments:** Marimba ostinato + soft pluck
- **Foley:** Soft tactile pops as agents sort into buckets
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Unlabeled simulation passed off as measured empirical data
- Non-deterministic Math.random() agents
- Static chart without moving individual agents

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__pip-simulation.js`
- **Preview Image:** `docs/style-library/previews/lemo/pip-simulation.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/pip-simulation)
