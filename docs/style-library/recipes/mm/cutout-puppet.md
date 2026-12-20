# Paper Cut-out Puppets (`mm/cutout-puppet`)

- **ID:** `mm/cutout-puppet`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Kids stories & Panchatantra, Moral tales & light comedy, Character-led explainers
- **Topic Tags:** indian, kids, panchatantra, comedy, puppet, paper, moral, explainer

## Origin & Material Gaps

MotionLab original Canvas/GSAP recipe implementing MotionMantra card mm/cutout-puppet with shared core/stylePrimitives.js joint rig and squash-stretch.

## Look & Palette

Tactile hand-cut paper characters with visible paper grain, brass split-pins at articulated joints, and soft layered drop shadows on a proscenium backdrop.

- **Hexes:** #F4E9D4 · #E0703A · #2F5D8C · #F2C14E · #7A2E3B · #2B2B2B
- **Background:** `#F4E9D4` · **Primary:** `#E0703A` · **Accent:** `#F2C14E` · **Secondary:** `#2F5D8C` · **Text:** `#2B2B2B`

## Typography & Captions (MotionLab Contract)

- **Display:** Nunito · **Body:** Outfit · **Mono:** Space Mono
- **Caption Preset:** `kinetic-punch` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Proscenium theatre staging with 3 layered paper flats inside safe-zone bounds; ground contact well above caption band.
- **Landscape (`1920×1080`):** Side-on paper stage with parallax foreground foliage and backdrop hills.

## Motion Rules & Required Action

- **Required Example Motion:** Pivot layered paper limbs and compress the puppet on landing.
- **Cadence:** `12 fps`
- **Camera Grammar:** Camera glides smoothly at 30 fps while jointed puppets step on twos (12 fps) with paper wobble and squash-stretch on landing.
- **Transitions:** Paper slide transitions and crisp stop-motion cuts.

## Sound & Audio Mix

- **BPM:** 96-110 · **Instruments:** Santoor, plucked ukulele, marimba accents
- **Foley:** Paper rustle on cuts, crisp landing thump, wooden claps
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Perfectly smooth vector motion (destroys stop-motion paper charm)
- Floating feet lacking ground shadow
- Missing split pins on joints

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__cutout-puppet.js`
- **Preview Image:** `docs/style-library/previews/mm/cutout-puppet.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
