# Tanjore Gold Relief (`mm/tanjore-gilded`)

- **ID:** `mm/tanjore-gilded`
- **Pack:** `indian-14` · **Category:** Indian Story & Mythology
- **Source / Version:** `motionmantra-indian` · `1.0.0`
- **Default Tier:** `tier1` · **Evidence Type:** `authored_direction`
- **Best For:** Devotional reels, Janmashtami & classical greetings, Heritage craft showcases
- **Topic Tags:** indian, tanjore, gold, krishna, devotional, luxury, festival, relief

## Origin & Material Gaps

MotionLab original clipped-metallic-sweep recipe implementing MotionMantra card mm/tanjore-gilded.

## Look & Palette

Regal Thanjavur-inspired devotional panel featuring deep crimson and emerald arches, round serene figures, and metallic raised gold-foil relief with gem inlays catching a traveling light sweep.

- **Hexes:** #7A0F14 · #0F4D3A · #D4AF37 · #F7E7A1 · #1A1A40 · #FFFFFF
- **Background:** `#7A0F14` · **Primary:** `#0F4D3A` · **Accent:** `#D4AF37` · **Secondary:** `#F7E7A1` · **Text:** `#FFFFFF`

## Typography & Captions (MotionLab Contract)

- **Display:** Playfair Display · **Body:** EB Garamond · **Mono:** IBM Plex Mono
- **Caption Preset:** `dossier-editorial` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Symmetrical Thanjavur cusped arch framing serene central silhouette inside safe zone.
- **Landscape (`1920×1080`):** Wide temple arch with symmetrical side pilaster relief ornaments.

## Motion Rules & Required Action

- **Required Example Motion:** Confine moving highlights to gold relief and jewellery on a posed figure.
- **Cadence:** `30 fps`
- **Camera Grammar:** Slow restrained devotional push-in; figure holds serene posture while metallic sheen mask travels strictly across clipped gold-foil & jewel paths.
- **Transitions:** Soft gold glint dissolve.

## Sound & Audio Mix

- **BPM:** 60-72 · **Instruments:** Veena, nadaswaram, shimmering temple bells
- **Foley:** Delicate bell shimmer on gem twinkle
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Flat yellow fill instead of metallic specular gradient
- Specular sweep leaking onto painted face/skin
- Cluttered frenetic motion

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/mm__tanjore-gilded.js`
- **Preview Image:** `docs/style-library/previews/mm/tanjore-gilded.jpg`
- **Credit:** MotionMantra Indian Story Card + MotionLab Original HyperFrames Implementation
