# Warli Stick Ritual (`mm/warli`)

- **ID:** `mm/warli`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Village & harvest stories, Sustainability & nature cycles, Minimal rhythmic explainers
- **Topic Tags:** indian, warli, tribal, dance, harvest, sustainability, minimal, mural

## Origin & Material Gaps

MotionLab original procedural geometric crowd-rig recipe implementing MotionMantra card mm/warli.

## Look & Palette

Minimal tribal mural art on rich terracotta mud walls: white rice-paste geometric stick figures built from two joined triangles, circle heads, spiral tarpa dances, and rhythmic collective motion.

- **Hexes:** #7B3F2A · #A0522D · #F5F0E6 · #D9C7A7 · #3B2418 · #E8B04B
- **Background:** `#7B3F2A` · **Primary:** `#F5F0E6` · **Accent:** `#E8B04B` · **Secondary:** `#D9C7A7` · **Text:** `#F5F0E6`

## Typography & Captions (MotionLab Contract)

- **Display:** Montserrat · **Body:** Outfit · **Mono:** Space Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Flat frontal mud wall featuring central sun/tree mandala and circular tarpa dance ring inside safe zone.
- **Landscape (`1920×1080`):** Horizontal village frieze with spiral dance ring on center-right.

## Motion Rules & Required Action

- **Required Example Motion:** Build a rhythmic group dance around a fixed centre with grounded feet.
- **Cadence:** `24 fps`
- **Camera Grammar:** Locked frontal mud wall with slow subtle breathing push; figures orbit on the ritual circle while stepping feet remain anchored cleanly to the ground ring.
- **Transitions:** Chalk-white ring wipe and rhythmic beat cut.

## Sound & Audio Mix

- **BPM:** 90-110 · **Instruments:** Tarpa-style reed drone, frame drums, chorus claps
- **Foley:** Rhythmic foot stomps and hand claps on beat
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Adding facial features or multi-color fills to figures
- Realistic human anatomy
- Floating feet off dance ring

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__warli.js`
- **Preview Image:** `docs/style-library/previews/mm/warli.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
