/**
 * Preset 3D Scene: Low-Poly River Valley World (tier2a)
 * Adapted for MotionLab HyperFrames lifecycle with samplePoissonXZ scatter,
 * river & camera corridor exclusion, exact terrain grounding, and full disposal.
 */
import { clamp, lerp, prog, easeInOutCubic, fbm2D, createRng } from "../stylePrimitives.js";
import { samplePoissonXZ } from "../poissonPlacement.js";

export const PRESET_META = {
  id: "3d/low-poly-world",
  title: "Low-Poly 3D World",
  defaultDuration: 5.0,
};

const PALETTES = {
  "emerald-valley": {
    sky: "#0D1A26",
    fog: "#132636",
    lowGrass: [0.22, 0.48, 0.32],
    midSlope: [0.46, 0.38, 0.28],
    highPeak: [0.88, 0.92, 0.95],
    riverSand: [0.76, 0.67, 0.48],
    water: "#1F78B4",
    foliage: ["#2E7D32", "#388E3C", "#43A047"],
    trunk: "#5D4037",
  },
  "saffron-plateau": {
    sky: "#22140F",
    fog: "#2E1C14",
    lowGrass: [0.68, 0.45, 0.24],
    midSlope: [0.58, 0.31, 0.21],
    highPeak: [0.94, 0.85, 0.72],
    riverSand: [0.82, 0.69, 0.48],
    water: "#2A7F8E",
    foliage: ["#6B8E23", "#8A9A32", "#D4882A"],
    trunk: "#4A2E20",
  },
};

export function createLowPolyWorld({
  THREE,
  container,
  width = 1080,
  height = 1920,
  duration = 5.0,
  params = {},
} = {}) {
  if (!THREE) throw new Error("createLowPolyWorld requires THREE instance");
  const dur = Number(params.duration ?? duration);
  if (!Number.isFinite(dur) || dur <= 0.2) {
    throw new RangeError(`Invalid duration for 3d/low-poly-world: ${dur}`);
  }
  const seed = Number.isFinite(Number(params.seed)) ? Number(params.seed) : 42;
  const palSpec = typeof params.palette === "object" && params.palette
    ? { ...PALETTES["emerald-valley"], ...params.palette }
    : (PALETTES[String(params.palette || "emerald-valley")] || PALETTES["emerald-valley"]);

  const treeCount = clamp(Math.round(Number(params.treeCount ?? 30)), 6, 80);

  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(palSpec.sky);
  scene.fog = new THREE.FogExp2(palSpec.fog, 0.022);

  const isLandscape = width > height;
  const camera = new THREE.PerspectiveCamera(isLandscape ? 46 : 54, width / height, 0.2, 160);

  // Studio neutral lighting + warm valley sun
  const hemi = new THREE.HemisphereLight(0xd8ecff, 0x3b2e22, 0.85);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff1d6, 2.2);
  sun.position.set(12, 18, 10);
  scene.add(sun);
  const rim = new THREE.DirectionalLight(0x74b9ff, 0.65);
  rim.position.set(-14, 10, -12);
  scene.add(rim);

  const riverCenterX = (z) => Math.sin(z * 0.22 + (seed % 19) * 0.35) * 2.1;
  const riverHalfWidth = 1.85;

  const terrainHeight = (x, z) => {
    const rx = riverCenterX(z);
    const distRiver = Math.abs(x - rx);
    const valleyNoise = (fbm2D(x * 0.14 + 7.3, z * 0.14 - 4.1, 3, seed) - 0.35) * 4.2;
    const ridgeRise = Math.max(0, distRiver - riverHalfWidth) * 0.36;
    const rawH = ridgeRise + valleyNoise * Math.min(1, distRiver / (riverHalfWidth + 1.5));
    if (distRiver < riverHalfWidth) {
      const bank = (distRiver / riverHalfWidth);
      return lerp(-0.65, 0.08, bank * bank);
    }
    return Math.max(0.08, rawH);
  };

  // Terrain mesh
  const terrW = 32;
  const terrD = 46;
  const terrGeo = new THREE.PlaneGeometry(terrW, terrD, 48, 64);
  terrGeo.rotateX(-Math.PI / 2);
  const pos = terrGeo.attributes.position;
  const colors = new Float32Array(pos.count * 3);

  for (let i = 0; i < pos.count; i++) {
    const vx = pos.getX(i);
    const vz = pos.getZ(i);
    const vy = terrainHeight(vx, vz);
    pos.setY(i, vy);

    let rgb = palSpec.lowGrass;
    if (vy < 0.14) rgb = palSpec.riverSand;
    else if (vy > 3.6) rgb = palSpec.highPeak;
    else if (vy > 2.1) rgb = palSpec.midSlope;
    colors[i * 3] = rgb[0];
    colors[i * 3 + 1] = rgb[1];
    colors[i * 3 + 2] = rgb[2];
  }
  terrGeo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  pos.needsUpdate = true;
  terrGeo.attributes.color.needsUpdate = true;
  terrGeo.computeVertexNormals();

  const terrMat = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.92,
    metalness: 0.02,
    flatShading: true,
  });
  const terrainMesh = new THREE.Mesh(terrGeo, terrMat);
  terrainMesh.name = "valley-terrain";
  scene.add(terrainMesh);

  // Flowing river ribbon sitting inside riverbed
  const waterGeo = new THREE.PlaneGeometry(8.5, terrD, 12, 48);
  waterGeo.rotateX(-Math.PI / 2);
  const waterPos = waterGeo.attributes.position;
  const baseWaterX = new Float32Array(waterPos.count);
  for (let i = 0; i < waterPos.count; i++) {
    const wx = waterPos.getX(i) + riverCenterX(waterPos.getZ(i));
    baseWaterX[i] = wx;
    waterPos.setX(i, wx);
    waterPos.setY(i, -0.18);
  }
  waterPos.needsUpdate = true;
  const waterMat = new THREE.MeshStandardMaterial({
    color: palSpec.water,
    roughness: 0.18,
    metalness: 0.15,
    flatShading: true,
  });
  const waterMesh = new THREE.Mesh(waterGeo, waterMat);
  waterMesh.name = "valley-river";
  scene.add(waterMesh);

  // Hero mountain landmark + watchtower beacon at center of valley bend (lookAt subject!)
  const beaconZ = -4.5;
  const beaconX = riverCenterX(beaconZ) + 4.2;
  const beaconY = terrainHeight(beaconX, beaconZ);
  const beaconGroup = new THREE.Group();
  beaconGroup.position.set(beaconX, beaconY, beaconZ);

  const plinthGeo = new THREE.CylinderGeometry(0.95, 1.25, 0.8, 6);
  plinthGeo.translate(0, 0.4, 0);
  const plinthMat = new THREE.MeshStandardMaterial({ color: "#D6C5A9", roughness: 0.85, flatShading: true });
  const plinth = new THREE.Mesh(plinthGeo, plinthMat);

  const spireGeo = new THREE.ConeGeometry(0.75, 2.2, 6);
  spireGeo.translate(0, 1.9, 0);
  const spireMat = new THREE.MeshStandardMaterial({ color: "#E88D38", roughness: 0.5, flatShading: true });
  const spire = new THREE.Mesh(spireGeo, spireMat);
  beaconGroup.add(plinth, spire);
  beaconGroup.name = "hero-landmark";
  scene.add(beaconGroup);

  // Camera path & exclusion check so trees stay clear of river, landmark, and sightline corridor
  const cameraPathPos = (u) => {
    const startZ = Number(params.path?.startZ ?? 12.5);
    const endZ = Number(params.path?.endZ ?? -1.5);
    const z = lerp(startZ, endZ, easeInOutCubic(u));
    const x = riverCenterX(z) - lerp(2.8, 1.2, u);
    const groundY = Math.max(0.2, terrainHeight(x, z));
    const y = groundY + lerp(4.2, 3.3, u);
    return new THREE.Vector3(x, y, z);
  };

  const lookTargetPos = (u) => {
    const z = lerp(beaconZ + 3.5, beaconZ, u);
    const x = lerp(riverCenterX(z) + 0.8, beaconX * 0.65, u);
    return new THREE.Vector3(x, beaconY + 0.9, z);
  };

  const distPointToSeg2D = (px, pz, ax, az, bx, bz) => {
    const vx = bx - ax;
    const vz = bz - az;
    const wx = px - ax;
    const wz = pz - az;
    const denom = vx * vx + vz * vz;
    const proj = denom > 1e-6 ? clamp((wx * vx + wz * vz) / denom, 0, 1) : 0;
    return Math.hypot(px - (ax + proj * vx), pz - (az + proj * vz));
  };

  const treePoints = samplePoissonXZ({
    bounds: { minX: -12.5, maxX: 12.5, minZ: -17.5, maxZ: 13.5 },
    minDistance: 2.15,
    seed: seed + 17,
    maxCount: treeCount,
    terrainHeight,
    isExcluded: (x, z) => {
      if (Math.abs(x - riverCenterX(z)) < riverHalfWidth + 1.2) return true;
      if (Math.hypot(x - beaconX, z - beaconZ) < 2.6) return true;
      // Clear camera glide corridor across samples u in [0, 1]
      for (let s = 0; s <= 10; s++) {
        const u = s / 10;
        const cp = cameraPathPos(u);
        const lp = lookTargetPos(u);
        if (Math.hypot(x - cp.x, z - cp.z) < 2.8) return true;
        if (distPointToSeg2D(x, z, cp.x, cp.z, lp.x, lp.z) < 1.9) return true;
      }
      return false;
    },
  });

  // Shared tree geometry with local base exactly at y = 0 for verifiable terrain contact!
  const trunkGeo = new THREE.CylinderGeometry(0.14, 0.22, 0.85, 6);
  trunkGeo.translate(0, 0.425, 0);
  const trunkMat = new THREE.MeshStandardMaterial({ color: palSpec.trunk, roughness: 0.9, flatShading: true });
  const tier1Geo = new THREE.ConeGeometry(0.88, 1.45, 7);
  tier1Geo.translate(0, 1.45, 0);
  const tier2Geo = new THREE.ConeGeometry(0.64, 1.2, 7);
  tier2Geo.translate(0, 2.25, 0);
  const foliageMats = palSpec.foliage.map(
    (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.85, flatShading: true })
  );

  const rand = createRng(seed + 99);
  const trees = [];
  const groundedAssets = [
    { id: "hero-landmark", mesh: beaconGroup, groundY: beaconY },
  ];

  treePoints.forEach((pt, idx) => {
    const g = new THREE.Group();
    const scale = 0.82 + rand() * 0.46;
    const tMesh = new THREE.Mesh(trunkGeo, trunkMat);
    const f1 = new THREE.Mesh(tier1Geo, foliageMats[idx % foliageMats.length]);
    const f2 = new THREE.Mesh(tier2Geo, foliageMats[(idx + 1) % foliageMats.length]);
    g.add(tMesh, f1, f2);
    g.position.set(pt.x, pt.y, pt.z);
    g.scale.setScalar(scale);
    g.rotation.y = rand() * Math.PI * 2;
    g.name = `tree-${idx}`;
    scene.add(g);
    trees.push({ group: g, groundY: pt.y, baseScale: scale, phase: rand() * Math.PI * 2 });
    groundedAssets.push({ id: g.name, mesh: g, groundY: pt.y });
  });

  // Expose live state for audit_3d_scene and deterministic seeks
  let currentLookAt = lookTargetPos(0);

  function seek(tSec) {
    const u = prog(tSec, 0, dur);
    const cp = cameraPathPos(u);
    currentLookAt = lookTargetPos(u);
    camera.position.copy(cp);
    camera.lookAt(currentLookAt);

    // Subtle deterministic breeze sway + river wave ripple
    for (let i = 0; i < waterPos.count; i++) {
      const wz = waterPos.getZ(i);
      const rip = Math.sin(wz * 1.1 - tSec * 3.2) * 0.045;
      waterPos.setY(i, -0.18 + rip);
    }
    waterPos.needsUpdate = true;

    for (const item of trees) {
      item.group.rotation.z = Math.sin(tSec * 2.1 + item.phase) * 0.025;
    }

    camera.updateMatrixWorld(true);
    scene.updateMatrixWorld(true);
    renderer.clear(true, true, true);
    renderer.render(scene, camera);
  }

  function getAuditState(tSec = 0) {
    return {
      THREE,
      camera,
      assets: [beaconGroup, ...trees.map((item) => item.group)],
      getAssets: () => [beaconGroup, ...trees.map((item) => item.group)],
      getGroundedAssets: () => groundedAssets,
      terrainHeight,
      occluders: [beaconGroup, ...trees.map((item) => item.group)],
      getLookAt: () => currentLookAt.clone(),
      telemetry: {
        seed,
        treeCount: trees.length,
        preset: PRESET_META.id,
        time: tSec,
      },
    };
  }

  function dispose() {
    terrGeo.dispose();
    terrMat.dispose();
    waterGeo.dispose();
    waterMat.dispose();
    plinthGeo.dispose();
    plinthMat.dispose();
    spireGeo.dispose();
    spireMat.dispose();
    trunkGeo.dispose();
    trunkMat.dispose();
    tier1Geo.dispose();
    tier2Geo.dispose();
    for (const m of foliageMats) m.dispose();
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
    treeCount: trees.length,
  };
}
