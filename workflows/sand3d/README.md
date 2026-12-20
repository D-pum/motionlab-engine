# Custom GLB assets for HyperFrames (Three.js + Blender/Sand3D)

Use the [3D Asset Associate](../../.agents/skills/motionlab-3d-asset-associate/SKILL.md) for authoring and handoff. HyperFrames Three.js `<canvas>` sub-compositions load exported `.glb` models via Three.js `GLTFLoader` (or Blender renders hero clips directly for `<video>` lanes). Sand3D runs at authoring time.

## Install on Windows x64

The tested pair is Sand3D 1.6.3 and Blender's Python module `bpy` 5.2.4, using CPython 3.13.18. The pins are in this directory's requirements file. [Sand3D v1.6.3 source and API](https://github.com/Sandflow-ai/sand3d/tree/v1.6.3).

From the checkout root, with Python 3.13 installed:

```powershell
py -3.13 -m venv tools/sand3d/.venv
tools/sand3d/.venv/Scripts/python.exe -m pip install -r workflows/sand3d/requirements.txt
```

Alternatively, with `uv` available, keep the managed interpreter, cache, and environment inside the ignored tools directory:

```powershell
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD 'tools/sand3d/python'
$env:UV_CACHE_DIR = Join-Path $PWD 'tools/sand3d/cache'
uv venv --managed-python --python 3.13.18 tools/sand3d/.venv
uv pip install --python tools/sand3d/.venv/Scripts/python.exe -r workflows/sand3d/requirements.txt
```

## Load & audit an asset in HyperFrames

Keep the editable model script and its binary `.glb` in the production asset folder (`productions/<slug>/assets/<asset>/`). HyperFrames preview/render and `workflows/audits/audit_3d_scene.py` serve over local HTTP so `GLTFLoader` loads the relative `.glb` URL directly without `embed_glb.py`:

```powershell
tools/sand3d/.venv/Scripts/python.exe productions/<slug>/assets/tractor/tractor.py
```

Inside a HyperFrames Three.js `<template>` sub-composition, use the locally provisioned imports below (resolved from the episode root), drive motion from `e.detail.time` (`hf-seek`) and expose `window.MOTIONLAB_3D_AUDIT`. A separate module under `compositions/` imports with `../core/` instead.

```js
import * as THREE from "./core/vendor/three/build/three.module.js";
import { GLTFLoader } from "./core/vendor/three/examples/jsm/loaders/GLTFLoader.js";

const { scene: tractor } = await new GLTFLoader().loadAsync("assets/tractor/tractor.glb");
scene.add(tractor);
const axle = tractor.getObjectByName("axle_rear_right");
const axis = new THREE.Vector3().fromArray(axle.userData.s3d_joint.axis).normalize();
const rest = axle.quaternion.clone();

function renderAt(seconds) {
  axle.quaternion.copy(rest);
  axle.rotateOnAxis(axis, seconds * Math.PI);
  scene.updateMatrixWorld(true);
  renderer.render(scene, camera);
}

window.MOTIONLAB_3D_AUDIT = {
  THREE,
  canvas,
  camera,
  assets: { tractor },
  getLookAt: () => new THREE.Vector3(0, 0.76, 0),
};
window.addEventListener("hf-seek", (e) => renderAt(e.detail.time));
```

- **UV readiness & GLB export:** Verify UV channels before assigning UV-dependent maps (`TEXCOORD_0` maps to Three.js `uv`, `TEXCOORD_1` to `uv1`; pinned WebGL supports channels `0–3`). Inspect exported `.glb` primitives and shared materials when preparing multi-UV or baked channels; UV requirements depend on the assigned materials—keep intentionally untextured materials map-free while preserving the option for textured stylized models with valid UVs on any assigned UV-dependent maps (see [Material readiness and UV audit](../../docs/VISUAL-REFINEMENT.md#material-readiness-and-uv-audit)).

Run the 3D spatial audit before rendering (writing `audit_3d_<scene>.json` beside the scene by default; review both spatial checks and diagnostic `material_warnings`):

```powershell
.venv/Scripts/python.exe workflows/audits/audit_3d_scene.py productions/<slug>/compositions/<scene>.html --duration 10
```

*Only if explicitly loading over `file://` without an HTTP server*, package the `.glb` bytes with `embed_glb.py` into a `.glb.js` classic script and pass `document.getElementById("<id>").dataset.url` to `loadAsync`. Keep generated `.glb.js` payloads out of searches and chat.
