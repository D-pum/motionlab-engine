# Timeline Chronicle (`motionforge/timeline-chronicle`)

- **ID:** `motionforge/timeline-chronicle`
- **Pack:** `explainer-reference-23` · **Category:** Edit & Documentary
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Company & product evolutions, Biographical timelines, Before-and-after historical milestones
- **Topic Tags:** timeline, chronicle, history, biography, company, milestones, anniversary

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream motionforge source code absent locally).

## Look & Palette

Museum-grade chronological exhibition look on deep green-slate `#142624`: giant cream year numerals, framed milestone plates suspended along a copper timeline rule, and smooth transitions comparing two eras.

- **Hexes:** #142624 · #1F3835 · #F2ECE1 · #D46E43 · #A49E92 · #26231F
- **Background:** `#142624` · **Primary:** `#F2ECE1` · **Accent:** `#D46E43` · **Secondary:** `#A49E92` · **Text:** `#F2ECE1`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Large year header top of safe zone, suspended framed plate centered above horizontal copper timeline rail.
- **Landscape (`1920×1080`):** Horizontal scrolling timeline rail with framed milestone cards above/below.

## Motion Rules & Required Action

- **Required Example Motion:** Anchor events to dates and reveal a change between two moments.
- **Cadence:** `30 fps`
- **Camera Grammar:** Timeline playhead glides along ticked rail from Moment A (`1978`) to Moment B (`1998`), swapping suspended museum frame + highlighting the concrete structural difference.
- **Transitions:** Horizontal rail track pan.

## Sound & Audio Mix

- **BPM:** 88-100 · **Instruments:** Warm marimba, cello pulse
- **Foley:** Timeline tick detents, soft framed-plate hang click
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Dates floating unattached to timeline ticks
- No legible delta shown between the two moments

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/motionforge__timeline-chronicle.js`
- **Preview Image:** `docs/style-library/previews/motionforge/timeline-chronicle.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & motionforge/timeline-chronicle)
