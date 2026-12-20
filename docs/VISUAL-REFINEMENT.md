# 3D visual refinement

Use this pass when physical 3D carries a shot. Its purpose is to make the chosen style visually credible at the actual camera distance and phone-size crop. The Director still chooses the visual grammar first. Blueprint, low-poly, clay, toy and deliberately flat treatments may require clean surfaces, stylized lighting or simplified silhouettes.

## Production loop

1. Lock the main subject, camera, action, dimensions and style. Render a blockout or base frame at the shot's real angle.
2. Inspect the base frame at delivery resolution (via snapshot or decoded frame) and at phone size (e.g., `540×960` preflight). Record the visible defect, its location and the intended correction in the shot's production plan.
3. Choose only the applicable techniques below. Finish geometry and material first, then the motivated lighting and scene integration; add atmospheric effects where they clarify depth or action.
4. Use the existing spatial audit on live Three.js scenes, registering active hero objects in `assets` or `getAssets(t)` and marking runtime buffer/index mutations with `needsUpdate = true`. Inspect `material_warnings` alongside spatial checks, run `visual_preflight` for beginning, middle and end (it outputs `540×960` preview frames for phone-size inspection; use full-resolution `hyperframes_snapshot` captures or decoded video frames for delivery-resolution inspection), and fix identified defects. Compare with the base images when available. By default the audit writes `audit_3d_<scene-stem>.json` beside the scene (MCP returns `report_path` and `returncode`), and each preflight returns a separate `report_path` and `strip_path`. Keep those references in the shot review when they help a later edit.
5. Run HyperFrames check, full-resolution snapshot and delivery export QC. Use full-resolution snapshots or the decoded export frames for delivery-resolution visual review, and record measurable costs for expensive techniques.

## Shot record

Add an optional visual_refinement object to applicable shots:

    {
      "goal": "Industrial pump with believable painted metal and grounded weight",
      "renderer": "three",
      "techniques": [
        {
          "technique": "edge_wear",
          "location": "Pump skid exposed front edge",
          "problem": "Uniform paint conceals the material's use",
          "action": "Small exposed steel nicks at the service edge",
          "expected": "Visible wear concentrated where tools contact",
          "status": "implemented"
        }
      ],
      "review": {
        "frames_s": [0, 2, 4],
        "observations": [""],
        "approved": false
      }
    }

Declare each shot's top-level tier as `tier1` (native HyperFrames), `tier2a` (Three.js) or `tier2b` (EEVEE). Use renderer three or eevee in visual_refinement, and use status planned, implemented or omitted. Mark approved after inspecting renders and resolving the recorded visual problems. A stylized 3D shot can record its intended simplification under goal or an omitted entry with the reason in action.

## Technique selection

The following are a menu of techniques. Choose those whose visual effect is visible in the shot.

| Technique | When and where | Three.js delivery | Blender EEVEE delivery |
| --- | --- | --- | --- |
| Geometry displacement | Rock edges, ground relief, eroded silhouettes | Modest subdivided mesh or baked geometry; use bump for tiny relief | Geometry or baked displacement |
| Procedural textures | Painted metal, wood grain, masonry and cloth | Baked maps or createRefinedSurface for metal, concrete and rubber | Procedural shader inputs, bake for GLB |
| Alpha masking | Foliage and thin material cutouts | Alpha test with opaque render queue; inspect shadow and sorting | Alpha-masked material |
| Fractal trees | Dense outdoor growth | Authored simplified branches, instanced foliage; use deterministic placement | Curves or geometry nodes, simplify distant trees |
| Soft shadows | Major light source and grounded hero | Existing PCF key and contact shadow; tune bounds and bias | Appropriate light size and shadow sampling |
| Planar reflections | Visible calm water or mirror | One limited-resolution reflected view when essential | Use reflected lighting or camera-appropriate reflection techniques |
| Flow map distortion | Directional moving water | Local shader with time-based UV warp, bounded repeat | Animated texture or material nodes |
| Particle systems | Dust, mist, spray, sparks | Seeded point/instance motion from absolute seek time | Deterministic or baked simulation |
| Ambient occlusion | Crevices, bolts, feet and contact | Bake AO into GLB or use contact shadows, inspect darkening | Baked AO and contact lighting |
| Volumetric lighting | Motivated shaft through an opening | Selective composited shafts or lightweight meshes/shader | Short pre-rendered volumetric clip |
| Poisson disk sampling | Vegetation, debris, stones | Seeded XZ placement via `samplePoissonXZ` (`core/poissonPlacement.js`) with minimum spacing; instance repeated geometry | Geometry nodes or seeded authoring |
| Texture splatting | Terrain material transitions | Small bounded layer count, masks or baked atlas | Mix terrain masks, bake if exporting GLB |
| Turbulence textures | Waterfall threads, smoke, irregular flow | Analytic seeded shader or pre-rendered clip | Procedural animation or baked effect |
| Edge wear | Exposed working edges, handles, tool paths | Beveled geometry, local masked material or detail mesh | Curvature masks and authored wear, bake maps |
| Subsurface scattering | Backlit vegetation, skin, wax | Baked translucency cues or lightweight shader when appropriate | Pre-render when transmission is central |
| Global illumination | Natural bounced light and coherent color | `core/studioStage.js` (`RoomEnvironment`, motivated key/rim/fill, PCF + contact shadows); scene-specific baked maps remain deferred unless matched benchmarks earn them | EEVEE light probes or baked lighting |

For live PBR GLBs keep metric proportions and match the material maps to the physical surface size. Author geometry roughness only where it changes the silhouette. Apply dust, wear and damage where contact, exposure or aging would create them. Keep clean engineered, food-safe, pristine or stylized objects appropriately clean. Treat ambient occlusion and image-based lighting as approximations of indirect lighting; judge the resulting frame.

## Shared Three.js implementation

MCP-initialized episodes (`init_episode`) provision the pinned renderer, camera and material helpers, and selected Three.js add-ons through [hyperframes_runtime.py](../tools/hyperframes_runtime.py) and [sync-three.mjs](../core/sync-three.mjs), and localize the starter GSAP asset (`./assets/gsap.min.js`). For a CLI-created episode, run [engine_router.py](../tools/engine_router.py) with the episode path after writing its plan so shared `core/` modules and Three.js imports are available before building the scene; note that `engine_router.py` does not localize GSAP for CLI-created episodes (localize GSAP separately, e.g., via `localize_starter_gsap`). Use these local imports for new scenes with inline modules resolved from the episode root.

```js
import * as THREE from "./core/vendor/three/build/three.module.js";
import { GLTFLoader } from "./core/vendor/three/examples/jsm/loaders/GLTFLoader.js";
import { createRefinedSurface } from "./core/visualRefinement.js";
```

A separate script under `compositions/` uses `../core/` for the same imports. Keep the GLB and baked texture dependencies local. Use a single Three.js version for each scene.

- Reuse [core/studioStage.js](../core/studioStage.js) as the default live Three.js lighting setup (`RoomEnvironment`, ACES Filmic tone mapping, motivated key/rim/fill, PCF shadows, beveled blocks, contact shadows, opaque material enforcement, and stage disposal).
- Import `createRefinedSurface` from [core/visualRefinement.js](../core/visualRefinement.js) for deterministic `paintedSteel`, `bareSteel`, `concrete` and `rubber` with procedural color, roughness and bump maps. Options include `color`, `seed`, `size`, `repeat`, `grain`, `wear`, `roughness`, `metalness` and `scale` (bump scale). Share the same material across matching surfaces. The material and its textures are included in the existing stage disposal path when attached to the scene.
- Import `createAirborneDust` from [core/visualRefinement.js](../core/visualRefinement.js) for a bounded seeded particle field. Attach its object to the scene and call `seek(t)` from `hf-seek`. Position it in the relevant lit space. Its shader uses an additive effect; never apply opaque-material cleanup to the particle object itself.
- Import `samplePoissonXZ` from [core/poissonPlacement.js](../core/poissonPlacement.js) when a scene needs seeded minimum-distance XZ scatter (see [Seeded minimum-distance placement](#seeded-minimum-distance-placement)). Existing runtime provisioning preserves frozen local copies in older episodes without migrating them automatically.
- Keep physical adjustments scene-specific: exposed bevels, bolts, seams, masks, scale-aware roughness, light position and shadow frustum belong in the shot.
- Export authored procedural Blender nodes as baked PBR maps when they are needed in a GLB, or render the shot in EEVEE when its appearance depends on specialized shading.

### Existing production examples

Inspect the relevant editable source before writing a new technique. The production folders are local examples and may be absent in another checkout.

| Visual problem | Existing implementation | Scope |
| --- | --- | --- |
| Flat metal, hard edges, weak contact | [Workshop source](../productions/visual-refinement-test/compositions/workshop.js) and [comparison](../productions/visual-refinement-test/comparison.jpg) | Shared procedural surface maps, bevels, localized wear, soft shadows, contact shadows, dust and environment lighting. |
| Terrain, grass and tree distribution | [Cannae terrain](../productions/s1e02-cannae-216bc/gate0.js) | Historical scene-specific example (with Constantinople) using displaced grid, vertex-colour terrain blending, seeded grass and instanced trees; preserve older episodes unedited and use [core/poissonPlacement.js](../core/poissonPlacement.js) for new minimum-spaced XZ scatter. |
| Moving water, foam and mist | [Atlantic scene](../productions/mincemeat-briefcase/assets/render/atlantic.py) and [Seraph drop](../productions/mincemeat-briefcase-56s/assets/render/seraph_drop.py) | Procedural colour/bump, waves, displaced ocean and turbulent foam. Adapt the material and motion to the new location. |
| Visible atmosphere and motivated light | [EEVEE corridor](../productions/smoke-3tier-e2e/assets/eevee_chase/scene.py) and [studio renderer](../tools/blender_eevee.py) | Existing volume and lighting setup. Use the shared renderer to choose consistent settings. |
| Natural bounced light in a static set | [Aloof Desk builder](../tools/build_aloof_desk.py) and [lightmap](../assets/sets/aloof_desk/aloof_desk_lightmap.png) | Author-time direct/indirect diffuse bake with dedicated UVs. An isolated runtime binding was validated in Phase 4C; adoption was deferred in favor of `core/studioStage.js` default lighting. |

### Available techniques that need shot-specific validation

- **Alpha masking.** use `alphaTest` or glTF MASK with an opaque material queue. Check foliage silhouettes and cast shadows.
- **Reflections and water.** local `objects/Reflector.js` and `objects/Water.js` are available. Keep reflection targets bounded and set the water time uniform from absolute seek time. `Water2.js` has an installed flow-map implementation whose default timer accumulates delta time. Adapt it to absolute time or use an authored seek-safe flow shader before delivery.
- **AO.** use baked `aoMap` or the shared contact-shadow helper first. In Three.js (`0.187.0`), `aoMap.channel` defaults to `0` (`uv`) unless set to `1` (`uv1`), so AO does not automatically require UV1. The local `SSAOPass.js` and `GTAOPass.js` generate randomized data during initialization. A live AO path needs deterministic initialization and measured render cost before wider use.
- **Organic geometry and subsurface scattering.** Blender's Geometry Nodes supports Poisson disk placement with minimum spacing and a seed, and live Three.js scenes can use [core/poissonPlacement.js](../core/poissonPlacement.js). Use native noise, displacement, material mixing and Principled BSDF subsurface inputs when the shot warrants them. Bake suitable PBR channels into the GLB or keep specialized shading in an EEVEE clip.

The add-ons are provisioned for use on demand. Keep custom render targets and effects under explicit scene cleanup, and verify the actual result with the spatial audit and visual preflight. No effect is enabled globally.

## Material readiness and UV audit

[workflows/audits/audit_3d_scene.py](../workflows/audits/audit_3d_scene.py) (invoked directly or via MCP `audit_3d_scene`, writing `audit_3d_<scene-stem>.json` beside the scene by default and returning `report_path` and `returncode`) inspects registered hero meshes—including nested meshes and active `geometry.groups`—after each existing timeline seek (`assets` or `getAssets(t)`), and is covered by [tests/test_audit_3d_uv.py](../tests/test_audit_3d_uv.py).

- **Additive `material_warnings`:** Every viewport audit entry emits a `material_warnings` array. Each item records `t` (first observed sampled timestamp), `asset`, `mesh`, `material`, `map`, `channel`, `attribute`, and `reason`.
- **Standard maps & UV channels:** Checks UV-dependent maps on built-in mesh materials, including color (`map`), `normalMap`, `bumpMap`, `roughnessMap`, `metalnessMap`, `alphaMap`, `aoMap`, `lightMap`, `emissiveMap`, `displacementMap`, specular maps, and active physical extension maps. Reads `texture.channel` directly: pinned Three.js WebGL supports channels `0–3` (`uv`, `uv1`, `uv2`, `uv3`), where glTF `TEXCOORD_0` maps to `uv` and `TEXCOORD_1` maps to `uv1`. `aoMap` does not automatically require `uv1`.
- **Detected issues vs legal/ignored cases:** Warns on missing, non-finite, structurally invalid, or completely collapsed required UVs (across active indices and draw ranges) and on unsupported channels (`>= 4`, negative, or non-integer). Repeating UVs outside `[0, 1]` are legal. Untextured plain materials without UV-dependent maps, environment maps (`envMap`), `matcap`/`gradientMap`, `Points`, and custom `ShaderMaterial`/`RawShaderMaterial` are outside these UV checks. Stylized models may still use UV-mapped textures when desired; UV requirements depend on the assigned materials rather than on whether a model is stylized.
- **Diagnostic workflow:** Warnings are diagnostic and do not alter audit pass/fail or exit codes. Resolve actionable warnings for intended UV-mapped materials (including textured stylized models) before delivery; document any intentional exception in the shot's `review` after visual inspection rather than enforcing a blanket UV gate on untextured/map-free materials or disallowing textured stylized treatments.
- **Known limitations:** Geometry range caching expects `needsUpdate = true` (buffer `version`), attribute/index reference replacement, or `drawRange`/`group` changes when mutating arrays in place; inspection runs only at sampled `--step` timestamps (short-lived changes between samples or past the final stepped sample may be missed); `onBeforeCompile` world-space UV overrides on standard materials may emit UV warnings requiring human/agent judgment. The audit does not validate lightmap bake fidelity, per-triangle UV area, all UV overlaps, or authoring-to-export visual parity.

## Seeded minimum-distance placement

[core/poissonPlacement.js](../core/poissonPlacement.js) provides a dependency-free ES module (zero Three.js, `Math.random()`, or clock reliance) provisioned into new episodes via `CORE_MODULES` in [tools/hyperframes_runtime.py](../tools/hyperframes_runtime.py) and tested by [tests/test_poisson_placement.mjs](../tests/test_poisson_placement.mjs) and [tests/test_placement_provisioning.py](../tests/test_placement_provisioning.py).

```js
import { samplePoissonXZ } from "../core/poissonPlacement.js";

const positions = samplePoissonXZ({
  bounds: { minX: -20, maxX: 20, minZ: -20, maxZ: 20 },
  minDistance: 1.5,
  seed: 2026,
  maxCount: 300,
  isExcluded: (x, z) => Math.abs(x) < 2,
  terrainHeight: (x, z) => terrainHeight(x, z),
});
```

- **Parameters & imports:** Import from `../core/poissonPlacement.js` under `compositions/` (or `./core/poissonPlacement.js` from inline root modules). Accepts `bounds` (`{ minX, maxX, minZ, maxZ }` in meters), positive `minDistance`, `seed` (default `1`), `maxCount` (default `1024`), `maxAttempts` (default `30`), `maxInitialAttempts`, and optional `isExcluded(x, z)` / `terrainHeight(x, z)` callbacks (omit when unused; `y` defaults to `0`). The example assumes a deterministic scene-defined `terrainHeight` function.
- **Usage & grounding:** Call once during scene initialization to position meshes or `InstancedMesh` matrices, keeping identical `seed` and world-space inputs across seeks. Choose a bounded `maxCount` and a `minDistance` matched to physical footprints, use `isExcluded` to protect clearings, roads, river banks, paths, and focal areas, and pair with `terrainHeight` and `getGroundedAssets` checks.
- **Guarantees & limits:** Accepted `{ x, y, z }` points strictly satisfy `minDistance` in XZ without relaxing separation to fill `maxCount`. Blocked terrain, disconnected regions separated by gaps wider than `2 * minDistance`, finite attempt limits, or infeasible density may return fewer than `maxCount` points (or `[]`). Rejects invalid numerical inputs (including non-finite `terrainHeight` returns, underflowed cell sizes, and unsafe-integer counts, attempts, or grid dimensions). It is not a biome or tree generator—never use it for deliberate army formations, regular grids, or authored layouts.

## Lighting decision and Aloof Desk benchmark

Standard live Three.js scenes default to [core/studioStage.js](../core/studioStage.js) lighting (`RoomEnvironment`, motivated directional key/rim, hemisphere fill, controlled exposure, ACES Filmic tone mapping, PCF shadows, and scene-appropriate contact shadows), adapting placement and intensity to the chosen style.

- **Phase 4C Aloof Desk outcome:** Adoption of the existing baked lightmap is **deferred**. Preserve [assets/sets/aloof_desk/aloof_desk.glb](../assets/sets/aloof_desk/aloof_desk.glb), [aloof_desk_lightmap.png](../assets/sets/aloof_desk/aloof_desk_lightmap.png), and [tools/build_aloof_desk.py](../tools/build_aloof_desk.py) untouched for potential future experiments; do not rebake the desk, auto-bind its lightmap, or build a shared baked-lightmap runtime. Baked lighting remains a scene-specific option only if distinct production requirements justify matched benchmarking and visual review.
- **Isolated benchmark summary (RTX 3050, hardware WebGL, `1080×1920`, `30 fps`, `H.264/NVENC`, `2` workers, `3 s` / `90` decoded frames):**
  - **Variant A (existing studio lighting):** `13.983 s` delivery / `2.377 s` preflight; spatial audit passed with exact seek.
  - **Variant B (`lightMapIntensity = 1.0`, identical camera, lights, exposure, tone mapping):** `24.702 s` delivery (`~77%` higher wall time) / `5.948 s` preflight; spatial audit passed with exact seek. Visual difference at midpoint was subtle (`mean_abs < 1` 8-bit level).
  - **Tuned B (separate exploratory run, `lightMapIntensity = 3.5` with reduced studio lights):** `24.744 s` delivery / `5.975 s` preflight; darker overall from altered lighting variables, so appearance cannot be credited solely to the lightmap.
- **Binding & scope limits:** `61` of `74` primitives carried `TEXCOORD_1` (`13` moving rig/screen primitives lacked `uv1`; shared materials were cloned so excluded meshes stayed un-lightmapped). Because Three.js adds `lightMap` irradiance onto existing indirect diffuse, double lighting must be controlled. These measurements cover one existing desk asset, one short `3 s` path, and one run set—do not extrapolate them into general performance guarantees or treat them as proof that all baked lighting is ineffective or that full GI is supported.

## RTX 3050 / 4 GB starting budgets

Read core/hwConfig.json for the current machine's configured limits. Use the portrait delivery resolution of 1080 x 1920 at 30 fps, one 2048 shadow map by default, hardware WebGL, and two HyperFrames workers when supported. Start procedural maps at 256–512 px; share maps/materials and use instances for repeated objects. Increase resolution only when the visible shot earns it. Keep particles bounded and prefer baked occlusion or simple contact shadows. Avoid stacking full-resolution post passes, reflection renders and volumetrics without measuring the cost. Route expensive water, subsurface or volume work to a short EEVEE video clip as appropriate.

Use the existing three-frame preflight target (5 seconds) and configured 15-second-beat render target in `hwConfig.json` as initial guidance. Both are hardware-dependent. The shared EEVEE renderer times warm-up separately from steady-state sample frames, chooses one delivery quality for the clip, and records the actual settings and cost. Inspect `quality_probes`, `quality_stage`, `render_cfg` and `within_budget` in its metrics. Pin a previously reviewed delivery profile with `--quality-stage 0` through `4` when reproducing an approved look. Stage 0 keeps the configured settings. Stages 1–4 progressively reduce cost. A budget miss remains visible in the metrics. Measure the matched baseline and refined render with identical host GPU, worker count, raster dimensions, FPS and quality. Record codec, frame count and elapsed wall time. Compare only runs with the same settings, noting startup cost and GPU fallback. A performance result alone cannot establish visual realism.

## Comparative review

Check the same frame times, subject scale, shot angle, and action in both variants. Review:

- Geometry: convincing proportions and highlights on the silhouette; no floating parts.
- Materials: scale-appropriate roughness, readable grain and local imperfections.
- Lighting: directional shadows, contact and color separation without crushed or clipped detail.
- Environment: motivated depth, restrained effects and clear focal subject.
- Stability: no temporal flicker, simulation drift, aliasing, or scene-specific rendering failure. The spatial audit records exact repeat matching. If hardware readback has a measured isolated one-level discrepancy, a scene may explicitly set `allowSeekQuantization: true` on its audit object; the audit caps this at one 8-bit level across at most 0.001% of pixels and records exactness, the changed-pixel count and the accepted tolerance. Scenes without that option retain exact matching.
- Performance: same quality and render settings; measured elapsed time and effective FPS.

Use tools/compare_refinement.py to extract matched frames from the encoded variants and report measured render cost alongside existing visual-preflight pixel statistics. It preserves a labeled side-by-side image for human review. Pixel metrics are diagnostic; the Director makes the visual judgment.
