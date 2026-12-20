"""Automated 3D spatial audit for HyperFrames Three.js scenes: meter bounds, deterministic seek, camera clearance, raycast occlusion, and terrain grounding."""
import argparse
import json
import math
import sys
from contextlib import nullcontext
from os import environ
from pathlib import Path
from playwright.sync_api import sync_playwright

from _browser import launch_browser, observe_contexts, verify_renderer
from _stage_server import serve_workspace

AUDIT_JS = """async ([duration, step, minClearance, expectedAssets, width, height]) => {
  const audit = window.MOTIONLAB_3D_AUDIT || window.VIZ3D_AUDIT;
  if (!audit) {
    throw new Error("Scene must expose window.MOTIONLAB_3D_AUDIT for automated camera, grounding, and meter-scale auditing.");
  }

  const T = audit.THREE || window.THREE;
  if (!T || !T.Vector3 || !T.Raycaster || !T.Box3) {
    throw new Error("window.MOTIONLAB_3D_AUDIT.THREE (or window.THREE) must expose Three.js constructors.");
  }

  const seekTo = async (t) => {
    if (typeof audit.seek === "function") {
      await audit.seek(t);
    } else {
      const pending = [];
      const ev = new CustomEvent("hf-seek", { detail: { time: t, waitUntil: (p) => pending.push(p) } });
      window.dispatchEvent(ev);
      if (window.__timelines) {
        for (const tl of Object.values(window.__timelines)) {
          if (tl && typeof tl.seek === "function") tl.seek(t);
        }
      }
      if (pending.length) await Promise.all(pending);
    }
  };

  if (typeof audit.resize === "function") {
    audit.resize(width, height);
  }
  await seekTo(0);

  const canvas = audit.canvas || document.querySelector("canvas");
  if (!canvas || typeof canvas.toDataURL !== "function") {
    throw new Error("Could not locate 3D WebGL <canvas> (set window.MOTIONLAB_3D_AUDIT.canvas if non-standard).");
  }

  // 1. Deterministic seek verification
  const tCheck = Math.min(duration * 0.5, 5.0);
  const tOther = Math.min(duration * 0.15, 1.5);
  await seekTo(tCheck);
  const snapA = canvas.toDataURL();
  await seekTo(tOther);
  await seekTo(tCheck);
  const snapB = canvas.toDataURL();
  const exactSeek = snapA === snapB;

  // An identical authored state can occasionally resolve a handful of 8-bit
  // channels differently through hardware shadow filtering / MSAA. Preserve
  // exact matching as the default. A scene may explicitly opt into an audited,
  // bounded one-level readback tolerance after measuring the GPU behavior.
  const totalPixels = canvas.width * canvas.height;
  const allowedPixels = audit.allowSeekQuantization === true ? Math.floor(totalPixels / 100000) : 0;
  let changedPixels = 0;
  let maxChannelDelta = 0;
  if (!exactSeek) {
    const readback = document.createElement("canvas");
    readback.width = canvas.width;
    readback.height = canvas.height;
    const context = readback.getContext("2d", { willReadFrequently: true });
    async function decode(url) {
      const bitmap = new Image();
      bitmap.src = url;
      await bitmap.decode();
      context.clearRect(0, 0, readback.width, readback.height);
      context.drawImage(bitmap, 0, 0);
      return context.getImageData(0, 0, readback.width, readback.height).data;
    }
    const pixelsA = await decode(snapA);
    const pixelsB = await decode(snapB);
    for (let i = 0; i < pixelsA.length; i += 4) {
      const delta = Math.max(
        Math.abs(pixelsA[i] - pixelsB[i]),
        Math.abs(pixelsA[i + 1] - pixelsB[i + 1]),
        Math.abs(pixelsA[i + 2] - pixelsB[i + 2]),
        Math.abs(pixelsA[i + 3] - pixelsB[i + 3]),
      );
      if (delta !== 0) changedPixels++;
      maxChannelDelta = Math.max(maxChannelDelta, delta);
    }
  }
  const acceptedQuantization = !exactSeek && allowedPixels > 0 &&
    changedPixels <= allowedPixels && maxChannelDelta <= 1;
  const deterministic = exactSeek || acceptedQuantization;

  // 2. Strict 1 Three.js unit = 1 meter bounding-box check
  const assetLogs = [];
  const assetFailures = [];
  const providedAssets = typeof audit.getAssets === "function" ? audit.getAssets() : (audit.assets || {});

  for (const [name, spec] of Object.entries(expectedAssets || {})) {
    const obj = providedAssets[name];
    if (!obj) {
      assetFailures.push({ asset: name, reason: "Missing hero asset in MOTIONLAB_3D_AUDIT.assets" });
      continue;
    }
    obj.updateMatrixWorld(true);
    const box = new T.Box3().setFromObject(obj);
    const size = box.getSize(new T.Vector3());
    const dims = [Number(size.x.toFixed(4)), Number(size.y.toFixed(4)), Number(size.z.toFixed(4))];
    assetLogs.push({ asset: name, dimensions_m: dims });

    const tol = typeof spec.tolerance === "number" ? spec.tolerance : 0.25;
    if (Array.isArray(spec.min_m) && Array.isArray(spec.max_m)) {
      for (let k = 0; k < 3; k++) {
        if (dims[k] < spec.min_m[k] || dims[k] > spec.max_m[k]) {
          assetFailures.push({
            asset: name,
            dimensions_m: dims,
            expected_min_m: spec.min_m,
            expected_max_m: spec.max_m,
            reason: `Axis ${k} (${dims[k]}m) outside [${spec.min_m[k]}m, ${spec.max_m[k]}m]`,
          });
          break;
        }
      }
    } else if (Array.isArray(spec.dimensions_m)) {
      for (let k = 0; k < 3; k++) {
        const exp = spec.dimensions_m[k];
        if (Math.abs(dims[k] - exp) > exp * tol) {
          assetFailures.push({
            asset: name,
            dimensions_m: dims,
            expected_m: spec.dimensions_m,
            tolerance: tol,
            reason: `Axis ${k} (${dims[k]}m) deviates >${Math.round(tol * 100)}% from ${exp}m`,
          });
          break;
        }
      }
    }
  }

  for (const [name, obj] of Object.entries(providedAssets)) {
    if (expectedAssets && name in expectedAssets) continue;
    if (!obj) continue;
    obj.updateMatrixWorld(true);
    const size = new T.Box3().setFromObject(obj).getSize(new T.Vector3());
    assetLogs.push({
      asset: name,
      dimensions_m: [Number(size.x.toFixed(4)), Number(size.y.toFixed(4)), Number(size.z.toFixed(4))],
    });
  }

  // 2b. Material & UV channel validation helpers (evaluated after each timeline seek with geometry caching)
  const MAX_SUPPORTED_UV_CHANNEL = 3;
  const UV_MAP_FIELDS = [
    ["map", null],
    ["bumpMap", (m) => !m.wireframe],
    ["normalMap", null],
    ["roughnessMap", null],
    ["metalnessMap", null],
    ["alphaMap", null],
    ["aoMap", null],
    ["lightMap", null],
    ["emissiveMap", null],
    ["displacementMap", null],
    ["specularMap", null],
    ["specularColorMap", null],
    ["specularIntensityMap", null],
    ["anisotropyMap", (m) => m.anisotropy > 0],
    ["clearcoatMap", (m) => m.clearcoat > 0],
    ["clearcoatNormalMap", (m) => m.clearcoat > 0],
    ["clearcoatRoughnessMap", (m) => m.clearcoat > 0],
    ["diffuseRoughnessMap", (m) => m.diffuseRoughness > 0],
    ["iridescenceMap", (m) => m.iridescence > 0],
    ["iridescenceThicknessMap", (m) => m.iridescence > 0],
    ["sheenColorMap", (m) => m.sheen > 0],
    ["sheenRoughnessMap", (m) => m.sheen > 0],
    ["transmissionMap", (m) => m.transmission > 0],
    ["thicknessMap", (m) => m.transmission > 0],
  ];
  const materialWarnings = [];
  const seenMaterialWarnings = new Set();
  const uvRangeCache = new WeakMap();

  const validateUvRange = (geometry, attrName, channel, drawStart, drawEnd) => {
    if (typeof channel !== "number" || !Number.isInteger(channel) || channel < 0 || channel > MAX_SUPPORTED_UV_CHANNEL) {
      return {
        ok: false,
        reason: `Unsupported UV channel (${String(channel)}); Three.js supports channels 0-${MAX_SUPPORTED_UV_CHANNEL}`,
      };
    }

    const uvAttr = geometry.getAttribute(attrName);
    const index = geometry.index || null;
    const uvData = uvAttr && uvAttr.isInterleavedBufferAttribute ? uvAttr.data : null;
    const uvVersion = uvAttr ? (uvData ? uvData.version : uvAttr.version) : null;
    const uvCount = uvAttr ? uvAttr.count : null;
    const uvItemSize = uvAttr ? uvAttr.itemSize : null;
    const uvOffset = uvAttr && uvAttr.isInterleavedBufferAttribute ? uvAttr.offset : null;
    const uvStride = uvData ? uvData.stride : null;
    const uvArrayLen = uvAttr
      ? (uvData && uvData.array ? uvData.array.length : (uvAttr.array ? uvAttr.array.length : null))
      : null;
    const indexVersion = index ? index.version : null;
    const indexCount = index ? index.count : null;

    let geoCache = uvRangeCache.get(geometry);
    if (!geoCache) {
      geoCache = new Map();
      uvRangeCache.set(geometry, geoCache);
    }
    const cacheKey = `${attrName}\0${drawStart}\0${drawEnd}`;
    const cached = geoCache.get(cacheKey);
    if (
      cached &&
      cached.uvAttr === uvAttr &&
      cached.uvVersion === uvVersion &&
      cached.uvCount === uvCount &&
      cached.uvItemSize === uvItemSize &&
      cached.uvOffset === uvOffset &&
      cached.uvStride === uvStride &&
      cached.uvArrayLen === uvArrayLen &&
      cached.indexAttr === index &&
      cached.indexVersion === indexVersion &&
      cached.indexCount === indexCount
    ) {
      return cached.result;
    }

    const record = (result) => {
      geoCache.set(cacheKey, {
        uvAttr,
        uvVersion,
        uvCount,
        uvItemSize,
        uvOffset,
        uvStride,
        uvArrayLen,
        indexAttr: index,
        indexVersion,
        indexCount,
        result,
      });
      return result;
    };

    if (!uvAttr) {
      return record({ ok: false, reason: `Missing UV attribute '${attrName}' for channel ${channel}` });
    }
    if (typeof uvAttr.itemSize !== "number" || uvAttr.itemSize !== 2) {
      return record({
        ok: false,
        reason: `Structurally invalid UV attribute '${attrName}' (expected itemSize 2, got ${String(uvAttr.itemSize)})`,
      });
    }
    if (
      typeof uvAttr.getX !== "function" ||
      typeof uvAttr.getY !== "function" ||
      typeof uvAttr.count !== "number" ||
      !Number.isInteger(uvAttr.count) ||
      uvAttr.count <= 0
    ) {
      return record({
        ok: false,
        reason: `Structurally invalid UV attribute '${attrName}' (missing accessors or zero count)`,
      });
    }
    if (uvAttr.isInterleavedBufferAttribute) {
      const data = uvAttr.data;
      const stride = data ? data.stride : NaN;
      const len = data && data.array ? data.array.length : -1;
      if (
        !data ||
        !data.array ||
        !Number.isInteger(stride) ||
        stride < 2 ||
        !Number.isInteger(uvAttr.offset) ||
        uvAttr.offset < 0 ||
        (uvAttr.count - 1) * stride + uvAttr.offset + 2 > len
      ) {
        return record({
          ok: false,
          reason: `Structurally invalid interleaved UV attribute '${attrName}'`,
        });
      }
    } else if (!uvAttr.array || typeof uvAttr.array.length !== "number" || uvAttr.count * uvAttr.itemSize > uvAttr.array.length) {
      return record({
        ok: false,
        reason: `Structurally invalid UV attribute '${attrName}' (backing array shorter than count * itemSize)`,
      });
    }

    if (index && typeof index.getX !== "function") {
      return record({ ok: false, reason: `Structurally invalid geometry index buffer for '${attrName}'` });
    }

    let minU = Infinity;
    let maxU = -Infinity;
    let minV = Infinity;
    let maxV = -Infinity;
    let sampled = 0;

    for (let i = drawStart; i < drawEnd; i++) {
      const vi = index ? index.getX(i) : i;
      if (!Number.isInteger(vi) || vi < 0 || vi >= uvAttr.count) {
        return record({
          ok: false,
          reason: `Structurally invalid UV attribute '${attrName}' (vertex index ${vi} out of bounds for count ${uvAttr.count})`,
        });
      }
      const u = uvAttr.getX(vi);
      const v = uvAttr.getY(vi);
      if (!Number.isFinite(u) || !Number.isFinite(v)) {
        return record({
          ok: false,
          reason: `Non-finite UV coordinates in '${attrName}' at vertex ${vi} (u=${u}, v=${v})`,
        });
      }
      if (u < minU) minU = u;
      if (u > maxU) maxU = u;
      if (v < minV) minV = v;
      if (v > maxV) maxV = v;
      sampled++;
    }

    if (sampled > 0 && maxU - minU <= 1e-6 && maxV - minV <= 1e-6) {
      return record({
        ok: false,
        reason: `Completely collapsed UVs in '${attrName}' across ${sampled} active vertices (u=${Number(minU.toFixed(6))}, v=${Number(minV.toFixed(6))})`,
      });
    }
    return record({ ok: true });
  };

  const inspectMaterialGroup = (assetName, mesh, geometry, mat, matIndex, group, t) => {
    if (!mat || mat.visible === false) return;
    if (mat.isShaderMaterial || mat.isRawShaderMaterial) return;
    const isStandardSurface = Boolean(
      mat.isMeshStandardMaterial ||
      mat.isMeshBasicMaterial ||
      mat.isMeshLambertMaterial ||
      mat.isMeshPhongMaterial ||
      mat.isMeshToonMaterial ||
      mat.isMeshMatcapMaterial
    );
    if (!isStandardSurface) return;

    const index = geometry.index || null;
    const position = geometry.attributes ? geometry.attributes.position : null;
    const maxCount = index ? index.count : (position ? position.count : 0);
    if (maxCount <= 0) return;

    const drawRange = geometry.drawRange || { start: 0, count: Infinity };
    let drawStart = Number.isFinite(drawRange.start) ? Math.max(0, drawRange.start) : 0;
    let drawEnd = Number.isFinite(drawRange.count) ? Math.min(maxCount, drawStart + Math.max(0, drawRange.count)) : maxCount;
    if (group) {
      drawStart = Math.max(drawStart, Math.max(0, group.start || 0));
      drawEnd = Math.min(drawEnd, (group.start || 0) + Math.max(0, group.count || 0));
    }
    if (drawEnd <= drawStart) return;

    for (const [mapName, gate] of UV_MAP_FIELDS) {
      if (gate && !gate(mat)) continue;
      const tex = mat[mapName];
      if (!tex || !tex.isTexture) continue;

      const channel = tex.channel === undefined ? 0 : tex.channel;
      const isSupportedChannel = typeof channel === "number" && Number.isInteger(channel) && channel >= 0 && channel <= MAX_SUPPORTED_UV_CHANNEL;
      const attrName = isSupportedChannel ? (channel === 0 ? "uv" : `uv${channel}`) : null;
      const check = validateUvRange(geometry, attrName, channel, drawStart, drawEnd);
      if (!check.ok) {
        const dedupKey = `${mesh.uuid}\0${matIndex}\0${mat.uuid || ""}\0${mapName}\0${channel}\0${check.reason}`;
        if (seenMaterialWarnings.has(dedupKey)) continue;
        seenMaterialWarnings.add(dedupKey);
        materialWarnings.push({
          t,
          asset: assetName,
          mesh: mesh.name || "(unnamed mesh)",
          material: mat.name || mat.type || "(unnamed material)",
          map: mapName,
          channel,
          attribute: attrName,
          reason: check.reason,
        });
      }
    }
  };

  const inspectSceneMaterials = (assetsMap, t) => {
    for (const [assetName, root] of Object.entries(assetsMap || {})) {
      if (!root || typeof root.traverse !== "function") continue;
      root.traverse((node) => {
        if (!node || !node.isMesh || !node.geometry) return;
        const geometry = node.geometry;
        if (Array.isArray(node.material)) {
          const groups = Array.isArray(geometry.groups) ? geometry.groups : [];
          for (const group of groups) {
            if (!group || typeof group.materialIndex !== "number") continue;
            const mat = node.material[group.materialIndex];
            inspectMaterialGroup(assetName, node, geometry, mat, group.materialIndex, group, t);
          }
        } else {
          inspectMaterialGroup(assetName, node, geometry, node.material, 0, null, t);
        }
      });
    }
  };

  // 3. Step every `step` seconds across [0, duration]
  const raycaster = new T.Raycaster();
  const downDir = new T.Vector3(0, -1, 0);
  const terrainFailures = [];
  const occlusionFailures = [];
  const groundingFailures = [];

  const hasTerrain = typeof audit.terrainHeight === "function" || (Array.isArray(audit.terrainMeshes) && audit.terrainMeshes.length > 0);
  const getTerrainY = (x, z) => {
    if (typeof audit.terrainHeight === "function") {
      return audit.terrainHeight(x, z);
    }
    if (Array.isArray(audit.terrainMeshes) && audit.terrainMeshes.length) {
      raycaster.set(new T.Vector3(x, 500, z), downDir);
      const hits = raycaster.intersectObjects(audit.terrainMeshes, true);
      return hits.length ? hits[0].point.y : -Infinity;
    }
    return -Infinity;
  };

  const count = Math.floor(duration / step) + 1;
  for (let i = 0; i < count; i++) {
    const t = Math.min(duration, Number((i * step).toFixed(4)));
    await seekTo(t);

    const frameAssets = typeof audit.getAssets === "function" ? (audit.getAssets(t) || {}) : (audit.assets || {});
    inspectSceneMaterials(frameAssets, t);

    const cam = audit.camera;
    if (!cam) throw new Error("MOTIONLAB_3D_AUDIT.camera is required.");
    cam.updateMatrixWorld(true);
    const camPos = new T.Vector3();
    cam.getWorldPosition(camPos);

    // 3a. Camera terrain clearance check (when terrain is provided)
    if (hasTerrain) {
      const groundY = getTerrainY(camPos.x, camPos.z);
      if (Number.isFinite(groundY) && camPos.y < groundY + minClearance) {
        terrainFailures.push({
          t,
          camera_y: Number(camPos.y.toFixed(3)),
          terrain_y: Number(groundY.toFixed(3)),
          min_required_y: Number((groundY + minClearance).toFixed(3)),
        });
      }
    }

    // 3b. Camera -> lookAt raycast occlusion check
    const lookAtRaw = typeof audit.getLookAt === "function" ? audit.getLookAt(t) : null;
    if (!lookAtRaw) {
      throw new Error("MOTIONLAB_3D_AUDIT.getLookAt(t) must return the active shot target Vector3.");
    }
    const target = lookAtRaw.isVector3 ? lookAtRaw.clone() : new T.Vector3(lookAtRaw.x, lookAtRaw.y, lookAtRaw.z);
    const toTarget = target.clone().sub(camPos);
    const targetDist = toTarget.length();
    const occluders = typeof audit.getOccluders === "function" ? audit.getOccluders(t) : (audit.occluders || []);

    if (targetDist > 0.05 && occluders.length > 0) {
      const margin = typeof audit.occlusionMargin === "number" ? audit.occlusionMargin : 0.65;
      raycaster.set(camPos, toTarget.normalize());
      raycaster.far = Math.max(0.01, targetDist - margin);
      const hits = raycaster.intersectObjects(occluders, true);
      if (hits.length > 0) {
        occlusionFailures.push({
          t,
          hit_object: hits[0].object.name || "(unnamed mesh)",
          hit_distance_m: Number(hits[0].distance.toFixed(3)),
          target_distance_m: Number(targetDist.toFixed(3)),
        });
      }
    }

    // 3c. Optional grounded asset contact check
    if (hasTerrain && typeof audit.getGroundedAssets === "function") {
      const grounded = audit.getGroundedAssets(t) || [];
      for (const item of grounded) {
        if (!item.object || item.object.visible === false) continue;
        item.object.updateMatrixWorld(true);
        const pos = new T.Vector3();
        item.object.getWorldPosition(pos);
        const ty = getTerrainY(pos.x, pos.z);
        const maxGap = typeof item.maxGap_m === "number" ? item.maxGap_m : 0.35;
        if (Number.isFinite(ty) && Math.abs(pos.y - ty) > maxGap) {
          groundingFailures.push({
            t,
            asset: item.name || item.object.name || "grounded_asset",
            asset_y: Number(pos.y.toFixed(3)),
            terrain_y: Number(ty.toFixed(3)),
            gap_m: Number((pos.y - ty).toFixed(3)),
          });
        }
      }
    }
  }

  return {
    dimensions: [width, height],
    duration_s: duration,
    step_s: step,
    min_clearance_m: minClearance,
    deterministic_seek: deterministic,
    deterministic_seek_exact: exactSeek,
    seek_readback: {total_pixels: totalPixels, changed_pixels: changedPixels, max_channel_delta: maxChannelDelta, allowed_pixels: allowedPixels, accepted_quantization: acceptedQuantization},
    assets_logged: assetLogs,
    asset_failures: assetFailures,
    terrain_failures: terrainFailures,
    occlusion_failures: occlusionFailures,
    grounding_failures: groundingFailures,
    material_warnings: materialWarnings,
  };
}"""


def check_text_encoding(scene_dir: Path) -> list[dict]:
    """Scan editable scene HTML/JS/JSON files (excluding *.glb.js) for invalid UTF-8 or U+FFFD corruption."""
    failures = []
    for ext in ("*.html", "*.js", "*.json"):
        for path in sorted(scene_dir.rglob(ext)):
            if path.name.endswith(".glb.js"):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError as exc:
                failures.append({"file": str(path.relative_to(scene_dir)), "reason": f"Invalid UTF-8: {exc}"})
                continue
            if "\ufffd" in text:
                failures.append({
                    "file": str(path.relative_to(scene_dir)),
                    "reason": "Contains U+FFFD replacement character (corrupted glyph/encoding)",
                })
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path, help="3D HTML composition or standalone test page exposing MOTIONLAB_3D_AUDIT")
    parser.add_argument("--plan", type=Path, help="Optional production-plan.json path")
    parser.add_argument("--duration", type=float, help="Timeline duration in seconds (reads plan or data-duration if omitted)")
    parser.add_argument("--step", type=float, default=0.5, help="Audit sample interval in seconds (default 0.5)")
    parser.add_argument("--min-clearance", type=float, default=0.4, help="Min camera clearance above terrain in meters")
    parser.add_argument("--landscape", action="store_true", help="Audit 1920x1080 instead of 1080x1920")
    parser.add_argument("--both", action="store_true", help="Audit both 1080x1920 and 1920x1080")
    parser.add_argument("--software", action="store_true", help="Use software WebGL (SwiftShader) fallback")
    parser.add_argument("--serve", action="store_true", default=True, help="Serve workspace over local HTTP (default: True)")
    parser.add_argument("--no-serve", dest="serve", action="store_false", help="Load scene via file:// instead of HTTP")
    parser.add_argument("--output", type=Path, help="JSON report output path")
    args = parser.parse_args()

    if not args.scene.is_file():
        parser.error(f"Scene not found: {args.scene}")

    encoding_failures = check_text_encoding(args.scene.parent)

    plan_path = args.plan or (args.scene.parent / "production-plan.json")
    if not plan_path.is_file() and args.scene.parent.name == "compositions":
        plan_path = args.scene.parent.parent / "production-plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.is_file() else {}
    duration = args.duration
    if duration is None:
        duration = plan.get("output", {}).get("duration_s") or plan.get("duration_s") or plan.get("duration")
    if not duration or not math.isfinite(float(duration)) or float(duration) <= 0:
        parser.error("Provide --duration or set output.duration_s in production-plan.json")
    duration = float(duration)
    expected_assets = plan.get("assets", {})

    cached_browser = Path.home() / "AppData/Local/ms-playwright"
    if cached_browser.is_dir():
        environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(cached_browser))

    viewports = [(1080, 1920), (1920, 1080)] if args.both else ([(1920, 1080)] if args.landscape else [(1080, 1920)])
    results = []
    any_fail = bool(encoding_failures)

    workspace_root = Path(__file__).resolve().parents[2]
    scene_resolved = args.scene.resolve()
    if scene_resolved.is_relative_to(workspace_root.resolve()):
        serve_root = workspace_root
    elif scene_resolved.parent.name == "compositions" and (scene_resolved.parent.parent / "core").is_dir():
        serve_root = scene_resolved.parent.parent
    else:
        serve_root = scene_resolved.parent
    url_ctx = serve_workspace(serve_root, scene_resolved) if args.serve else nullcontext(scene_resolved.as_uri())

    with url_ctx as scene_url, sync_playwright() as pw:
        browser = launch_browser(pw, args.software)
        for w, h in viewports:
            page = browser.new_page(viewport={"width": w, "height": h})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            observe_contexts(page)
            page.goto(scene_url, wait_until="load")
            page.evaluate("""() => {
              if (!window.MOTIONLAB_3D_AUDIT && !window.VIZ3D_AUDIT) {
                const tpl = document.querySelector("template");
                if (tpl) {
                  if (location.pathname.includes("/compositions/") && !document.querySelector("base")) {
                    const base = document.createElement("base");
                    base.href = "../";
                    document.head.prepend(base);
                  }
                  const host = document.createElement("div");
                  host.style.cssText = "position:relative;width:100vw;height:100vh;overflow:hidden;";
                  host.appendChild(document.importNode(tpl.content, true));
                  document.body.style.margin = "0";
                  document.body.appendChild(host);
                }
              }
            }""")
            verify_renderer(page, args.software)
            page.wait_for_function(
                "Boolean(window.MOTIONLAB_3D_AUDIT || window.VIZ3D_AUDIT) && (window.MOTIONLAB_3D_AUDIT?.ready !== false)",
                timeout=20000,
                polling=100,
            )
            res = page.evaluate(
                AUDIT_JS,
                [duration, args.step, args.min_clearance, expected_assets, w, h],
            )
            res["page_errors"] = errors
            res["encoding_failures"] = encoding_failures
            passed = (
                res["deterministic_seek"]
                and not errors
                and not encoding_failures
                and not res["asset_failures"]
                and not res["terrain_failures"]
                and not res["occlusion_failures"]
                and not res["grounding_failures"]
            )
            res["passed"] = passed
            results.append(res)
            if not passed:
                any_fail = True
            page.close()
        browser.close()

    report = {"scene": str(args.scene), "encoding_failures": encoding_failures, "audits": results, "passed": not any_fail}
    out_path = args.output or (args.scene.parent / f"audit_3d_{args.scene.stem}.json")
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    for res in results:
        w, h = res["dimensions"]
        tag = "PASS" if res["passed"] else "FAIL"
        print(
            f"3D Scene Audit [{w}x{h}] {tag}: "
            f"deterministic={res['deterministic_seek']}, "
            f"assets_logged={len(res['assets_logged'])}, "
            f"asset_failures={len(res['asset_failures'])}, "
            f"terrain_failures={len(res['terrain_failures'])}, "
            f"occlusion_failures={len(res['occlusion_failures'])}, "
            f"grounding_failures={len(res['grounding_failures'])}, "
            f"material_warnings={len(res['material_warnings'])}, "
            f"encoding_failures={len(encoding_failures)}, "
            f"page_errors={len(res['page_errors'])}"
        )
        for asset in res["assets_logged"]:
            d = asset["dimensions_m"]
            print(f"  Asset {asset['asset']}: {d[0]}m x {d[1]}m x {d[2]}m")

    if any_fail:
        print(f"Audit failed. See full details in {out_path}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
