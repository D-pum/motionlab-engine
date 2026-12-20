"""Regression tests for 3D scene audit material UV warnings (Phase 4A)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_SCRIPT = REPO_ROOT / "workflows" / "audits" / "audit_3d_scene.py"
AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
if str(AUDITS_DIR) not in sys.path:
    sys.path.insert(0, str(AUDITS_DIR))

from _browser import launch_browser, observe_contexts, verify_renderer  # noqa: E402
from _stage_server import serve_workspace  # noqa: E402
import audit_3d_scene  # noqa: E402

TMP_PARENT = REPO_ROOT / "tmp"


def _build_fixture_html(mode: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>UV Audit Fixture ({mode})</title></head>
<body style="margin:0;overflow:hidden;background:#10141c;">
<canvas id="c"></canvas>
<script type="module">
import * as THREE from "/core/vendor/three/build/three.module.js";

const canvas = document.getElementById("c");
const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, preserveDrawingBuffer: true }});
renderer.setSize(540, 960, false);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x10141c);
const camera = new THREE.PerspectiveCamera(40, 540 / 960, 0.1, 50);
camera.position.set(0, 1.5, 4.5);
camera.lookAt(0, 0.5, 0);

const light = new THREE.DirectionalLight(0xffffff, 2.0);
light.position.set(2, 4, 3);
scene.add(light);
scene.add(new THREE.AmbientLight(0xffffff, 0.6));

function makeTex(channel = 0) {{
  const data = new Uint8Array([200, 180, 160, 255, 120, 140, 160, 255, 90, 110, 130, 255, 220, 210, 200, 255]);
  const tex = new THREE.DataTexture(data, 2, 2, THREE.RGBAFormat);
  tex.channel = channel;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.needsUpdate = true;
  return tex;
}}

function makeTriGeometry({{ withUv0 = true, uv0Values = null, uv0ItemSize = 2, uv1Values = null, indexed = false, groups = null }} = {{}}) {{
  const geo = new THREE.BufferGeometry();
  const count = uv0Values ? Math.floor(uv0Values.length / uv0ItemSize) : 3;
  const pos = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {{
    pos[i * 3] = (i % 3) * 0.5 - 0.5;
    pos[i * 3 + 1] = Math.floor(i / 3) * 0.5 + (i % 2) * 0.5;
    pos[i * 3 + 2] = 0;
  }}
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  if (withUv0) {{
    const arr = uv0Values || new Float32Array([0, 0, 1, 0, 0, 1]);
    geo.setAttribute("uv", new THREE.BufferAttribute(arr, uv0ItemSize));
  }}
  if (uv1Values) {{
    geo.setAttribute("uv1", new THREE.BufferAttribute(uv1Values, 2));
  }}
  if (indexed) {{
    const idx = Array.isArray(indexed) ? indexed : [0, 1, 2];
    geo.setIndex(idx);
  }}
  if (groups) {{
    for (const g of groups) geo.addGroup(g.start, g.count, g.materialIndex);
  }}
  return geo;
}}

const assets = {{}};
const mode = {json.dumps(mode)};

if (mode === "good") {{
  // 1. Valid UV0 across all standard maps including aoMap on channel 0 + repeating UVs outside [0,1]
  const repeatUv = new Float32Array([-2.5, -1.0, 4.25, -1.0, -2.5, 3.5]);
  const geoAll = makeTriGeometry({{ uv0Values: repeatUv }});
  const matAll = new THREE.MeshStandardMaterial({{
    name: "valid_all_uv0",
    map: makeTex(0),
    bumpMap: makeTex(0),
    normalMap: makeTex(0),
    roughnessMap: makeTex(0),
    metalnessMap: makeTex(0),
    alphaMap: makeTex(0),
    aoMap: makeTex(0),
  }});
  const meshAll = new THREE.Mesh(geoAll, matAll);
  meshAll.name = "valid_uv0_all_maps_mesh";
  scene.add(meshAll);
  assets.valid_uv0_all_maps = meshAll;

  // 2. Nested mesh with valid UV0 + valid UV1 (aoMap & lightMap on channel 1)
  const nestedGroup = new THREE.Group();
  nestedGroup.name = "nested_uv1_group";
  const geoUv1 = makeTriGeometry({{
    uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]),
    uv1Values: new Float32Array([0.1, 0.1, 0.9, 0.1, 0.1, 0.9]),
  }});
  const matUv1 = new THREE.MeshStandardMaterial({{
    name: "valid_uv1_mat",
    map: makeTex(0),
    aoMap: makeTex(1),
    lightMap: makeTex(1),
  }});
  const nestedMesh = new THREE.Mesh(geoUv1, matUv1);
  nestedMesh.name = "nested_uv1_mesh";
  nestedGroup.add(nestedMesh);
  scene.add(nestedGroup);
  assets.nested_uv1 = nestedGroup;

  // 3. Untextured mesh (no UV attribute)
  const untextured = new THREE.Mesh(
    makeTriGeometry({{ withUv0: false }}),
    new THREE.MeshStandardMaterial({{ name: "untextured_mat", color: 0x446688, roughness: 0.6 }})
  );
  untextured.name = "untextured_mesh";
  scene.add(untextured);
  assets.untextured = untextured;

  // 4. Environment map only (no UV attribute)
  const envTex = makeTex(0);
  envTex.mapping = THREE.EquirectangularReflectionMapping;
  const envOnly = new THREE.Mesh(
    makeTriGeometry({{ withUv0: false }}),
    new THREE.MeshStandardMaterial({{ name: "env_only_mat", envMap: envTex }})
  );
  envOnly.name = "env_only_mesh";
  scene.add(envOnly);
  assets.env_only = envOnly;

  // 5. Unsupported custom ShaderMaterial + world-space Points (no UV attribute)
  const customShaderMesh = new THREE.Mesh(
    makeTriGeometry({{ withUv0: false }}),
    new THREE.ShaderMaterial({{
      uniforms: {{ uTex: {{ value: makeTex(0) }} }},
      vertexShader: "void main(){{ gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }}",
      fragmentShader: "void main(){{ gl_FragColor = vec4(0.2,0.5,0.8,1.0); }}",
    }})
  );
  customShaderMesh.name = "custom_shader_mesh";
  scene.add(customShaderMesh);
  assets.custom_shader = customShaderMesh;

  const worldPoints = new THREE.Points(
    makeTriGeometry({{ withUv0: false }}),
    new THREE.PointsMaterial({{ color: 0xffffff, size: 0.05 }})
  );
  worldPoints.name = "world_points";
  scene.add(worldPoints);
  assets.world_points = worldPoints;

  // 6. Mixed-material indexed mesh: group 0 untextured (collapsed UVs), group 1 textured (valid UVs),
  //    material slot 2 is inactive (not referenced by any group), plus unused vertex 6 with NaN UVs.
  const mixedGeo = makeTriGeometry({{
    uv0Values: new Float32Array([
      0, 0, 0, 0, 0, 0,       // group 0: collapsed, but untextured
      0, 0, 1, 0, 0, 1,       // group 1: valid UVs
      NaN, NaN,               // vertex 6: unused by index buffer
    ]),
    indexed: [0, 1, 2, 3, 4, 5],
    groups: [
      {{ start: 0, count: 3, materialIndex: 0 }},
      {{ start: 3, count: 3, materialIndex: 1 }},
    ],
  }});
  const mixedMesh = new THREE.Mesh(mixedGeo, [
    new THREE.MeshStandardMaterial({{ name: "mixed_untextured", color: 0x223344 }}),
    new THREE.MeshStandardMaterial({{ name: "mixed_textured_ok", map: makeTex(0) }}),
    new THREE.MeshStandardMaterial({{ name: "mixed_inactive_slot", lightMap: makeTex(1) }}),
  ]);
  mixedMesh.name = "mixed_good_mesh";
  scene.add(mixedMesh);
  assets.mixed_good = mixedMesh;

  // 7. Valid InterleavedBufferAttribute UV0
  const interleavedGeo = new THREE.BufferGeometry();
  const ibData = new Float32Array([
    -0.5, 0, 0, 0, 0,
     0.5, 0, 0, 1, 0,
     0.0, 1, 0, 0.5, 1,
  ]);
  const ib = new THREE.InterleavedBuffer(ibData, 5);
  interleavedGeo.setAttribute("position", new THREE.InterleavedBufferAttribute(ib, 3, 0));
  interleavedGeo.setAttribute("uv", new THREE.InterleavedBufferAttribute(ib, 2, 3));
  const interleavedMesh = new THREE.Mesh(
    interleavedGeo,
    new THREE.MeshStandardMaterial({{ name: "interleaved_ok_mat", map: makeTex(0) }})
  );
  interleavedMesh.name = "interleaved_good_mesh";
  scene.add(interleavedMesh);
  assets.interleaved_good = interleavedMesh;
}} else if (mode === "bad") {{
  // 1. Nested mesh missing UV0
  const groupMissing = new THREE.Group();
  const missingUv0Mesh = new THREE.Mesh(
    makeTriGeometry({{ withUv0: false }}),
    new THREE.MeshStandardMaterial({{ name: "mat_missing_uv0", map: makeTex(0) }})
  );
  missingUv0Mesh.name = "missing_uv0_mesh";
  groupMissing.add(missingUv0Mesh);
  scene.add(groupMissing);
  assets.nested_missing_uv0 = groupMissing;

  // 2. Mesh with valid UV0 (map) but missing UV1 (aoMap + lightMap on channel 1)
  const missingUv1Mesh = new THREE.Mesh(
    makeTriGeometry({{ uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]) }}),
    new THREE.MeshStandardMaterial({{
      name: "mat_missing_uv1",
      map: makeTex(0),
      aoMap: makeTex(1),
      lightMap: makeTex(1),
    }})
  );
  missingUv1Mesh.name = "missing_uv1_mesh";
  scene.add(missingUv1Mesh);
  assets.missing_uv1 = missingUv1Mesh;

  // 3. Collapsed UVs (bumpMap)
  const collapsedMesh = new THREE.Mesh(
    makeTriGeometry({{ uv0Values: new Float32Array([0.5, 0.5, 0.5, 0.5, 0.5, 0.5]) }}),
    new THREE.MeshStandardMaterial({{ name: "mat_collapsed", bumpMap: makeTex(0) }})
  );
  collapsedMesh.name = "collapsed_uv_mesh";
  scene.add(collapsedMesh);
  assets.collapsed_uv = collapsedMesh;

  // 4. Non-finite UVs (normalMap)
  const nonFiniteMesh = new THREE.Mesh(
    makeTriGeometry({{ uv0Values: new Float32Array([0, 0, NaN, 0.5, 0, 1]) }}),
    new THREE.MeshStandardMaterial({{ name: "mat_nonfinite", normalMap: makeTex(0) }})
  );
  nonFiniteMesh.name = "nonfinite_uv_mesh";
  scene.add(nonFiniteMesh);
  assets.nonfinite_uv = nonFiniteMesh;

  // 5. Structurally invalid UV attribute (itemSize 1 on roughnessMap)
  const structInvalidMesh = new THREE.Mesh(
    makeTriGeometry({{ uv0Values: new Float32Array([0, 0.5, 1]), uv0ItemSize: 1 }}),
    new THREE.MeshStandardMaterial({{ name: "mat_struct_invalid", roughnessMap: makeTex(0) }})
  );
  structInvalidMesh.name = "struct_invalid_mesh";
  scene.add(structInvalidMesh);
  assets.struct_invalid = structInvalidMesh;

  // 6. Mixed-material mesh: group 0 valid (map), group 1 collapsed (metalnessMap, alphaMap)
  const mixedBadGeo = makeTriGeometry({{
    uv0Values: new Float32Array([
      0, 0, 1, 0, 0, 1,
      0.25, 0.25, 0.25, 0.25, 0.25, 0.25,
    ]),
    indexed: [0, 1, 2, 3, 4, 5],
    groups: [
      {{ start: 0, count: 3, materialIndex: 0 }},
      {{ start: 3, count: 3, materialIndex: 1 }},
    ],
  }});
  const mixedBadMesh = new THREE.Mesh(mixedBadGeo, [
    new THREE.MeshStandardMaterial({{ name: "mixed_ok_mat", map: makeTex(0) }}),
    new THREE.MeshStandardMaterial({{ name: "mixed_bad_mat", metalnessMap: makeTex(0), alphaMap: makeTex(0) }}),
  ]);
  mixedBadMesh.name = "mixed_bad_mesh";
  scene.add(mixedBadMesh);
  assets.mixed_bad = mixedBadMesh;
}} else if (mode === "spatial_fail") {{
  const box = new THREE.Mesh(
    new THREE.BoxGeometry(3, 1, 1),
    new THREE.MeshStandardMaterial({{ name: "box_missing_uv", map: makeTex(0) }})
  );
  box.geometry.deleteAttribute("uv");
  box.name = "oversized_box_mesh";
  scene.add(box);
  assets.hero_box = box;
}} else if (mode === "late_switch") {{
  const earlyValidMat = new THREE.MeshStandardMaterial({{ name: "mat_early_ok", map: makeTex(0) }});
  const lateMissingUv1Mat = new THREE.MeshStandardMaterial({{ name: "mat_late_missing_uv1", aoMap: makeTex(1) }});
  const switchingMesh = new THREE.Mesh(
    makeTriGeometry({{ uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]) }}),
    earlyValidMat
  );
  switchingMesh.name = "late_switch_mesh";
  scene.add(switchingMesh);

  const alwaysInvalidMesh = new THREE.Mesh(
    makeTriGeometry({{ withUv0: false }}),
    new THREE.MeshStandardMaterial({{ name: "mat_always_invalid", map: makeTex(0) }})
  );
  alwaysInvalidMesh.name = "always_invalid_mesh";
  scene.add(alwaysInvalidMesh);

  window.__switchSetup = {{ switchingMesh, earlyValidMat, lateMissingUv1Mat, alwaysInvalidMesh }};
}} else if (mode === "uv_channels_0_to_3") {{
  const geo4 = makeTriGeometry({{
    uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]),
    uv1Values: new Float32Array([0.1, 0.1, 0.9, 0.1, 0.1, 0.9]),
  }});
  geo4.setAttribute("uv2", new THREE.BufferAttribute(new Float32Array([0.2, 0.2, 0.8, 0.2, 0.2, 0.8]), 2));
  geo4.setAttribute("uv3", new THREE.BufferAttribute(new Float32Array([0.3, 0.3, 0.7, 0.3, 0.3, 0.7]), 2));
  const mat4 = new THREE.MeshStandardMaterial({{
    name: "mat_channels_0_to_3",
    map: makeTex(0),
    aoMap: makeTex(1),
    roughnessMap: makeTex(2),
    normalMap: makeTex(3),
  }});
  const mesh4 = new THREE.Mesh(geo4, mat4);
  mesh4.name = "channels_0_to_3_mesh";
  scene.add(mesh4);
  assets.channels_0_to_3 = mesh4;
}} else if (mode === "unsupported_channel_4") {{
  const geoCh4 = makeTriGeometry({{ uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]) }});
  geoCh4.setAttribute("uv4", new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1]), 2));
  const meshCh4 = new THREE.Mesh(
    geoCh4,
    new THREE.MeshStandardMaterial({{ name: "mat_unsupported_ch4", map: makeTex(4) }})
  );
  meshCh4.name = "unsupported_ch4_mesh";
  scene.add(meshCh4);
  assets.unsupported_ch4 = meshCh4;
}} else if (mode === "cache_check") {{
  const geoA = makeTriGeometry({{ uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]) }});
  const uvA = geoA.getAttribute("uv");
  let readsA = 0;
  const origGetXA = uvA.getX.bind(uvA);
  uvA.getX = (idx) => {{
    readsA++;
    return origGetXA(idx);
  }};
  const meshA = new THREE.Mesh(
    geoA,
    new THREE.MeshStandardMaterial({{ name: "cached_mat", map: makeTex(0), roughnessMap: makeTex(0) }})
  );
  meshA.name = "cached_mesh";
  scene.add(meshA);
  assets.cached_asset = meshA;

  const geoB = makeTriGeometry({{ uv0Values: new Float32Array([0, 0, 1, 0, 0, 1]) }});
  const uvB = geoB.getAttribute("uv");
  let readsB = 0;
  const origGetXB = uvB.getX.bind(uvB);
  uvB.getX = (idx) => {{
    readsB++;
    return origGetXB(idx);
  }};
  const meshB = new THREE.Mesh(
    geoB,
    new THREE.MeshStandardMaterial({{ name: "mutated_mat", map: makeTex(0) }})
  );
  meshB.name = "mutated_mesh";
  scene.add(meshB);
  assets.mutated_asset = meshB;

  let mutatedAtLate = false;
  window.__cacheState = {{
    uvB,
    getReadsA: () => readsA,
    getReadsB: () => readsB,
    applyAtTime(t) {{
      if (!mutatedAtLate && t >= 1.5) {{
        mutatedAtLate = true;
        uvB.array[0] = NaN;
        uvB.needsUpdate = true;
      }}
    }},
  }};
}}

function seek(t) {{
  if (mode === "late_switch" && window.__switchSetup) {{
    const {{ switchingMesh, earlyValidMat, lateMissingUv1Mat }} = window.__switchSetup;
    switchingMesh.material = t >= 1.5 ? lateMissingUv1Mat : earlyValidMat;
  }} else if (mode === "cache_check" && window.__cacheState) {{
    window.__cacheState.applyAtTime(t);
  }}
  camera.position.x = Math.sin(t) * 0.1;
  camera.lookAt(0, 0.5, 0);
  renderer.render(scene, camera);
}}
seek(0);

window.MOTIONLAB_3D_AUDIT = {{
  THREE,
  canvas,
  camera,
  assets,
  getAssets: mode === "late_switch"
    ? () => ({{
        switching_hero: window.__switchSetup.switchingMesh,
        always_invalid_hero: window.__switchSetup.alwaysInvalidMesh,
      }})
    : undefined,
  ready: true,
  seek,
  resize(w, h) {{
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }},
  getLookAt() {{
    return new THREE.Vector3(0, 0.5, 0);
  }},
}};
</script>
</body>
</html>
"""


class Audit3DUVWarningTests(unittest.TestCase):
    def _run_fixture(self, mode: str, plan: dict | None = None, duration: float = 1.5, step: float = 0.5):
        TMP_PARENT.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TMP_PARENT, prefix=f"audit_uv_{mode}_") as temp:
            root = Path(temp)
            scene = root / "scene.html"
            out = root / "audit_out.json"
            scene.write_text(_build_fixture_html(mode), encoding="utf-8")
            cmd = [
                sys.executable,
                str(AUDIT_SCRIPT),
                str(scene),
                "--duration",
                str(duration),
                "--step",
                str(step),
                "--output",
                str(out),
            ]
            if plan is not None:
                plan_path = root / "production-plan.json"
                plan_path.write_text(json.dumps(plan), encoding="utf-8")
                cmd.extend(["--plan", str(plan_path)])
            proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
            report = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else None
            return proc, report

    def test_good_uv_fixture_passes_with_zero_warnings(self):
        proc, report = self._run_fixture("good")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(report["passed"])
        audit = report["audits"][0]
        self.assertTrue(audit["passed"])
        self.assertIn("material_warnings", audit)
        self.assertEqual(audit["material_warnings"], [])
        for key in ("dimensions", "deterministic_seek", "assets_logged", "asset_failures", "terrain_failures", "occlusion_failures", "grounding_failures"):
            self.assertIn(key, audit)

    def test_bad_uv_fixture_warns_accurately_and_still_passes(self):
        proc, report = self._run_fixture("bad", duration=1.5, step=0.5)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(report["passed"])
        audit = report["audits"][0]
        self.assertTrue(audit["passed"])
        warnings = audit["material_warnings"]
        for w in warnings:
            for field in ("asset", "mesh", "material", "map", "channel", "reason"):
                self.assertIn(field, w)
                self.assertNotEqual(w[field], "")

        # Verify exact set of (asset, mesh, material, map, channel) with zero duplicates across seeks
        got = [(w["asset"], w["mesh"], w["material"], w["map"], w["channel"]) for w in warnings]
        expected = [
            ("nested_missing_uv0", "missing_uv0_mesh", "mat_missing_uv0", "map", 0),
            ("missing_uv1", "missing_uv1_mesh", "mat_missing_uv1", "aoMap", 1),
            ("missing_uv1", "missing_uv1_mesh", "mat_missing_uv1", "lightMap", 1),
            ("collapsed_uv", "collapsed_uv_mesh", "mat_collapsed", "bumpMap", 0),
            ("nonfinite_uv", "nonfinite_uv_mesh", "mat_nonfinite", "normalMap", 0),
            ("struct_invalid", "struct_invalid_mesh", "mat_struct_invalid", "roughnessMap", 0),
            ("mixed_bad", "mixed_bad_mesh", "mixed_bad_mat", "metalnessMap", 0),
            ("mixed_bad", "mixed_bad_mesh", "mixed_bad_mat", "alphaMap", 0),
        ]
        self.assertEqual(len(got), len(set(got)), msg=f"Duplicate warnings emitted: {got}")
        self.assertEqual(set(got), set(expected), msg=f"Got: {got}")

    def test_spatial_failure_with_uv_warning_still_fails(self):
        plan = {"assets": {"hero_box": {"dimensions_m": [1.0, 1.0, 1.0], "tolerance": 0.1}}}
        proc, report = self._run_fixture("spatial_fail", plan=plan, duration=0.5, step=0.5)
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse(report["passed"])
        audit = report["audits"][0]
        self.assertFalse(audit["passed"])
        self.assertEqual(len(audit["asset_failures"]), 1)
        self.assertEqual(len(audit["material_warnings"]), 1)

    def test_late_material_change_in_two_second_audit(self):
        proc, report = self._run_fixture("late_switch", duration=2.0, step=0.5)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(report["passed"])
        warnings = report["audits"][0]["material_warnings"]
        late = [w for w in warnings if w["asset"] == "switching_hero"]
        self.assertEqual(len(late), 1, msg=f"Expected late material switch warning in 2s audit: {warnings}")
        self.assertEqual(late[0]["material"], "mat_late_missing_uv1")
        self.assertEqual(late[0]["map"], "aoMap")
        self.assertEqual(late[0]["channel"], 1)
        self.assertEqual(late[0]["t"], 1.5)

    def test_late_material_change_in_four_second_audit(self):
        proc, report = self._run_fixture("late_switch", duration=4.0, step=0.5)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(report["passed"])
        warnings = report["audits"][0]["material_warnings"]
        late = [w for w in warnings if w["asset"] == "switching_hero"]
        self.assertEqual(len(late), 1, msg=f"Expected single late material switch warning in 4s audit: {warnings}")
        self.assertEqual(late[0]["t"], 1.5)

    def test_repeated_invalid_material_no_duplicate_warnings(self):
        proc, report = self._run_fixture("late_switch", duration=4.0, step=0.5)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        warnings = report["audits"][0]["material_warnings"]
        always_bad = [w for w in warnings if w["asset"] == "always_invalid_hero"]
        self.assertEqual(len(always_bad), 1, msg=f"Expected exactly 1 deduplicated warning across 9 sampled frames: {warnings}")
        self.assertEqual(always_bad[0]["t"], 0)
        self.assertEqual(len(warnings), 2)

    def test_valid_uv_channels_0_through_3(self):
        proc, report = self._run_fixture("uv_channels_0_to_3", duration=1.0, step=0.5)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(report["passed"])
        audit = report["audits"][0]
        self.assertEqual(audit["material_warnings"], [])
        self.assertEqual(audit["page_errors"], [])

    def test_unsupported_channel_4_warns_even_when_uv4_exists(self):
        proc, report = self._run_fixture("unsupported_channel_4", duration=1.0, step=0.5)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertTrue(report["passed"])
        warnings = report["audits"][0]["material_warnings"]
        self.assertEqual(len(warnings), 1, msg=f"Expected warning for unsupported channel 4: {warnings}")
        self.assertEqual(warnings[0]["asset"], "unsupported_ch4")
        self.assertEqual(warnings[0]["material"], "mat_unsupported_ch4")
        self.assertEqual(warnings[0]["map"], "map")
        self.assertEqual(warnings[0]["channel"], 4)
        self.assertIsNone(warnings[0]["attribute"])
        self.assertIn("0-3", warnings[0]["reason"])

    def test_unchanged_geometry_retains_cached_validation_and_invalidates_on_update(self):
        TMP_PARENT.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TMP_PARENT, prefix="audit_uv_cache_") as temp:
            scene = Path(temp) / "scene.html"
            scene.write_text(_build_fixture_html("cache_check"), encoding="utf-8")
            with serve_workspace(REPO_ROOT, scene) as scene_url, sync_playwright() as pw:
                browser = launch_browser(pw, software=False)
                try:
                    page = browser.new_page(viewport={"width": 1080, "height": 1920})
                    observe_contexts(page)
                    page.goto(scene_url, wait_until="load")
                    verify_renderer(page, software=False)
                    page.wait_for_function("Boolean(window.MOTIONLAB_3D_AUDIT && window.MOTIONLAB_3D_AUDIT.ready)", timeout=20000)
                    res = page.evaluate(audit_3d_scene.AUDIT_JS, [2.0, 0.5, 0.4, {}, 1080, 1920])
                    reads_a = page.evaluate("window.__cacheState.getReadsA()")
                    reads_b = page.evaluate("window.__cacheState.getReadsB()")
                finally:
                    browser.close()

            # Mesh A has 3 vertices, 2 maps (map + roughnessMap) on uv, and 5 sampled frames (0..2.0 step 0.5).
            # Caching across maps and unchanged frames yields exactly 3 reads instead of 30.
            self.assertEqual(reads_a, 3)
            # Mesh B reads 3 vertices at t=0, stays cached at t=0.5 & 1.0, invalidates on version bump at t=1.5 (reads v0=NaN),
            # and stays cached at t=2.0 -> 4 reads total.
            self.assertEqual(reads_b, 4)
            self.assertEqual(len(res["material_warnings"]), 1)
            self.assertEqual(res["material_warnings"][0]["asset"], "mutated_asset")
            self.assertEqual(res["material_warnings"][0]["t"], 1.5)


if __name__ == "__main__":
    unittest.main()
