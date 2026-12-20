# Painterly Storybook (`mm/painterly-storybook`)

- **ID:** `mm/painterly-storybook`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Bedtime & children's stories, Emotional biographies, Historical tales for young readers
- **Topic Tags:** indian, storybook, watercolor, gouache, kids, bedtime, eklavya, narrative

## Origin & Material Gaps

MotionLab original Canvas gouache + page-curl recipe implementing MotionMantra card mm/painterly-storybook.

## Look & Palette

Warm gouache and watercolor picture-book paintings on toothy cream paper with soft layered brush edges, gentle breathing idles, head turns, and page-turn reveals.

- **Hexes:** #F6EBD9 · #D98E5A · #6B8F71 · #3E5C76 · #E9C46A · #8C4A5A
- **Background:** `#F6EBD9` · **Primary:** `#D98E5A` · **Accent:** `#8C4A5A` · **Secondary:** `#6B8F71` · **Text:** `#3E5C76`

## Typography & Captions (MotionLab Contract)

- **Display:** EB Garamond · **Body:** Georgia · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Classic storybook spread panel with rounded watercolor vignette inside safe zone; paper gutter fold.
- **Landscape (`1920×1080`):** Two-page open book spread with curl reveal.

## Motion Rules & Required Action

- **Required Example Motion:** Turn a page into a painted scene with a head turn and secondary cloth motion.
- **Cadence:** `24 fps`
- **Camera Grammar:** Gentle drift across spread after smooth page-turn curl wipe; character breathing, head pivot, and trailing scarf wave.
- **Transitions:** Page-turn curl and watercolor edge bleed.

## Sound & Audio Mix

- **BPM:** 70-90 · **Instruments:** Piano, harp arpeggios, warm strings
- **Foley:** Crisp paper page-turn, soft wind rustle
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Plastic linear CSS gradients
- Textures swimming across moving limbs
- Jarring hard shock cuts

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__painterly-storybook.js`
- **Preview Image:** `docs/style-library/previews/mm/painterly-storybook.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
