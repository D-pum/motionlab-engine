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
  const deterministic = snapA === canvas.toDataURL();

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
    assets_logged: assetLogs,
    asset_failures: assetFailures,
    terrain_failures: terrainFailures,
    occlusion_failures: occlusionFailures,
    grounding_failures: groundingFailures,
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
    url_ctx = serve_workspace(workspace_root, args.scene) if args.serve else nullcontext(args.scene.resolve().as_uri())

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
    out_path = args.output or (args.scene.parent / "audit_3d_scene.json")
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
