# Low-Poly 3D World (`3d/low-poly-world`)

- **ID:** `3d/low-poly-world`
- **Pack:** `three-preset-3` · **Category:** 3D (Three.js)
- **Source / Version:** `motionmantra-3d` · `1.0.0`
- **Default Tier:** `tier2a` · **Evidence Type:** `runnable_preset`
- **Best For:** Village, history & travel intros, Geography & watershed stories, Warm stylized worldbuilding
- **Topic Tags:** 3d, low-poly, terrain, river, village, storytelling, travel, landscape

## Origin & Material Gaps

Adapted from MotionMantra three/styles/low-poly-world.js into MotionLab tier2a preset core/presets3d/lowPolyWorld.js using core/poissonPlacement.js & core/studioStage.js.

## Look & Palette

Tier 2A Three.js preset building a faceted vertex-colored river valley with houses, sunset backdrop, samplePoissonXZ-grounded trees clear of river channel and camera path, and full terrain/occlusion spatial audit.

- **Hexes:** #F6B48A · #F29E1F · #E0457B · #3F8F5A · #4FA3C7 · #FFF0B3
- **Background:** `#F6B48A` · **Primary:** `#3F8F5A` · **Accent:** `#F29E1F` · **Secondary:** `#4FA3C7` · **Text:** `#FFFFFF`

## Typography & Captions (MotionLab Contract)

- **Display:** Outfit · **Body:** Inter · **Mono:** IBM Plex Mono
- **Caption Preset:** `swiss-clean` · **Minimum Rendered Size:** `28px`
- **Rule:** Stickman word-level captions stay in Lane 3 (`top: 1180px`, `height: 170px`, `left >= 118px`, `right >= 210px`) driven by Chatterbox Base + Whisper `words.json`.

## Framing & Safe Zones

- **Portrait (`1080×1920`):** Elevated river-bend flyover framing sunlit hills in upper 60% clear of bottom UI.
- **Landscape (`1920×1080`):** Cinematic valley flyover across river meander toward sunset disc.

## Motion Rules & Required Action

- **Required Example Motion:** Move through layered river terrain and check ground contact and occlusion.
- **Cadence:** `30 fps`
- **Camera Grammar:** Smooth spline flyover following river bend with guaranteed terrain height clearance and zero tree occlusion between camera and focal village.
- **Transitions:** Golden sun-flare cut.

## Sound & Audio Mix

- **BPM:** 84-96 · **Instruments:** Warm acoustic strings, gentle flute
- **Foley:** Soft valley breeze and distant river flow
- **MotionLab Audio Lock:** Bed `-43.0 LUFS ±1.5 LU` (TP `<= -22.0 dBFS`) at unity under voice; final mix `-16.0 LUFS ±1.5 LU` (TP `<= -1.5 dBFS`).

## Rejection Criteria

- Trees floating above or buried in terrain
- Trees spawning inside river channel or camera sightline
- Unbound non-deterministic seek

## Paths & Verification

- **Example Fixture:** `docs/style-library/examples/styles/3d__low-poly-world.js`
- **Preview Image:** `docs/style-library/previews/3d/low-poly-world.jpg`
- **Credit:** MotionMantra 3D Style Reference + MotionLab Tier 2A Adapter
