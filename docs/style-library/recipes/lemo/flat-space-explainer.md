# Scale Zoom Explainer (`lemo/flat-space-explainer`)

- **ID:** `lemo/flat-space-explainer`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Cosmic/atomic scale comparisons, Astronomy & astrophysics, Big-number intuition explainers
- **Topic Tags:** space, scale, cosmos, powers-of-ten, astronomy, zoom, physics, explainer

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Friendly flat-geometric cosmos explainer inspired by powers-of-ten journeys: deep midnight indigo sky, golden orbit rings, a persistent reference probe/dot, and a live logarithmic unit ruler updating smoothly.

- **Hexes:** #14194A · #232B73 · #F6C846 · #58A6FF · #FFF6DC · #E85D4A
- **Background:** `#14194A` · **Primary:** `#232B73` · **Accent:** `#F6C846` · **Secondary:** `#58A6FF` · **Text:** `#FFF6DC`

## Typography & Captions (MotionLab Contract)

- **Display:** Outfit · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Concentric scale rings centered in upper-middle safe frame; anchored reference probe reticle + logarithmic unit bar below.
- **Landscape (`1920×1080`):** Headline left, expanding planetary/galactic scale disk right, bottom unit bar.

## Motion Rules & Required Action

- **Required Example Motion:** Keep a reference object visible as units and scale change.
- **Cadence:** `30 fps`
- **Camera Grammar:** Exponential scale pullback across 3 orders of magnitude (`10^0 m -> 10^3 km -> 10^6 km`) while persistent golden reference marker stays tracked and live ruler transitions cleanly.
- **Transitions:** Continuous zoom bridge (no hard jump).

## Sound & Audio Mix

- **BPM:** 84-100 · **Instruments:** Warm synth pad, gentle celesta arpeggio
- **Foley:** Subtle altitude whoosh and ruler tick on unit change
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Reference object disappears completely during zoom
- Static ruler units while scale changes

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__flat-space-explainer.js`
- **Preview Image:** `docs/style-library/previews/lemo/flat-space-explainer.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/flat-space-explainer)
