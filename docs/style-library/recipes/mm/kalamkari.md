# Kalamkari Textile (`mm/kalamkari`)

- **ID:** `mm/kalamkari`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Ramayana & Mahabharata episodes, Indian craft & textile heritage, Slow narrative epics
- **Topic Tags:** indian, kalamkari, textile, ramayana, mahabharata, crafts, heritage, cloth

## Origin & Material Gaps

MotionLab original woven-cloth + vegetable-dye bleed recipe implementing MotionMantra card mm/kalamkari.

## Look & Palette

Hand-painted Srikalahasti/Machilipatnam temple cloth aesthetic: earthy vegetable-dye madder red, indigo, and ochre registers divided by floral borders with soft dye reveals and woven cloth ripple.

- **Hexes:** #EADBC8 · #7A1F1F · #2E2A24 · #B5832B · #3E5641 · #5C2C1E
- **Background:** `#EADBC8` · **Primary:** `#7A1F1F` · **Accent:** `#B5832B` · **Secondary:** `#3E5641` · **Text:** `#2E2A24`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** EB Garamond · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Stacked horizontal narrative registers framed by scalloped lotus borders inside safe frame.
- **Landscape (`1920×1080`):** Continuous horizontal temple-cloth banner panning between registers.

## Motion Rules & Required Action

- **Required Example Motion:** Move between textile registers with a dye reveal and subtle cloth movement.
- **Cadence:** `24 fps`
- **Camera Grammar:** Smooth register-to-register pan across floral divider bands while organic dye-bleed masks fill penwork motifs and fabric softly ripples.
- **Transitions:** Floral divider pan and dye-soak transition.

## Sound & Audio Mix

- **BPM:** 70-90 · **Instruments:** Veena, mridangam, subtle nadaswaram phrases
- **Foley:** Cotton cloth rustle, reed pen scratch
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Neon digital colors
- Razor-clean vector edges without weave/bleed
- Missing floral register dividers

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__kalamkari.js`
- **Preview Image:** `docs/style-library/previews/mm/kalamkari.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
