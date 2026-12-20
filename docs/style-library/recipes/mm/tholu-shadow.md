# Leather Shadow Puppets (`mm/tholu-shadow`)

- **ID:** `mm/tholu-shadow`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Epic hero/villain confrontations, Theatrical mythology, Dramatic folk performance
- **Topic Tags:** indian, tholu, shadow, puppet, theatre, epic, leather, folk

## Origin & Material Gaps

MotionLab original translucent-leather + optical-blur recipe implementing MotionMantra card mm/tholu-shadow.

## Look & Palette

Tholu Bommalata-inspired backlit glowing cloth screen with translucent jewel-toned perforated leather puppets, visible bamboo control rods, and optical blur/scale shifts as puppets approach or pull away from the screen.

- **Hexes:** #2B0F0E · #F2A65A · #C0392B · #16A085 · #F7DC6F · #0B0B0B
- **Background:** `#2B0F0E` · **Primary:** `#F2A65A` · **Accent:** `#C0392B` · **Secondary:** `#16A085` · **Text:** `#F7DC6F`

## Typography & Captions (MotionLab Contract)

- **Display:** EB Garamond · **Body:** Georgia · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Warm oil-lit parchment cloth screen framed top/sides inside safe area; puppets enter laterally on visible rods.
- **Landscape (`1920×1080`):** Wide backlit theatre stage with warm vignette.

## Motion Rules & Required Action

- **Required Example Motion:** Swing a jointed silhouette, varying its focus and size with screen distance.
- **Cadence:** `24 fps`
- **Camera Grammar:** Single glowing screen; jointed leather arm swings from control rod while depth-from-screen parameter drives both projected scale and optical shadow blur alongside warm lamp flicker.
- **Transitions:** Lamp flicker blackout cut.

## Sound & Audio Mix

- **BPM:** 70-100 · **Instruments:** Harmonium, mridangam rolls, finger cymbals
- **Foley:** Bamboo rod clack, leather tap, lamp crackle
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Opaque solid black silhouettes (wrong tradition)
- Missing perforated light holes or control rods
- Zero focus/scale change with depth

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__tholu-shadow.js`
- **Preview Image:** `docs/style-library/previews/mm/tholu-shadow.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
