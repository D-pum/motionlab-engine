# Folk Story-Scroll (`mm/folk-scroll`)

- **ID:** `mm/folk-scroll`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Mythology, Panchatantra & Jataka folk tales, Festival & heritage storytelling
- **Topic Tags:** indian, mythology, panchatantra, jataka, folk, scroll, festival, heritage

## Origin & Material Gaps

MotionLab original SVG/Canvas/aeMotion recipe implementing MotionMantra Indian art-direction card mm/folk-scroll; MotionLab caption safe-band and LUFS audio rules govern.

## Look & Palette

Flat story-scroll illustration inspired by Indian painted Patachitra/folk scrolls: slender strict-profile figures, bold ink outlines, patterned horizontal borders, and symbolic skies.

- **Hexes:** #2A1233 · #1C3557 · #B8321F · #DDA82E · #F2E2B6 · #3F6E47
- **Background:** `#2A1233` · **Primary:** `#F2E2B6` · **Accent:** `#B8321F` · **Secondary:** `#DDA82E` · **Text:** `#1C3557`

## Typography & Captions (MotionLab Contract)

- **Display:** EB Garamond · **Body:** Georgia · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Scroll occupies safe frame (left>=118, right>=210, top>=295); figures walk on lower ground line above y=1160 while Stickman captions stay clear at y=1180..1350.
- **Landscape (`1920×1080`):** Horizontal wide scroll strip centered vertically with full fixed floral border.

## Motion Rules & Required Action

- **Required Example Motion:** Unroll a scroll, keep its border fixed and articulate a walking figure.
- **Cadence:** `24 fps`
- **Camera Grammar:** Lateral pan inside locked decorative scroll borders; alternate wide tableau, two-shot, and prop close-up.
- **Transitions:** Scroll unroll/roll wipe and hard rhythmic cuts on tabla beats.

## Sound & Audio Mix

- **BPM:** 72-88 · **Instruments:** Plucked strings, bansuri replies, light tabla
- **Foley:** Soft footsteps on contact, cloth rustle, brass bell on reveal
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Melting patterns
- Borders cut off or sliding with background
- Sliding figures without limb walk articulation
- Captions overlapping crowns or ornaments
- Fake pseudo-Sanskrit squiggles

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__folk-scroll.js`
- **Preview Image:** `docs/style-library/previews/mm/folk-scroll.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
