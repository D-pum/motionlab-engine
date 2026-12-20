# 16-bit Pixel Mythology (`mm/pixel-mythology`)

- **ID:** `mm/pixel-mythology`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Gamer-focused mythology quests, Trials & level-up explainers, Interactive-style storytelling
- **Topic Tags:** indian, pixel, 16bit, rpg, quest, gaming, retro, nachiketa

## Origin & Material Gaps

MotionLab original integer pixel-buffer recipe implementing MotionMantra card mm/pixel-mythology per HyperFrames crisp-pixel rule.

## Look & Palette

Retro 16-bit console quest aesthetic using an integer-scaled offscreen pixel buffer (`imageSmoothingEnabled = false`), Bayer dithering, stepped sprite frames, HP/quest HUD, and console block wipes.

- **Hexes:** #1B1B2F · #2E4057 · #F2A541 · #E94F37 · #A7C957 · #F5F3F5
- **Background:** `#1B1B2F` · **Primary:** `#2E4057` · **Accent:** `#F2A541` · **Secondary:** `#E94F37` · **Text:** `#F5F3F5`

## Typography & Captions (MotionLab Contract)

- **Display:** Space Mono · **Body:** IBM Plex Mono · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** 180x320 logical pixel buffer scaled cleanly by 6x integer factor (`1080x1920`), keeping quest bar & sprite inside safe zone.
- **Landscape (`1920×1080`):** 320x180 logical pixel buffer scaled cleanly by 6x (`1920x1080`).

## Motion Rules & Required Action

- **Required Example Motion:** Animate a stepped sprite action and a pixel-aligned wipe at 30 fps output.
- **Cadence:** `10 fps`
- **Camera Grammar:** Integer-aligned camera pan, 8-12fps stepped sprite walk/leap frames, screen-shake on hit, and discrete pixel-grid curtain wipe.
- **Transitions:** 16-bit tiled block wipe and console flash.

## Sound & Audio Mix

- **BPM:** 110-140 · **Instruments:** Chiptune square/triangle waves in raga intervals
- **Foley:** 8-bit jump chirp, coin/quest chime, retro impact thud
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Blurry anti-aliased pixel scaling
- Mixed pixel grid sizes
- Smooth modern CSS gradients

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__pixel-mythology.js`
- **Preview Image:** `docs/style-library/previews/mm/pixel-mythology.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
