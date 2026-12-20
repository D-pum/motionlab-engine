# Nature Field Notes (`motionforge/nature-field-notes`)

- **ID:** `motionforge/nature-field-notes`
- **Pack:** `explainer-reference-23` · **Category:** Hand-drawn & Painting
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Wildlife & species profiles, Ecology & adaptation stories, National park & citizen science
- **Topic Tags:** nature, wildlife, ecology, bird, botany, field-notes, sketch, biology

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream motionforge source code absent locally).

## Look & Palette

Naturalist field journal on warm sage-parchment `#DFDDCD`: ink-drawn wildlife/botanical specimen taped onto plate card, magnifying zoom from silhouette to anatomical detail, and pinned handwritten observation note.

- **Hexes:** #DFDDCD · #F6F2E7 · #2B332A · #687A61 · #C66B3D · #8B8778
- **Background:** `#DFDDCD` · **Primary:** `#F6F2E7` · **Accent:** `#C66B3D` · **Secondary:** `#687A61` · **Text:** `#2B332A`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** EB Garamond · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Taped specimen plate centered in safe frame with hanging observation tag pinned beside target feature.
- **Landscape (`1920×1080`):** Plate left, magnified detail circle & hanging field notes right.

## Motion Rules & Required Action

- **Required Example Motion:** Move from specimen to detail and attach an observation to the correct feature.
- **Cadence:** `24 fps`
- **Camera Grammar:** Draw full specimen outline -> smooth zoom/pan to anatomical detail (e.g., heron beak/feather) + loupe ring -> leader pin drops field tag onto exact feature.
- **Transitions:** Journal page turn.

## Sound & Audio Mix

- **BPM:** 72-86 · **Instruments:** Acoustic guitar, woodwind, subtle wind
- **Foley:** Pen ink scratch, card pin click, soft paper tap
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Tag pointing to wrong anatomical region
- Generic glossy stock icon instead of hand-drawn plate

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/motionforge__nature-field-notes.js`
- **Preview Image:** `docs/style-library/previews/motionforge/nature-field-notes.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & motionforge/nature-field-notes)
