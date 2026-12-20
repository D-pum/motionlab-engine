# Science Lab (`motionforge/science-lab`)

- **ID:** `motionforge/science-lab`
- **Pack:** `explainer-reference-23` · **Category:** Evidence Films
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Chemistry & pH demonstrations, Controlled variable experiments, Educational science explainers
- **Topic Tags:** science, lab, chemistry, titration, physics, biology, experiment, demo

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream motionforge source code absent locally).

## Look & Palette

Crisp laboratory demonstration aesthetic on clean pale slate `#EFF2F4`: vector-crisp Erlenmeyer flask & burette apparatus held fixed while one controlled variable (drop count / reagent pH) drives fluid color shift and a magnified reaction inset.

- **Hexes:** #EFF2F4 · #1A252C · #4FB3BF · #E0406C · #CBD5DC · #FFFFFF
- **Background:** `#EFF2F4` · **Primary:** `#1A252C` · **Accent:** `#E0406C` · **Secondary:** `#4FB3BF` · **Text:** `#1A252C`

## Typography & Captions (MotionLab Contract)

- **Display:** Outfit · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Apparatus right-center inside safe box, circular molecular callout top-left, pH/drop readout cleanly readable.
- **Landscape (`1920×1080`):** Lab bench glassware right, molecular zoom + control readout left.

## Motion Rules & Required Action

- **Required Example Motion:** Change one variable in fixed apparatus and make the effect legible.
- **Cadence:** `30 fps`
- **Camera Grammar:** Retort stand and glassware remain locked; burette valve turns, falling reagent drop ripples flask meniscus and flips indicator fluid from pale cyan to vivid phenolphthalein magenta as pH readout jumps.
- **Transitions:** Clean lab wipe.

## Sound & Audio Mix

- **BPM:** 96-110 · **Instruments:** Light marimba, clean synth pluck
- **Foley:** Glass tap, crisp liquid drop plink, indicator chime
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Glassware drifting out of position
- Multiple variables changing simultaneously without isolating cause

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/motionforge__science-lab.js`
- **Preview Image:** `docs/style-library/previews/motionforge/science-lab.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & motionforge/science-lab)
