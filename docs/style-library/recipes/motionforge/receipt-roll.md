# Receipt Roll (`motionforge/receipt-roll`)

- **ID:** `motionforge/receipt-roll`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Hidden-fee & price breakdowns, Cost-of-living comparisons, Startup unit economics
- **Topic Tags:** receipt, finance, prices, fees, cost, budget, shopping, breakdown

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream motionforge source code absent locally).

## Look & Palette

Tactile thermal-printer breakdown on dark espresso-charcoal `#231F1C`: matte black printer slot extruding a serrated cream paper tape line by line with monospace item prices, hidden fees highlighted, and exact total reconciliation.

- **Hexes:** #231F1C · #F6F3EC · #1B1917 · #D93829 · #7E7870 · #12100E
- **Background:** `#231F1C` · **Primary:** `#F6F3EC` · **Accent:** `#D93829` · **Secondary:** `#7E7870` · **Text:** `#1B1917`

## Typography & Captions (MotionLab Contract)

- **Display:** Archivo Black · **Body:** IBM Plex Mono · **Mono:** IBM Plex Mono
- **Caption Preset:** `tactical-mono` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Printer slot positioned near upper third of safe zone; serrated paper strip feeds downward cleanly above y=1160.
- **Landscape (`1920×1080`):** Printer slot centered left, reconciled total stamp callout right.

## Motion Rules & Required Action

- **Required Example Motion:** Print itemized costs and demonstrate that the total reconciles.
- **Cadence:** `30 fps`
- **Camera Grammar:** Receipt steps down in crisp thermal-printer feed increments as each itemized cost prints, followed by a running sum highlight and final reconciled TOTAL + crimson audit stamp.
- **Transitions:** Paper tear cut.

## Sound & Audio Mix

- **BPM:** 116-126 · **Instruments:** Tight pizzicato groove
- **Foley:** Thermal printer stepper buzz per line, crisp paper tear
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Arithmetic total not matching printed line items
- Flat white card without serrated edge or printer slot

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/motionforge__receipt-roll.js`
- **Preview Image:** `docs/style-library/previews/motionforge/receipt-roll.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & motionforge/receipt-roll)
