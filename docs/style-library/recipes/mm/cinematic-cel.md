# Cinematic Cel-Shaded Epic (`mm/cinematic-cel`)

- **ID:** `mm/cinematic-cel`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** War epics (Kurukshetra), Hero journeys, High-energy opening hooks
- **Topic Tags:** indian, epic, cel, anime, kurukshetra, war, hero, action, hook

## Origin & Material Gaps

MotionLab original two-tone SVG/Canvas cel-shading recipe implementing MotionMantra card mm/cinematic-cel.

## Look & Palette

High-drama theatrical cel-shaded epic look featuring crisp two-tone hard shadow blocks, rim highlights, diagonal speed lines, smear frames, and heroic low angles.

- **Hexes:** #0E1A2B · #22476B · #F25C2E · #FFC857 · #E8E4D8 · #6C2E8C
- **Background:** `#0E1A2B` · **Primary:** `#22476B` · **Accent:** `#F25C2E` · **Secondary:** `#FFC857` · **Text:** `#E8E4D8`

## Typography & Captions (MotionLab Contract)

- **Display:** Oswald · **Body:** Inter · **Mono:** JetBrains Mono
- **Caption Preset:** `kinetic-punch` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Dramatic low-angle hero silhouette against stormy sky with clear weapon/bow arc inside safe bounds.
- **Landscape (`1920×1080`):** Anamorphic battle vista with speed lines converging toward focal strike.

## Motion Rules & Required Action

- **Required Example Motion:** Stage anticipation, a decisive action and a held pose with follow-through.
- **Cadence:** `24 fps`
- **Camera Grammar:** Hold anticipation crouch -> rapid whip/impact shake + white impact frame -> crisp held hero pose with wind-blown hair & cloak.
- **Transitions:** Flash impact frames and radial zoom cuts.

## Sound & Audio Mix

- **BPM:** 100-130 · **Instruments:** Taiko + dhol hybrid, driving strings ostinato
- **Foley:** Bowstring snap, fast whoosh, metallic clash
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Muddy soft airbrush shading
- More than 2 shadow tones on characters
- Inconsistent armor details across cuts

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__cinematic-cel.js`
- **Preview Image:** `docs/style-library/previews/mm/cinematic-cel.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
