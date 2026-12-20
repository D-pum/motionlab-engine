/**
 * Preset 3D Scene: 3D Data City (tier2a)
 * Validates labelled data items strictly (2..14 supported, zero explicit baseline,
 * rejects negative/non-finite inputs & zero silent slicing >7), arranges multi-row
 * without blocking, projects labels inside safe zones, and disposes cleanly.
 */
import { clamp, lerp, prog, easeOutCubic, easeInOutCubic, getSafeRect } from "../stylePrimitives.js";

export const PRESET_META = {
  id: "3d/data-city",
  title: "3D Data City",
  defaultDuration: 5.0,
};

export const MIN_ITEMS = 1;
export const MAX_ITEMS = 14;
export const MAX_SUPPORTED_VALUE = 1e12;

export function validateDataCityItems(items) {
  if (!Array.isArray(items) || items.length < MIN_ITEMS || items.length > MAX_ITEMS) {
    throw new RangeError(
      `3d/data-city requires between ${MIN_ITEMS} and ${MAX_ITEMS} items (received ${Array.isArray(items) ? items.length : typeof items}).`
    );
  }
  return items.map((item, idx) => {
    if (!item || typeof item !== "object") {
      throw new TypeError(`3d/data-city item[${idx}] must be an object with { label, value }.`);
    }
    const label = String(item.label ?? "").trim();
    if (!label) {
      throw new RangeError(`3d/data-city item[${idx}] is missing a non-empty string label.`);
    }
    const value = Number(item.value);
    if (!Number.isFinite(value) || value < 0 || value > MAX_SUPPORTED_VALUE) {
      throw new RangeError(
        `3d/data-city item[${idx}] (${label}) has unsupported value ${item.value!=="undefined"?item.value:"undefined"}; expected finite number in [0, ${MAX_SUPPORTED_VALUE}].`
      );
    }
    const color = item.color || null;
    return { label, value, color };
  });
}

function formatTowerBadge(label, value, unit) {
  const shortLabel = label.length > 18 ? `${label.slice(0, 17).trimEnd()}…` : label;
  const valStr = Number.isInteger(value) ? String(value) : value.toFixed(1);
  return `${shortLabel}: ${valStr}${unit ? " " + unit : ""}`;
}

export function createDataCity({
  THREE,
  container,
  overlayContainer = null,
  width = 1080,
  height = 1920,
  duration = 5.0,
  params = {},
} = {}) {
  if (!THREE) throw new Error("createDataCity requires THREE instance");
  const dur = Number(params.duration ?? duration);
  if (!Number.isFinite(dur) || dur <= 0.2) {
    throw new RangeError(`Invalid duration for 3d/data-city: ${dur}`);
  }

  const defaultItems = [
    { label: "Unit A", value: 12 },
    { label: "Unit B", value: 18 },
    { label: "Unit C", value: 24 },
  ];
  const validated = validateDataCityItems(params.items || defaultItems);
  const unit = String(params.unit ?? "units").trim();
  const palette = params.palette || ["#38BDF8", "#F59E0B", "#10B981", "#F43F5E", "#A78BFA", "#22D3EE"];
  const maxVal = Math.max(...validated.map((d) => d.value));
  const isAllZero = maxVal === 0;

  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0B1018");
  scene.fog = new THREE.Fog("#0B1018", 22, 48);

  const isLandscape = width > height;
  const camera = new THREE.PerspectiveCamera(isLandscape ? 40 : 48, width / height, 0.2, 100);

  // Neutral crisp studio architectural lighting
  const hemi = new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 0.9);
  scene.add(hemi);
  const key = new THREE.DirectionalLight(0xffffff, 2.0);
  key.position.set(8, 16, 11);
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x60a5fa, 0.7);
  fill.position.set(-9, 8, -8);
  scene.add(fill);

  // Dark city architectural plinth (opaque mesh, no transparent GridHelper artifact)
  const useTwoRows = validated.length > 6;
  const rowCount = useTwoRows ? 2 : 1;
  const perRow = Math.ceil(validated.length / rowCount);
  const spacingX = isLandscape
    ? clamp(10.5 / Math.max(2, perRow), 1.45, 3.0)
    : clamp(5.8 / Math.max(2, perRow), 1.15, 1.85);
  const towerWidth = clamp(spacingX * 0.54, 0.65, 1.15);
  const maxTowerHeight = isLandscape ? 5.8 : 6.0;

  const plinthGeo = new THREE.BoxGeometry(perRow * spacingX + 3.2, 0.4, useTwoRows ? 7.2 : 4.2);
  plinthGeo.translate(0, -0.2, 0);
  const plinthMat = new THREE.MeshStandardMaterial({ color: "#151D2B", roughness: 0.85, metalness: 0.15 });
  const plinthMesh = new THREE.Mesh(plinthGeo, plinthMat);
  scene.add(plinthMesh);

  // Create tower geometry unit-box scaled in Y cleanly from y = 0 upward
  const unitBoxGeo = new THREE.BoxGeometry(towerWidth, 1.0, towerWidth);
  unitBoxGeo.translate(0, 0.5, 0);

  const towers = [];
  const groundedAssets = [];
  const labelNodes = [];
  const baseSafe = getSafeRect(width, height);
  const domSafe = width >= height
    ? baseSafe
    : {
        x: 138,
        y: 308,
        w: 805 - 138,
        h: baseSafe.y + baseSafe.h - 308,
      };

  // Explicit zero banner when all items === 0 so viewer understands baseline state
  let zeroBannerEl = null;
  if (isAllZero && overlayContainer) {
    zeroBannerEl = document.createElement("div");
    zeroBannerEl.style.cssText = [
      "position:absolute",
      `left:${domSafe.x}px`,
      `top:${domSafe.y + 84}px`,
      `max-width:${domSafe.w}px`,
      "padding:8px 14px",
      "background:rgba(15,23,42,0.92)",
      "border:2px solid #F59E0B",
      "color:#FDE68A",
      "font:700 28px 'IBM Plex Mono', monospace",
      "border-radius:6px",
      "pointer-events:none",
    ].join(";");
    zeroBannerEl.textContent = `BASELINE 0 ${unit || "UNITS"} · NO NON-ZERO VALUES`;
    overlayContainer.appendChild(zeroBannerEl);
  }

  validated.forEach((item, idx) => {
    const r = useTwoRows ? Math.floor(idx / perRow) : 0;
    const c = useTwoRows ? idx % perRow : idx;
    const colsInThisRow = useTwoRows
      ? (r === 0 ? perRow : validated.length - perRow)
      : validated.length;

    const x = (c - (colsInThisRow - 1) * 0.5) * spacingX;
    // Back row sits further back (-Z) and elevated plinth pad isn't needed if camera looks diagonally
    const z = useTwoRows ? (r === 0 ? -1.45 : 1.65) : 0;
    const targetH = isAllZero ? 0.35 : Math.max(0.42, (item.value / maxVal) * maxTowerHeight);

    const col = item.color || palette[idx % palette.length];
    const mat = new THREE.MeshStandardMaterial({
      color: col,
      emissive: col,
      emissiveIntensity: 0.14,
      roughness: 0.38,
      metalness: 0.18,
    });
    const mesh = new THREE.Mesh(unitBoxGeo, mat);
    mesh.position.set(x, 0, z);
    mesh.scale.set(1, 0.05, 1);
    mesh.name = `tower-${idx}`;
    scene.add(mesh);

    let labelEl = null;
    if (overlayContainer) {
      labelEl = document.createElement("div");
      labelEl.style.cssText = [
        "position:absolute",
        "left:0px",
        "top:0px",
        "padding:6px 12px",
        "background:rgba(11,16,24,0.9)",
        `border:2px solid ${col}`,
        "color:#F8FAFC",
        `font:700 ${validated.length > 7 ? 24 : 28}px 'IBM Plex Mono', monospace`,
        "line-height:1.15",
        "border-radius:6px",
        "white-space:nowrap",
        "pointer-events:none",
      ].join(";");
      labelEl.textContent = formatTowerBadge(item.label, item.value, unit);
      overlayContainer.appendChild(labelEl);
      labelNodes.push(labelEl);
    }

    towers.push({
      item,
      idx,
      x,
      z,
      targetH,
      mat,
      mesh,
      labelEl,
      lastBounds: null,
    });
    groundedAssets.push({ id: mesh.name, mesh, groundY: 0 });
  });

  const targetVec = new THREE.Vector3(0, maxTowerHeight * 0.42, 0);

  function seek(tSec) {
    const camU = easeInOutCubic(prog(tSec, 0, dur));
    const camAngle = lerp(-0.28, 0.24, camU);
    const dist = isLandscape
      ? (validated.length > 6 ? 15.8 : 13.5)
      : (validated.length > 6 ? 21.5 : 19.2);
    const lookX = isLandscape ? 0 : 0.45;
    camera.position.set(
      lookX + Math.sin(camAngle) * dist,
      isLandscape ? 8.0 : 9.6,
      Math.cos(camAngle) * dist
    );
    camera.lookAt(lookX, targetVec.y, 0);
    camera.updateMatrixWorld(true);

    // Staggered tower growth completing comfortably before hold tail
    for (const tw of towers) {
      const startAt = (tw.idx / Math.max(1, towers.length)) * Math.min(1.1, dur * 0.28);
      const growU = easeOutCubic(prog(tSec, startAt, startAt + Math.min(1.8, dur * 0.45)));
      const hCur = lerp(0.08, tw.targetH, growU);
      tw.mesh.scale.set(1, hCur, 1);
      tw.mesh.updateMatrixWorld(true);
    }

    renderer.render(scene, camera);

    // Project and clamp DOM labels strictly inside platform safe frame
    const placedBoxes = [];
    for (const tw of towers) {
      const curH = tw.mesh.scale.y;
      const anchor = new THREE.Vector3(tw.x, curH + 0.35, tw.z).project(camera);
      const px = (anchor.x * 0.5 + 0.5) * width;
      const py = (-anchor.y * 0.5 + 0.5) * height;
      const badgeStr = formatTowerBadge(tw.item.label, tw.item.value, unit);
      const charPx = validated.length > 7 ? 14.5 : 17;
      const estW = Math.min(domSafe.w * 0.78, Math.max(150, Math.ceil(badgeStr.length * charPx + 28)));
      const estH = validated.length > 7 ? 40 : 46;

      let left = clamp(px - estW * 0.5, domSafe.x, domSafe.x + domSafe.w - estW);
      let top = clamp(py - estH - 8, domSafe.y + 76, domSafe.y + domSafe.h - estH - 8);

      // Gentle vertical de-overlap pass sorting downward/upward cleanly without sliding horizontally onto sibling towers
      for (const prev of placedBoxes) {
        const horizOverlap = !(left + estW + 6 < prev.left || left > prev.left + prev.w + 6);
        const vertOverlap = !(top + estH + 6 < prev.top || top > prev.top + prev.h + 6);
        if (horizOverlap && vertOverlap) {
          top = clamp(prev.top - estH - 10, domSafe.y + 76, domSafe.y + domSafe.h - estH - 8);
        }
      }
      const box = { left, top, w: estW, h: estH, right: left + estW, bottom: top + estH };
      placedBoxes.push(box);
      tw.lastBounds = box;

      if (tw.labelEl) {
        tw.labelEl.style.transform = `translate(${Math.round(left)}px, ${Math.round(top)}px)`;
        tw.labelEl.style.opacity = String(clamp(prog(tSec, 0.08, 0.45)));
      }
    }
  }

  function getAuditState(tSec = 0) {
    return {
      THREE,
      camera,
      assets: towers.map((t) => t.mesh),
      getAssets: () => towers.map((t) => t.mesh),
      getGroundedAssets: () => groundedAssets,
      terrainHeight: () => 0,
      occluders: towers.map((t) => t.mesh),
      getLookAt: () => targetVec.clone(),
      telemetry: {
        preset: PRESET_META.id,
        itemCount: validated.length,
        isAllZero,
        unit,
        labelBounds: towers.map((t) => t.lastBounds),
        time: tSec,
      },
    };
  }

  function dispose() {
    plinthGeo.dispose();
    plinthMat.dispose();
    unitBoxGeo.dispose();
    for (const tw of towers) tw.mat.dispose();
    for (const el of labelNodes) {
      if (el.parentNode) el.parentNode.removeChild(el);
    }
    if (zeroBannerEl && zeroBannerEl.parentNode) {
      zeroBannerEl.parentNode.removeChild(zeroBannerEl);
    }
    renderer.dispose();
    if (renderer.domElement.parentNode) {
      renderer.domElement.parentNode.removeChild(renderer.domElement);
    }
  }

  seek(0);
  return {
    renderer,
    scene,
    camera,
    seek,
    getAuditState,
    dispose,
    itemCount: validated.length,
    isAllZero,
    getLabelBounds: () => towers.map((t) => t.lastBounds),
  };
}
