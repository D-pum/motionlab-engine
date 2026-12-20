# Vox Grammar (`huashu/y2_vox`)

- **ID:** `huashu/y2_vox`
- **Pack:** `explainer-reference-23` · **Category:** Edit & Documentary
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Policy & news explainers, Document-to-data fact checks, Investigative summaries
- **Topic Tags:** vox, journalism, news, clipping, highlighter, chart, explainer, policy

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream huashu source code absent locally).

## Look & Palette

Tactile explainer-journalism desk look: warm cream tabletop, attributed paper clipping with yellow marker highlight swipe, hand-drawn red connector thread, and a crisp chart isolating the cited claim.

- **Hexes:** #EAE4D7 · #F7F4EC · #FFE042 · #D63426 · #16171A · #6D6A62
- **Background:** `#EAE4D7` · **Primary:** `#F7F4EC` · **Accent:** `#FFE042` · **Secondary:** `#D63426` · **Text:** `#16171A`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Attributed news clipping upper-left, red connector arrow leading down-right to proof chart inside safe zone.
- **Landscape (`1920×1080`):** Clipping left, red thread across desk, highlighted bar/line chart right.

## Motion Rules & Required Action

- **Required Example Motion:** Link an attributed clipping to a diagram and highlight the exact claim.
- **Cadence:** `24 fps`
- **Camera Grammar:** Clipping lands with paper shadow -> yellow marker wipes across exact quoted claim -> red thread draws to chart and lights the matching data bar.
- **Transitions:** Paper whip cut.

## Sound & Audio Mix

- **BPM:** 96-108 · **Instruments:** Pizzicato strings, upright bass, shaker
- **Foley:** Paper drop, marker squeak, crisp pin pop
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Unattributed fake clipping
- Highlighter missing the actual claim
- Chart unrelated to highlighted line

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/huashu__y2_vox.js`
- **Preview Image:** `docs/style-library/previews/huashu/y2_vox.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & huashu/y2_vox)
