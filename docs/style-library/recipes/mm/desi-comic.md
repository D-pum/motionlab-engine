# Desi Comic Panels (`mm/desi-comic`)

- **ID:** `mm/desi-comic`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Indian history & biographies, Dramatic escapes & turning points, Punchy educational reels
- **Topic Tags:** indian, comic, amar, history, biography, shivaji, halftone, panels

## Origin & Material Gaps

MotionLab original comic-panel & halftone-action recipe implementing MotionMantra card mm/desi-comic.

## Look & Palette

Classic Indian comic-book grammar: bold ink outlines, offset halftone shading dots, warm newsprint cream paper, multi-panel grid assembly, and camera push into an active hero panel with SFX pop lettering.

- **Hexes:** #FFF7E0 · #E63946 · #1D3557 · #F1C453 · #2A9D8F · #111111
- **Background:** `#FFF7E0` · **Primary:** `#1D3557` · **Accent:** `#E63946` · **Secondary:** `#F1C453` · **Text:** `#111111`

## Typography & Captions (MotionLab Contract)

- **Display:** Archivo Black · **Body:** Inter · **Mono:** Space Mono
- **Caption Preset:** `kinetic-punch` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** 3-panel vertical comic layout inside safe zone zooming cleanly onto the active hero panel.
- **Landscape (`1920×1080`):** Horizontal multi-panel comic spread panning left-to-right.

## Motion Rules & Required Action

- **Required Example Motion:** Assemble panels, then show character action inside the selected panel.
- **Cadence:** `24 fps`
- **Camera Grammar:** Snap comic gutters and panel borders into place -> zoom/lock into the chosen panel -> animate inked hero action + halftone speed burst + SFX lettering pop.
- **Transitions:** Page-flip whip and comic gutter slam.

## Sound & Audio Mix

- **BPM:** 90-110 · **Instruments:** Orchestral stabs + tabla groove
- **Foley:** Crisp page-flip, ink swoosh, punch thud
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Borrowed commercial comic logos/IP
- Unreadable tiny speech balloons
- Static panel zooms without internal character motion

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__desi-comic.js`
- **Preview Image:** `docs/style-library/previews/mm/desi-comic.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
