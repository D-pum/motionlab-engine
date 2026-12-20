/**
 * Preset 3D Scene: Particle Morph 3D (tier2a)
 * Dynamically measures wrapped glyphs via Offscreen/2D Canvas (zero 10-char truncation),
 * resolves a deterministic seeded point cloud into the legible word at narration cue,
 * and proves reproducible midpoint + stable hold with buffer needsUpdate & disposal.
 */
import { clamp, lerp, prog, easeInOutCubic, createRng } from "../stylePrimitives.js";

export const PRESET_META = {
  id: "3d/particle-morph",
  title: "Particle Morph 3D",
  defaultDuration: 5.0,
};

export const MAX_TEXT_LENGTH = 48;

function wrapLines(ctx, text, maxLineWidth) {
  const words = text.split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const lines = [];
  let current = words[0];
  for (let i = 1; i < words.length; i++) {
    const candidate = `${current} ${words[i]}`;
    if (ctx.measureText(candidate).width <= maxLineWidth) {
      current = candidate;
    } else {
      lines.push(current);
      current = words[i];
    }
  }
  lines.push(current);
  // If a single long token exceeds maxLineWidth, break it explicitly at measured char index
  const fitted = [];
  for (const line of lines) {
    if (ctx.measureText(line).width <= maxLineWidth) {
      fitted.push(line);
      continue;
    }
    let chunk = "";
    for (const ch of line) {
      if (chunk && ctx.measureText(chunk + ch).width > maxLineWidth) {
        fitted.push(chunk);
        chunk = ch;
      } else {
        chunk += ch;
      }
    }
    if (chunk) fitted.push(chunk);
  }
  return fitted;
}

export function sampleGlyphTargets(text, {
  density = 1.0,
  seed = 42,
  worldSpanX = 7.4,
} = {}) {
  const cleaned = String(text ?? "").trim();
  if (!cleaned) {
    throw new RangeError("3d/particle-morph requires non-empty text.");
  }
  if (cleaned.length > MAX_TEXT_LENGTH) {
    throw new RangeError(
      `3d/particle-morph text length (${cleaned.length}) exceeds maximum supported ${MAX_TEXT_LENGTH} characters.`
    );
  }
  if (/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(cleaned)) {
    throw new RangeError("3d/particle-morph text contains unsupported control characters.");
  }
  const dens = Number(density);
  if (!Number.isFinite(dens) || dens < 0.25 || dens > 3.0) {
    throw new RangeError(`3d/particle-morph density must be in [0.25, 3.0] (got ${density}).`);
  }

  // Render wrapped lines onto high-resolution 2D canvas and measure exact glyph pixels
  const cw = 1024;
  const ch = 440;
  const pad = 44;
  const canvas = document.createElement("canvas");
  canvas.width = cw;
  canvas.height = ch;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#000000";
  ctx.fillRect(0, 0, cw, ch);

  let fontSize = cleaned.length > 14 ? 92 : 128;
  let lines = [cleaned];
  while (fontSize >= 44) {
    ctx.font = `900 ${fontSize}px 'Montserrat', 'Inter', sans-serif`;
    lines = wrapLines(ctx, cleaned, cw - pad * 2);
    const totalH = lines.length * fontSize * 1.18;
    const maxW = Math.max(...lines.map((l) => ctx.measureText(l).width));
    if (lines.length <= 3 && totalH <= ch - pad * 2 && maxW <= cw - pad * 2) {
      break;
    }
    fontSize -= 8;
  }

  ctx.fillStyle = "#FFFFFF";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  const lineH = fontSize * 1.15;
  const startY = ch * 0.5 - ((lines.length - 1) * lineH) * 0.5;
  lines.forEach((ln, idx) => {
    ctx.fillText(ln, cw * 0.5, startY + idx * lineH);
  });

  const img = ctx.getImageData(0, 0, cw, ch).data;
  const lit = [];
  const stepPx = Math.max(3, Math.round(5 / Math.sqrt(dens)));
  for (let py = 0; py < ch; py += stepPx) {
    for (let px = 0; px < cw; px += stepPx) {
      if (img[(py * cw + px) * 4] > 128) {
        lit.push([px, py]);
      }
    }
  }
  if (lit.length === 0) {
    throw new Error(`3d/particle-morph produced zero glyph pixels for ${JSON.stringify(cleaned)}.`);
  }

  // Deterministic Fisher-Yates downsampling to keep particle budget smooth & uniform
  const rand = createRng(seed);
  for (let i = lit.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    const tmp = lit[i];
    lit[i] = lit[j];
    lit[j] = tmp;
  }
  const targetCount = Math.min(lit.length, Math.round(1400 * dens));
  const selected = lit.slice(0, targetCount);

  const worldScale = worldSpanX / (cw - pad * 2);
  const targets = new Float32Array(targetCount * 3);
  const starts = new Float32Array(targetCount * 3);

  for (let i = 0; i < targetCount; i++) {
    const [gx, gy] = selected[i];
    targets[i * 3] = (gx - cw * 0.5) * worldScale;
    targets[i * 3 + 1] = -(gy - ch * 0.5) * worldScale + 0.65;
    targets[i * 3 + 2] = (rand() - 0.5) * 0.14;

    // Seeded spherical nebula start distribution
    const theta = rand() * Math.PI * 2;
    const phi = Math.acos(2 * rand() - 1);
    const rad = 2.6 + rand() * 3.8;
    starts[i * 3] = Math.sin(phi) * Math.cos(theta) * rad;
    starts[i * 3 + 1] = Math.sin(phi) * Math.sin(theta) * rad + 0.6;
    starts[i * 3 + 2] = Math.cos(phi) * rad;
  }

  return {
    text: cleaned,
    lines,
    fontSize,
    count: targetCount,
    targets,
    starts,
  };
}

export function createParticleMorph({
  THREE,
  container,
  width = 1080,
  height = 1920,
  duration = 5.0,
  params = {},
} = {}) {
  if (!THREE) throw new Error("createParticleMorph requires THREE instance");
  const dur = Number(params.duration ?? duration);
  if (!Number.isFinite(dur) || dur <= 0.2) {
    throw new RangeError(`Invalid duration for 3d/particle-morph: ${dur}`);
  }

  const seed = Number.isFinite(Number(params.seed)) ? Number(params.seed) : 42;
  const density = Number(params.density ?? 1.0);
  const morphStart = Number(params.scatterStart ?? 0.25);
  const resolveCue = Number(params.resolveAt ?? Math.min(2.6, dur * 0.58));

  const isLandscape = width > height;
  const sample = sampleGlyphTargets(params.text ?? "MOTIONLAB 3D", {
    density,
    seed,
    worldSpanX: isLandscape ? 9.4 : 4.85,
  });

  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0A0D16");

  const camera = new THREE.PerspectiveCamera(46, width / height, 0.2, 100);
  camera.position.set(0, 0.7, isLandscape ? 11.2 : 12.2);
  camera.lookAt(0, 0.65, 0);

  const hemi = new THREE.HemisphereLight(0xcbe8ff, 0x161b2e, 1.0);
  scene.add(hemi);
  const key = new THREE.DirectionalLight(0x38bdf8, 1.8);
  key.position.set(6, 10, 8);
  scene.add(key);

  // Subtle metallic stage anchor base ring well below floating glyph cloud
  const baseGeo = new THREE.CylinderGeometry(2.8, 3.0, 0.14, 32);
  baseGeo.translate(0, -1.65, 0);
  const baseMat = new THREE.MeshStandardMaterial({ color: "#1B2438", roughness: 0.45, metalness: 0.5 });
  const baseMesh = new THREE.Mesh(baseGeo, baseMat);
  baseMesh.name = "particle-stage-base";
  scene.add(baseMesh);

  // Particle spheres rendered via crisp opaque InstancedMesh (clean spatial audit + sharp 3D shading!)
  const particleGeo = new THREE.OctahedronGeometry(0.055, 0);
  const particleMat = new THREE.MeshStandardMaterial({
    color: "#FFFFFF",
    emissive: "#22D3EE",
    emissiveIntensity: 0.45,
    roughness: 0.25,
    metalness: 0.2,
  });
  const swarm = new THREE.InstancedMesh(particleGeo, particleMat, sample.count);
  swarm.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  swarm.name = "glyph-particle-cloud";

  const colorA = new THREE.Color("#38BDF8");
  const colorB = new THREE.Color("#FACC15");
  const tmpColor = new THREE.Color();
  const dummy = new THREE.Object3D();

  for (let i = 0; i < sample.count; i++) {
    const colMix = (i % 9) / 8;
    tmpColor.copy(colorA).lerp(colorB, colMix * 0.65);
    swarm.setColorAt(i, tmpColor);
  }
  if (swarm.instanceColor) swarm.instanceColor.needsUpdate = true;
  scene.add(swarm);

  const lookVec = new THREE.Vector3(0, 0.65, 0);
  const resolvedPositions = [];

  function seek(tSec) {
    const rawU = prog(tSec, morphStart, resolveCue);
    const morphU = easeInOutCubic(rawU);

    // Camera subtle arc settles firmly cleanly into straight-on readable hold after resolveCue
    const camOrbit = lerp(-0.22, 0.0, clamp(prog(tSec, 0, resolveCue)));
    const camDist = isLandscape ? 11.2 : 12.2;
    camera.position.set(Math.sin(camOrbit) * camDist, 0.7, Math.cos(camOrbit) * camDist);
    camera.lookAt(lookVec);
    camera.updateMatrixWorld(true);

    resolvedPositions.length = 0;
    for (let i = 0; i < sample.count; i++) {
      const ix = lerp(sample.starts[i * 3], sample.targets[i * 3], morphU);
      const iy = lerp(sample.starts[i * 3 + 1], sample.targets[i * 3 + 1], morphU);
      const iz = lerp(sample.starts[i * 3 + 2], sample.targets[i * 3 + 2], morphU);
      dummy.position.set(ix, iy, iz);
      dummy.scale.setScalar(lerp(0.85, 1.0, morphU));
      dummy.updateMatrix();
      swarm.setMatrixAt(i, dummy.matrix);
      if (i < 12) resolvedPositions.push([ix, iy, iz]);
    }
    swarm.instanceMatrix.needsUpdate = true;
    renderer.render(scene, camera);
  }

  function getAuditState(tSec = 0) {
    return {
      THREE,
      camera,
      assets: [baseMesh, swarm],
      getAssets: () => [baseMesh, swarm],
      getGroundedAssets: () => [{ id: "particle-stage-base", mesh: baseMesh, groundY: -1.65 }],
      occluders: [],
      getLookAt: () => lookVec.clone(),
      telemetry: {
        preset: PRESET_META.id,
        text: sample.text,
        lines: sample.lines,
        fontSize: sample.fontSize,
        count: sample.count,
        resolveCue,
        samplePositions: resolvedPositions.slice(),
        time: tSec,
      },
    };
  }

  function dispose() {
    baseGeo.dispose();
    baseMat.dispose();
    particleGeo.dispose();
    particleMat.dispose();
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
    sample,
  };
}
