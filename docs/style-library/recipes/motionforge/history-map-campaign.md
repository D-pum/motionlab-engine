# History Map Campaign (`motionforge/history-map-campaign`)

- **ID:** `motionforge/history-map-campaign`
- **Pack:** `explainer-reference-23` · **Category:** Edit & Documentary
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Military & trade campaigns, Empire & border history, Exploration routes
- **Topic Tags:** history, map, campaign, battle, empires, borders, trade, geography

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream motionforge source code absent locally).

## Look & Palette

Antique cartographic survey map on warm parchment `#D8C9A9`: fixed coastal registration & compass rose, hatched territory zones, advancing crimson campaign arrows, and crisp dated cartouche plaques.

- **Hexes:** #D8C9A9 · #B9C1B7 · #A32A22 · #2D2720 · #E8DFCB · #5B6D5B
- **Background:** `#D8C9A9` · **Primary:** `#E8DFCB` · **Accent:** `#A32A22` · **Secondary:** `#5B6D5B` · **Text:** `#2D2720`

## Typography & Captions (MotionLab Contract)

- **Display:** EB Garamond · **Body:** Georgia · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Framed cartographic map sheet with compass rose and dated plaque cleanly anchored at bottom of safe box.
- **Landscape (`1920×1080`):** Wide parchment map with top title cartouche and date block bottom-left.

## Motion Rules & Required Action

- **Required Example Motion:** Animate verified, dated boundary changes with stable map registration.
- **Cadence:** `24 fps`
- **Camera Grammar:** Base coastline, mountain hachures, and river registration remain 100% locked while dated boundary hatching and campaign march arrow advance cleanly between T1 and T2 dates.
- **Transitions:** Cartographic fold cut.

## Sound & Audio Mix

- **BPM:** 76-92 · **Instruments:** Snare pulse, low strings, horn swell
- **Foley:** Parchment unroll, quill ink scratch, wooden marker thud
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Drifting coastline or misaligned city dots
- Undated unlabeled boundary blobs

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/motionforge__history-map-campaign.js`
- **Preview Image:** `docs/style-library/previews/motionforge/history-map-campaign.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & motionforge/history-map-campaign)
