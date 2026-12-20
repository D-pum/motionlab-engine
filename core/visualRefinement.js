import * as THREE from "./vendor/three/build/three.module.js";

// Repeatable integer hash. Each texture and effect retains its own seed.
function hash(x, y, seed) {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

function noise(x, y, periodX, periodY, seed) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  let tx = x - ix;
  let ty = y - iy;
  tx = tx * tx * (3 - 2 * tx);
  ty = ty * ty * (3 - 2 * ty);
  const nextX = (ix + 1) % periodX;
  const nextY = (iy + 1) % periodY;
  const a = hash(ix % periodX, iy % periodY, seed);
  const b = hash(nextX, iy % periodY, seed);
  const c = hash(ix % periodX, nextY, seed);
  const d = hash(nextX, nextY, seed);
  return THREE.MathUtils.lerp(THREE.MathUtils.lerp(a, b, tx), THREE.MathUtils.lerp(c, d, tx), ty);
}

const SURFACES = Object.freeze({
  paintedSteel: { color: 0xc99638, metalness: 0.18, roughness: 0.58, scale: 0.018, grain: 0.19, wear: 0.11, stretch: 2 },
  bareSteel: { color: 0x969c9e, metalness: 0.83, roughness: 0.36, scale: 0.007, grain: 0.16, wear: 0.04, stretch: 8 },
  concrete: { color: 0x807b72, metalness: 0, roughness: 0.91, scale: 0.034, grain: 0.27, wear: 0.14, stretch: 1 },
  rubber: { color: 0x303233, metalness: 0, roughness: 0.78, scale: 0.012, grain: 0.13, wear: 0.03, stretch: 2 },
});

function texture(data, size, repeat, colorSpace) {
  const map = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(...repeat);
  map.colorSpace = colorSpace;
  map.magFilter = THREE.LinearFilter;
  map.minFilter = THREE.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

/**
 * Material-scale procedural grain, roughness variation and localized surface wear.
 * Share each returned material among parts with matching finish; avoid per-mesh maps.
 * Generated maps belong to the caller and can be disposed by disposeStage().
 */
export function createRefinedSurface(kind, options = {}) {
  const preset = SURFACES[kind];
  if (!preset) throw new Error("Unknown refinement surface: " + kind);
  const { color, metalness, roughness, scale, grain, wear, stretch } = { ...preset, ...options };
  const size = options.size ?? 256;
  const seed = options.seed ?? 1;
  const repeat = options.repeat ?? [1, 1];
  if (!Number.isInteger(size) || size < 32 || size > 1024) {
    throw new RangeError("Refinement texture size must be an integer from 32 to 1024");
  }

  const colorMap = new Uint8Array(size * size * 4);
  const roughMap = new Uint8Array(colorMap.length);
  const heightMap = new Uint8Array(colorMap.length);
  const baseColor = new THREE.Color(color);
  baseColor.convertLinearToSRGB();
  const byte = n => Math.round(THREE.MathUtils.clamp(n, 0, 1) * 255);

  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const v = y / size;
      const broad = noise(u * 8, v * 8, 8, 8, seed);
      const brush = noise(u * 16, v * 16 * stretch, 16, 16 * stretch, seed + 11);
      const fine = hash(x, y, seed + 31);
      const mottling = 0.45 * broad + 0.35 * brush + 0.20 * fine;
      const pit = THREE.MathUtils.smoothstep(broad * 0.75 + brush * 0.25, 0.66, 0.90) * wear;
      const shade = 1 + grain * (mottling - 0.5) * 2 - pit;
      const rgh = byte(roughness + (mottling - 0.5) * 0.34 + pit * 0.3);
      const height = byte(0.5 + (brush - 0.5) * 0.42 + (fine - 0.5) * 0.17 - pit * 0.5);
      const i = (y * size + x) * 4;
      colorMap.set([byte(baseColor.r * shade), byte(baseColor.g * shade), byte(baseColor.b * shade), 255], i);
      roughMap.set([rgh, rgh, rgh, 255], i);
      heightMap.set([height, height, height, 255], i);
    }
  }

  return new THREE.MeshStandardMaterial({
    map: texture(colorMap, size, repeat, THREE.SRGBColorSpace),
    roughnessMap: texture(roughMap, size, repeat, THREE.NoColorSpace),
    bumpMap: texture(heightMap, size, repeat, THREE.NoColorSpace),
    bumpScale: scale,
    roughness: 1, // Roughness is encoded in the map.
    metalness,
    color: 0xffffff,
  });
}

/**
 * Seeded world-space dust. Analytic motion is independent of playback order.
 * The effect should live in a lit volume away from the focal silhouette.
 */
export function createAirborneDust({ count = 160, min = [-2, 0.6, -2], max = [2, 4, 2],
  seed = 1, color = 0xffe3b0, opacity = 0.24, size = 0.016 } = {}) {
  if (!Number.isInteger(count) || count < 1 || count > 2048) {
    throw new RangeError("Dust particle count must be between 1 and 2048");
  }
  const geometry = new THREE.BufferGeometry();
  const positions = new Float32Array(count * 3);
  const origins = new Float32Array(positions.length);
  const phases = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    for (let axis = 0; axis < 3; axis++) {
      origins[i * 3 + axis] = THREE.MathUtils.lerp(min[axis], max[axis], hash(i, axis, seed));
    }
    phases[i] = hash(i, 7, seed) * Math.PI * 2;
  }
  const attribute = new THREE.BufferAttribute(positions, 3);
  attribute.setUsage(THREE.DynamicDrawUsage);
  geometry.setAttribute("position", attribute);
  const material = new THREE.ShaderMaterial({
    uniforms: { tint: { value: new THREE.Color(color) }, opacity: { value: opacity }, pointScale: { value: size * 540 } },
    vertexShader: [
      "uniform float pointScale;",
      "void main() {",
      "  vec4 mv = modelViewMatrix * vec4(position, 1.0);",
      "  gl_Position = projectionMatrix * mv;",
      "  gl_PointSize = clamp(pointScale / max(0.4, -mv.z), 1.0, 7.0);",
      "}",
    ].join("\n"),
    fragmentShader: [
      "uniform vec3 tint; uniform float opacity;",
      "void main() {",
      "  float falloff = 1.0 - smoothstep(0.08, 0.5, length(gl_PointCoord - 0.5));",
      "  gl_FragColor = vec4(tint, opacity * falloff);",
      "}",
    ].join("\n"),
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const object = new THREE.Points(geometry, material);
  object.frustumCulled = false;
  function seek(t) {
    for (let i = 0; i < count; i++) {
      const j = i * 3;
      const phase = phases[i];
      positions[j] = origins[j] + 0.17 * Math.sin(t * 0.33 + phase);
      positions[j + 1] = origins[j + 1] + 0.11 * Math.sin(t * 0.25 + phase);
      positions[j + 2] = origins[j + 2] + 0.09 * Math.cos(t * 0.31 + phase);
    }
    attribute.needsUpdate = true;
  }
  seek(0);
  return { object, seek };
}
