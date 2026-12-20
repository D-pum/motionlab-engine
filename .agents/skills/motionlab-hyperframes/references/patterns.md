# HyperFrames Patterns & Self-Heal Map

## 1. 4-Lane Shorts `index.html` Skeleton (`1080×1920`, `30 fps`)

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="./assets/gsap.min.js"></script> <!-- Bundled locally by MCP init_episode (or localize_starter_gsap for CLI-created episodes; engine_router.py does not localize GSAP) -->
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body, #root {
        width: 1080px; height: 1920px; overflow: hidden;
        position: relative; background: #0b0c0e;
      }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="60.0" data-width="1080" data-height="1920" data-fps="30">
      <!-- Lane 1: Sequential scenes timed to voice_timings.json -->
      <div id="s01_hook" data-composition-id="s01_hook" data-composition-src="compositions/s01_hook.html" data-start="0" data-duration="7.0" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:1;"></div>

      <!-- Lane 2: Optional 0.25s cut flash / overlay centered on cut -->
      <div id="flash-1" data-composition-id="flash_cut" data-composition-src="compositions/flash_cut.html" data-start="6.95" data-duration="0.25" data-track-index="2" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:20;"></div>

      <!-- Lane 3: Stickman captions generated from words.json -->
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="60.0" data-track-index="3" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:30;"></div>

      <!-- Lane 4: Audited LUFS-locked audio mix -->
      <audio id="master-mix" class="clip" src="mix.wav" data-start="0" data-duration="60.0" data-track-index="4" data-volume="1"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      const tl = gsap.timeline({ paused: true });
      tl.to({}, { duration: 60.0, ease: "none" }, 0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
```

## 2. Multi-Platform Shorts Safe-Box (IG Reels + TikTok + YT Shorts)

Inside scene sub-compositions (`compositions/s01_*.html`):

```css
.safe-box {
  position: absolute;
  left: 118px;
  right: 210px;   /* clears Reels/Shorts right icons; use <= 600px width or right: 260px in y: 950-1650 for TikTok */
  top: 295px;     /* clears top status/search bar across IG Reels, TikTok, Shorts */
  height: 850px;  /* keeps y: 1180-1350 clear for Stickman captions & bottom 570px clear of UI */
}
/* Minimum rendered font size everywhere on screen: >= 28px (SVG <text> inside scaled viewBoxes: >= 34-38). */
```

Reusable `compositions/flash_cut.html`:

```html
<template>
  <style>
    #root { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }
    #ef-wash { position: absolute; inset: 0; background: #fffdfa; opacity: 0; }
  </style>
  <div id="root" data-composition-id="flash_cut">
    <div id="ef-wash" data-layout-ignore></div>
  </div>
  <script>
    (function () {
      const tl = gsap.timeline({ paused: true });
      tl.fromTo("#ef-wash", { opacity: 0 }, { opacity: 0.85, duration: 0.05, ease: "power4.in" }, 0);
      tl.to("#ef-wash", { opacity: 0, duration: 0.16, ease: "power2.out" }, 0.05);
      window.__timelines = window.__timelines || {};
      window.__timelines["flash_cut"] = tl;
    })();
  </script>
</template>
```

## 3. Blender-Rendered Hero `<video>` Lane

Mount EEVEE/Cycles clips directly inside `index.html` or a scene `<template>` (muted if audio comes from `mix.wav`, or `data-has-audio="true"` if keeping clip foley):

```html
<video id="s03-blender-hero" class="clip" src="assets/renders/freewheel_cutaway.mp4"
  data-start="0" data-duration="8.5" muted playsinline
  style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;"></video>
```

Never call `.play()`, `.pause()`, or `.currentTime = ...` in JS—HyperFrames seeks `<video>` tags automatically.

## 4. Three.js `hf-seek` + `MOTIONLAB_3D_AUDIT` Starter

HyperFrames inlines `<template>` sub-compositions into the main `index.html` DOM and dispatches `hf-seek` with **global** `e.detail.time`, whereas `audit_3d_scene.py` opens each sub-composition standalone without `window.gsap`. Follow these three rules so multi-scene 3D works cleanly in both:
1. **Unique DOM/canvas IDs per scene** (e.g., `#stage3d-s03`, `#s03-root`, `#s05-root`) so two 3D scenes never collide on `document.getElementById(...)`.
2. **Global-to-local time conversion:** Compute `const isHosted = Boolean(document.querySelector('[data-composition-id="main"]')); const localT = isHosted ? (e.detail.time - SCENE_START) : e.detail.time;` and ignore events outside `[0, SCENE_DUR]`.
3. **Standalone `gsap` guard, active assets & shadow bias:** Guard `const tl = window.gsap ? window.gsap.timeline({ paused: true }) : null;` and update key text/clock DOM directly inside `renderAt(localT)`; set `light.shadow.bias = -0.001; light.shadow.normalBias = 0.02;` on shadow-casting spotlights. If assets, materials, or UV/index buffers change across `hf-seek`, return the active objects via `getAssets(t)` and mark mutated buffers with `.needsUpdate = true` so WebGL and `audit_3d_scene` observe them.

Also register a guarded timeline (`if (window.gsap) { window.__timelines = window.__timelines || {}; window.__timelines["s03_3d"] = window.gsap.timeline({ paused: true }).to({}, { duration: SCENE_DUR }, 0); }`) inside `s03_3d` (or mark `data-no-timeline` on the host `<div>` in `index.html`) so HyperFrames workers never stall 45 s on `sub_timeline_readiness_timeout` (use locally provisioned `./core/vendor/three/...` paths from the episode root, or `../core/` inside standalone modules under `compositions/`):

```html
<template>
  <style>#s03-root { position: absolute; inset: 0; overflow: hidden; } canvas { width: 100%; height: 100%; display: block; }</style>
  <div id="s03-root" data-composition-id="s03_3d" data-duration="8">
    <canvas id="stage3d-s03" class="clip" data-start="0" data-duration="8"></canvas>
  </div>
  <script type="module">
    import * as THREE from "./core/vendor/three/build/three.module.js";
    import { GLTFLoader } from "./core/vendor/three/examples/jsm/loaders/GLTFLoader.js";

    const SCENE_START = 12.0;
    const SCENE_DUR = 8.0;
    const canvas = document.getElementById("stage3d-s03");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    renderer.setSize(1080, 1920, false);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(35, 1080 / 1920, 0.1, 100);
    let hero = null;

    function renderAt(t) {
      if (hero) hero.rotation.y = t * 0.8;
      scene.updateMatrixWorld(true);
      renderer.render(scene, camera);
    }

    window.MOTIONLAB_3D_AUDIT = {
      THREE, canvas, camera, ready: false, assets: {},
      getLookAt: () => new THREE.Vector3(0, 0.5, 0),
    };

    const ready = new GLTFLoader().loadAsync("assets/hero/hero.glb").then(({ scene: m }) => {
      hero = m;
      scene.add(hero);
      window.MOTIONLAB_3D_AUDIT.assets.hero = hero;
      window.MOTIONLAB_3D_AUDIT.ready = true;
      renderAt(0);
    });
    window.__hf = window.__hf || {};
    window.__hf.buildReady = window.__hf.buildReady || {};
    window.__hf.buildReady["s03_3d"] = ready;

    window.addEventListener("hf-seek", (e) => {
      const isHosted = Boolean(document.querySelector('[data-composition-id="main"]'));
      const localT = isHosted ? (e.detail.time - SCENE_START) : e.detail.time;
      if (localT < -0.05 || localT > SCENE_DUR + 0.05) return;
      e.detail.waitUntil(ready.then(() => renderAt(localT)));
    });
  </script>
</template>
```

## 5. Crisp Pixel-Art `<canvas>` Rule (`pixel-rpg`, `hd-2d`)

For retro/16-bit beats, keep a genuine low-res logical buffer (`180×320` full portrait or `180×240` 3:4 stage) driven from `hf-seek`, with zero smoothing:

```css
canvas.pixel-stage { image-rendering: pixelated; image-rendering: crisp-edges; }
```
```js
ctx.imageSmoothingEnabled = false;
```

Round sprite and parallax camera offsets to integer logical pixels; never apply fractional CSS scale or blur filters.

## 6. Self-Heal Error Map (`hyperframes check` / `lint` & Render QC)

| Symptom / Error | Exact Fix |
|---|---|
| `gsap_timeline_registered_before_async_build` | Move `window.__timelines[id] = tl` **after** all `tl.fromTo(...)` calls (or inside the end of `document.fonts.ready.then(...)`). |
| Seek-back drift / stuck opacity | Replace every `gsap.from(...)` with `gsap.fromTo(...)` so start and end states are explicit. |
| `nested_clip_never_visible` | Remember nested `.clip` `data-start` counts from the composition root `0`, not its parent, and shows only while the parent is visible. |
| 45 s stall + blank scene render | Verify host `id`, scene `#root[data-composition-id]`, and `window.__timelines[key]` all share the exact same string ID. |
| `font_family_without_font_face` | Use a bundled HyperFrames font (`Inter`, `IBM Plex Mono`, `EB Garamond`, `Archivo Black`, `Playfair Display`, `Space Mono`, `Oswald`, `Outfit`, `JetBrains Mono`, etc.) or add `@font-face` via `assets/fonts/`. |
| Layout overlap / safe-zone warnings on grid/grain/SVG | Add `data-layout-ignore` on decorative backgrounds/connectors, or `data-layout-allow-safe-zone data-layout-allow-caption-zone data-layout-allow-overflow` on `#cap-band`. |
| Corrupted glyphs (``) or clipped titles | Write all HTML/JS/JSON in explicit UTF-8 and inspect `snapshot` PNGs + `master_sheet.jpg` at `1080×1920` phone scale after the final edit. |
