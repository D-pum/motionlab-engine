# Chibi Cartoon (`mm/chibi-cartoon`)

- **ID:** `mm/chibi-cartoon`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Kids mythology & comedy, Light-hearted explainers, Mascot-driven shorts
- **Topic Tags:** indian, chibi, cartoon, kids, comedy, mascot, hanuman, cute

## Origin & Material Gaps

MotionLab original bouncy SVG/Canvas rig recipe implementing MotionMantra card mm/chibi-cartoon.

## Look & Palette

Playful super-deformed cute cartoon style (2–3 heads tall) with soft outlines, clean pastel backdrops, sparkle eyes, comic reaction icons, and bouncy squash-and-stretch.

- **Hexes:** #FFF4E6 · #FF8FA3 · #7BC6CC · #FFD166 · #5E548E · #3D3D3D
- **Background:** `#FFF4E6` · **Primary:** `#FF8FA3` · **Accent:** `#FFD166` · **Secondary:** `#7BC6CC` · **Text:** `#3D3D3D`

## Typography & Captions (MotionLab Contract)

- **Display:** Nunito · **Body:** Outfit · **Mono:** Space Mono
- **Caption Preset:** `kinetic-punch` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Centered bouncy character stage on soft pastel horizon with reaction pop-ups above brow.
- **Landscape (`1920×1080`):** Clean horizontal stage with side reaction badges.

## Motion Rules & Required Action

- **Required Example Motion:** Show a readable reaction through a hop, squash and recovery.
- **Cadence:** `24 fps`
- **Camera Grammar:** Springy back-ease pop-ins for props, expressive vertical hop, landing squash, and cheerful recoil recovery.
- **Transitions:** Bubble iris wipe and snappy pop cuts.

## Sound & Audio Mix

- **BPM:** 110-128 · **Instruments:** Toy piano, marimba, pizzicato strings
- **Foley:** Boing spring, pop bubbles, light sparkle chime
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Realistic adult proportions
- Scary faces in kids stories
- Noisy high-detail backgrounds

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__chibi-cartoon.js`
- **Preview Image:** `docs/style-library/previews/mm/chibi-cartoon.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
