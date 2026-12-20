# Finance Chart Grammar (`huashu/t3_finance_chart`)

- **ID:** `huashu/t3_finance_chart`
- **Pack:** `explainer-reference-23` · **Category:** Information & Keynote
- **Source / Version:** `motionlab-authored` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Market turning-point breakdowns, Earnings & macro comparisons, Inflation/rate timelines
- **Topic Tags:** finance, chart, economy, stocks, market, money, inflection, data

## Origin & Material Gaps

MotionLab original HyperFrames treatment authored from catalog brief & reference visual (upstream huashu source code absent locally).

## Look & Palette

High-clarity financial journalism chart grammar on crisp paper white `#FAF9F6`: hairline grid, axes build first, curve/candlesticks trace chronologically, and one red/teal turning-point marker isolates the exact inflection.

- **Hexes:** #FAF9F6 · #161B22 · #C92A2A · #1864AB · #868E96 · #E9ECEF
- **Background:** `#FAF9F6` · **Primary:** `#161B22` · **Accent:** `#C92A2A` · **Secondary:** `#1864AB` · **Text:** `#161B22`

## Typography & Captions (MotionLab Contract)

- **Display:** Inter · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Headline + source line top of safe box, clean plotted chart middle, isolated turning-point badge clearly visible above y=1160.
- **Landscape (`1920×1080`):** Full editorial FT/WSJ-style wide chart with callout pin.

## Motion Rules & Required Action

- **Required Example Motion:** Build axes, draw the data, then isolate the relevant turning point.
- **Cadence:** `30 fps`
- **Camera Grammar:** Strict 3-phase reveal: 1) axes & grid draw on -> 2) price line plots left-to-right -> 3) vertical drop-line + dim mask isolate the exact pivot date and delta.
- **Transitions:** Clean editorial rule wipe.

## Sound & Audio Mix

- **BPM:** 100-112 · **Instruments:** Muted pulse bass, crisp piano staccato
- **Foley:** Subtle ticker clicks while line draws, sharp ping on inflection lock
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Everything appearing pre-drawn
- Misleading truncated Y-axis without clear disclosure
- No isolated turning-point highlight

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/huashu__t3_finance_chart.js`
- **Preview Image:** `docs/style-library/previews/huashu/t3_finance_chart.jpg`
- **Credit:** MotionLab Original HyperFrames Treatment (Ref: MotionMantra catalog & huashu/t3_finance_chart)
