# Toy-theatre paper collage (`anidoodle/paperCraft`)

- **ID:** `anidoodle/paperCraft`
- **Pack:** `explainer-reference-23` · **Category:** Materials & 3D
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Fables & coastal stories, Multi-stage theatrical explainers, Picture-book reels
- **Topic Tags:** papercraft, theatre, collage, diorama, occlusion, storybook, stage

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief (material gap: no standalone anidoodle recipe or standalone still present in source kit; grouped tile observed in guide/img/other/anidoodle-styles.jpg).

## Look & Palette

Nostalgic toy-theatre diorama built from layered colored cardstock flats (proscenium arch, velvet curtains, scalloped waves, harbor buildings) where cutout actors glide along hidden tracks between front and rear planes with true occlusion.

- **Hexes:** #DFD3BC · #C64133 · #2A5E7E · #E6B44C · #3F7054 · #24211E
- **Background:** `#DFD3BC` · **Primary:** `#C64133` · **Accent:** `#E6B44C` · **Secondary:** `#2A5E7E` · **Text:** `#24211E`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** Georgia · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Ornate paper proscenium frame inside safe box housing 4 depth-ordered cardstock flats and gliding paper actor.
- **Landscape (`1920×1080`):** Wide toy-theatre stage with curtains open left/right.

## Motion Rules & Required Action

- **Required Example Motion:** Move actors between paper flats with occlusion and stage depth.
- **Cadence:** `24 fps`
- **Camera Grammar:** Proscenium curtains part -> paper sailboat/actor slides behind foreground wave flat and in front of rear town flat with genuine layer occlusion and directional paper drop shadow.
- **Transitions:** Paper stage curtain close/open.

## Sound & Audio Mix

- **BPM:** 88-104 · **Instruments:** Accordion, pizzicato strings, glockenspiel
- **Foley:** Cardstock slide hiss, wooden track clack
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Actor floating in front of all layers without occlusion
- Flat digital shapes lacking cardstock drop shadow

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/anidoodle__paperCraft.js`
- **Preview Image:** `docs/style-library/previews/anidoodle/paperCraft.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog anidoodle/paperCraft)
