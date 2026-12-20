# Claymation Story (`mm/clay-devotional`)

- **ID:** `mm/clay-devotional`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Warm family mythology stories, Kids moral tales, Tactile character vignettes
- **Topic Tags:** indian, clay, claymation, stopmotion, kids, family, dhruva, devotional

## Origin & Material Gaps

MotionLab original tactile clay-shader Canvas/SVG recipe implementing MotionMantra card mm/clay-devotional.

## Look & Palette

Handmade plasticine miniature aesthetic featuring matte clay forms with subtle thumbprint texture, warm tabletop softbox lighting, stepped 12fps on-twos poses, and discrete clay mouth replacements synced to beats.

- **Hexes:** #F1E3D3 · #D96C4F · #5B8E7D · #F4C95D · #3D405B · #8D5A97
- **Background:** `#F1E3D3` · **Primary:** `#D96C4F` · **Accent:** `#F4C95D` · **Secondary:** `#5B8E7D` · **Text:** `#3D405B`

## Typography & Captions (MotionLab Contract)

- **Display:** Nunito · **Body:** Outfit · **Mono:** Space Mono
- **Caption Preset:** `kinetic-punch` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Tabletop miniature stage with shallow foreground/background blur keeping character grounded in safe frame.
- **Landscape (`1920×1080`):** Miniature clay diorama workbench view.

## Motion Rules & Required Action

- **Required Example Motion:** Use stepped clay poses and mouth replacements for one spoken beat.
- **Cadence:** `12 fps`
- **Camera Grammar:** Smooth tabletop push at 30 fps; character body poses, sculpted eyebrow tilts, and discrete clay mouth replacements step cleanly on twos (12 fps) with subtle organic boil.
- **Transitions:** Stop-motion match cut.

## Sound & Audio Mix

- **BPM:** 90-110 · **Instruments:** Acoustic folk guitar, flute, light percussion
- **Foley:** Soft clay squish, wooden tabletop thud
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Glossy plastic CG shine
- Smooth 60fps spline body interpolation
- Mouth morphing smoothly instead of replacement shapes

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__clay-devotional.js`
- **Preview Image:** `docs/style-library/previews/mm/clay-devotional.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
