# Luminous Temple Diorama (`mm/temple-diorama`)

- **ID:** `mm/temple-diorama`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Devotional narratives, Festival greetings (Diwali, Navratri), Epic atmospheric openers
- **Topic Tags:** indian, devotional, diwali, navratri, temple, diorama, festival, lamps

## Origin & Material Gaps

MotionLab original multi-plane parallax recipe implementing MotionMantra card mm/temple-diorama.

## Look & Palette

Atmospheric 2.5D multi-plane devotional diorama lit from below by warm oil diyas, drifting incense smoke, falling petals, and symmetrical carved stone arches.

- **Hexes:** #140B1E · #3B1F4A · #E3A23B · #FFD98A · #C2452D · #5FA8A0
- **Background:** `#140B1E` · **Primary:** `#3B1F4A` · **Accent:** `#E3A23B` · **Secondary:** `#FFD98A` · **Text:** `#FFD98A`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** EB Garamond · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Symmetrical nested stone doorways framing a raised central pedestal above y=1160.
- **Landscape (`1920×1080`):** Wide pillared mandapa depth planes pushing smoothly toward inner shrine.

## Motion Rules & Required Action

- **Required Example Motion:** Travel through lamp-lit depth planes as a figure gestures.
- **Cadence:** `30 fps`
- **Camera Grammar:** Slow continuous dolly-in across 5+ depth planes with restrained parallax, flickering diya light cones, rising embers/petals, and one deliberate blessing/lamp-raising gesture.
- **Transitions:** Warm golden light bloom cuts.

## Sound & Audio Mix

- **BPM:** 60-76 · **Instruments:** Tanpura drone, temple bells, slow mridangam
- **Foley:** Conch swell on reveal, soft flame crackle, bronze bell decay
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Flat unlit geometry
- Cluttered gold everywhere drowning focal silhouette
- Inconsistent deity attributes
- Hyperactive camera whip

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__temple-diorama.js`
- **Preview Image:** `docs/style-library/previews/mm/temple-diorama.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
