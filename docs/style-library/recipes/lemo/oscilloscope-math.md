# Oscilloscope Math (`lemo/oscilloscope-math`)

- **ID:** `lemo/oscilloscope-math`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Fourier series & harmonics, Acoustics & signal processing, Oscillation & wave physics
- **Topic Tags:** oscilloscope, math, fourier, signal, wave, physics, crt, electronics

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream source code absent locally).

## Look & Palette

Deep phosphor CRT screen `#040B06` featuring dotted engineering graticule, glowing emerald `#66FFAA` rotating epicycles/signal trace, explicit V/div & ms/div axis labels, and one swept parameter readout.

- **Hexes:** #040B06 · #0D2416 · #66FFAA · #2BB872 · #D9FFE8 · #FFC247
- **Background:** `#040B06` · **Primary:** `#0D2416` · **Accent:** `#66FFAA` · **Secondary:** `#FFC247` · **Text:** `#D9FFE8`

## Typography & Captions (MotionLab Contract)

- **Display:** IBM Plex Mono · **Body:** Source Code Pro · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Upper-middle CRT scope rectangle with labeled axes & live parameter HUD (`N = 1 -> 9 harmonics`); clear below y=1160.
- **Landscape (`1920×1080`):** Full-screen CRT graticule with epicycles left and waveform trace right.

## Motion Rules & Required Action

- **Required Example Motion:** Trace a signal with labelled axes and change one parameter.
- **Cadence:** `30 fps`
- **Camera Grammar:** Smooth phosphor trace from live rotating phasors/harmonics while harmonic count parameter steps cleanly (`N=1 -> N=3 -> N=7`), visibly squaring the wave.
- **Transitions:** CRT horizontal trigger sweep.

## Sound & Audio Mix

- **BPM:** 90-108 · **Instruments:** Pure sine/additive synth harmonic drone
- **Foley:** Rotary detent knob click on parameter change
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Unlabeled axes
- Static pre-drawn sine image
- Parameter value unchanged during clip

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/lemo__oscilloscope-math.js`
- **Preview Image:** `docs/style-library/previews/lemo/oscilloscope-math.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & lemo/oscilloscope-math)
