# AE-style motion and camera

Use `core/aeMotion.js` in new HyperFrames compositions. MCP `init_episode` copies shared `core/` modules into the episode and localizes GSAP (`./assets/gsap.min.js`); `tools/engine_router.py` provisions shared `core/` modules for CLI-created episodes (preserving existing episode-local copies) without localizing GSAP. Existing production timelines keep their authored motion until migrated.

## Motion curves and emphasis

```js
import { registerAEEases, cutPunch, wordHits, createVirtualCamera } from "./core/aeMotion.js";

registerAEEases(gsap);

// A steep 85% influence whip and a 3% overshoot on a scale entrance.
tl.fromTo(hero, { x: -700 }, { x: 0, duration: 0.32, ease: "ae.whip" }, 1);
tl.fromTo(selection, { scale: 0 }, { scale: 1, duration: 0.24, ease: "ae.snap" }, 2);

// Supply the already-loaded words.json array in MotionLab's {w, s, e} format.
const emphasis = wordHits(words, ["service fee", "monopoly", "prices"], { strength: 0.8 });
const scale = cutPunch(4, [4, ...emphasis]); // 1.035 at the cut
```

`ae.in` and `ae.out` are exponential single-sided curves. `ae.whip` is the symmetric 85% influence speed graph. `ae.snap` rises to 1.03 in normalized tween space, then settles at 1.00. Use the same absolute timestamps for sound, typographic impacts and the camera.

## Shared camera

Create one instance with the production duration, resolution and cuts. Keep its clock global. Transition coordinates are in pixels and zoom is logarithmic travel. A positive x moves in the same screen direction before and after the cut. Only authored whip/zoom transitions receive the two-frame RGB/exposure flash.

```js
const camera = createVirtualCamera({
  width: 1920,
  height: 1080,
  duration: 60,
  fps: 30,
  cutTimestamps: [11, 28, 45],
  emphasis,
  push: 0.025,
  transitions: [
    { t: 11, kind: "directional", x: 300, duration: 0.32 },
    { t: 28, kind: "radial", zoom: 0.26, duration: 0.36 },
  ],
});
```

For Canvas compositions, draw the scene into separate full-frame canvases and composite them into the displayed canvas. A Three.js or video frame can also be a source. Keep the background in the first layer and the captions on their usual independent lane. Layer sources share the production resolution and must be separate from the output canvas.

```js
camera.paint(outputContext, [
  { source: background, depth: "background" },
  { source: heroCanvas, depth: "hero" },
  { source: typeCanvas, depth: "type" },
], globalTime);
```

During a hold, the camera pushes by 1.5–3% over each shot and its subtle global sway continues. Full-bleed backgrounds automatically scale to cover the view. The Canvas path uses two additional native draws during fast motion for directional and radial blur. Two RGB-separated exposure frames use reusable buffers. Ordinary holds use a single draw per layer and no effect buffers. It does not require WebGL or change existing Three.js materials.

For DOM compositions, put camera-only wrappers inside one visual surface. Set `data-ae-depth="background"`, `"hero"` or `"type"` on wrappers, plus `data-ae-cover` on full-frame backgrounds. Keep authored GSAP transforms on their children. Apply `camera.applyDOM(visualSurface, globalTime)` from the scene's seek callback. It uses axis-weighted native SVG blur and actual RGB channel offsets on flash frames. Its zoom blur is an isotropic approximation; the Canvas path samples along the zoom ray for spatial radial blur.

## HyperFrames seeking

```js
import { bindCameraTimeline } from "./core/aeMotion.js";

const tl = gsap.timeline({ paused: true });
bindCameraTimeline(tl, camera, (_sample, globalTime) => {
  drawScene(globalTime - shotStart); // draw the untransformed source
  camera.paint(outputContext, [{ source: sourceCanvas, depth: "background" }], globalTime);
}, { timeOffset: shotStart, duration: shotDuration });

window.__timelines = window.__timelines || {};
window.__timelines[compositionId] = tl;
```

The camera is sampled from the seek time rather than a wall clock. Use the authored black breath as a separate visual clip and keep it outside the camera effect surface. For quick numerical checks run `node --test tests/ae-motion.test.mjs`.
