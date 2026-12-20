# Madhubani Line Art (`mm/madhubani`)

- **ID:** `mm/madhubani`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Marriage & nature folklore, Cultural heritage brands, Pattern-rich decorative explainers
- **Topic Tags:** indian, madhubani, mithila, lineart, folk, nature, culture, pattern

## Origin & Material Gaps

MotionLab original progressive ink-outline and motif-fill recipe implementing MotionMantra card mm/madhubani.

## Look & Palette

Mithila-inspired dense decorative line art on warm paper: bold double outlines, almond/fish eyes, peacock and lotus motifs, dense geometric hatching, and growing foliate borders.

- **Hexes:** #F3E6C4 · #C1272D · #1F3A93 · #F4B400 · #0B6E4F · #111111
- **Background:** `#F3E6C4` · **Primary:** `#C1272D` · **Accent:** `#F4B400` · **Secondary:** `#1F3A93` · **Text:** `#111111`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** EB Garamond · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Symmetrical thick double-ruled panel border with central motif filling safe frame cleanly.
- **Landscape (`1920×1080`):** Triptych or centered Mithila frame with vine borders along outer edge.

## Motion Rules & Required Action

- **Required Example Motion:** Draw an outline, fill the motifs and grow the border around the action.
- **Cadence:** `24 fps`
- **Camera Grammar:** Arc-length double-outline draw-on -> radial pigment/hatch bloom inside motifs -> outward vine-leaf border growth.
- **Transitions:** Vine-border wipe and floral reveal.

## Sound & Audio Mix

- **BPM:** 80-96 · **Instruments:** Harmonium drone, dholak, gentle acoustic hum
- **Foley:** Fine pen scratch during draw-on, soft brush bloom
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Empty unfilled patches inside figures
- Smooth 3D gradients
- Randomly flickering pattern fills across frames

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__madhubani.js`
- **Preview Image:** `docs/style-library/previews/mm/madhubani.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
