import * as THREE from "https://esm.sh/three@0.172.0";
import { RoomEnvironment } from "https://esm.sh/three@0.172.0/examples/jsm/environments/RoomEnvironment.js";
import { EffectComposer } from "https://esm.sh/three@0.172.0/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "https://esm.sh/three@0.172.0/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "https://esm.sh/three@0.172.0/examples/jsm/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "https://esm.sh/three@0.172.0/examples/jsm/postprocessing/ShaderPass.js";
import { OutputPass } from "https://esm.sh/three@0.172.0/examples/jsm/postprocessing/OutputPass.js";

function createMicroGrainTexture(size = 128) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext("2d");
  const pixels = ctx.createImageData(size, size);
  let seed = 1;
  for (let i = 0; i < pixels.data.length; i += 4) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    const value = seed >>> 24;
    pixels.data[i] = value;
    pixels.data[i + 1] = value;
    pixels.data[i + 2] = value;
    pixels.data[i + 3] = 255;
  }
  ctx.putImageData(pixels, 0, 0);

  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.set(3, 3);
  return texture;
}

export const MICRO_GRAIN = createMicroGrainTexture();

/**
 * Strictly opaque PBR material presets for deterministic headless WebGL capture.
 */
export const MATERIALS = Object.freeze({
  obsidianMetal: new THREE.MeshPhysicalMaterial({
    color: 0x111622,
    metalness: 0.86,
    roughness: 0.24,
    clearcoat: 0.45,
    clearcoatRoughness: 0.18,
    transparent: false,
    opacity: 1.0,
  }),
  brushedBrass: new THREE.MeshPhysicalMaterial({
    color: 0xd4a243,
    metalness: 0.90,
    roughness: 0.26,
    bumpMap: MICRO_GRAIN,
    bumpScale: 0.008,
    clearcoat: 0.25,
    clearcoatRoughness: 0.22,
    transparent: false,
    opacity: 1.0,
  }),
  matteSlate: new THREE.MeshStandardMaterial({
    color: 0x181e29,
    metalness: 0.16,
    roughness: 0.78,
    bumpMap: MICRO_GRAIN,
    bumpScale: 0.008,
    transparent: false,
    opacity: 1.0,
  }),
  warmIvory: new THREE.MeshPhysicalMaterial({
    color: 0xf1e9d8,
    metalness: 0.06,
    roughness: 0.52,
    bumpMap: MICRO_GRAIN,
    bumpScale: 0.008,
    clearcoat: 0.15,
    clearcoatRoughness: 0.35,
    transparent: false,
    opacity: 1.0,
  }),
  signalCrimson: new THREE.MeshPhysicalMaterial({
    color: 0xd93829,
    metalness: 0.28,
    roughness: 0.30,
    bumpMap: MICRO_GRAIN,
    bumpScale: 0.008,
    emissive: 0x6b1008,
    emissiveIntensity: 0.45,
    clearcoat: 0.40,
    clearcoatRoughness: 0.16,
    transparent: false,
    opacity: 1.0,
  }),
});

export function createContactShadow(w, d, opacity = 0.55) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext("2d");
  const center = canvas.width / 2;
  const gradient = ctx.createRadialGradient(center, center, 0, center, center, center);
  gradient.addColorStop(0, "rgba(0, 0, 0, 1)");
  gradient.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  const geometry = new THREE.PlaneGeometry(w * 1.45, d * 1.45);
  const material = new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(canvas),
    transparent: true,
    opacity,
    depthWrite: false,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.rotation.x = -Math.PI / 2;
  mesh.userData.allowContactShadow = true;
  return mesh;
}

/**
 * Create a centered beveled rectangular block geometry with exact outer dimensions (w, h, d).
 */
export function createBeveledBlock(w, h, d, bevel = 0.04, segments = 3) {
  const b = Math.max(0.002, Math.min(bevel, w * 0.24, h * 0.24, d * 0.24));
  const innerW = Math.max(0.002, w - 2 * b);
  const innerD = Math.max(0.002, d - 2 * b);
  const innerH = Math.max(0.002, h - 2 * b);

  const shape = new THREE.Shape();
  const hx = innerW * 0.5;
  const hz = innerD * 0.5;
  shape.moveTo(-hx, -hz);
  shape.lineTo(hx, -hz);
  shape.lineTo(hx, hz);
  shape.lineTo(-hx, hz);
  shape.closePath();

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: innerH,
    bevelEnabled: true,
    bevelThickness: b,
    bevelSize: b,
    bevelSegments: segments,
    curveSegments: Math.max(2, segments * 2),
  });
  geo.rotateX(-Math.PI / 2);
  geo.center();
  geo.computeVertexNormals();
  return geo;
}

/**
 * Enforce strictly opaque PBR materials across an object hierarchy (bans WebGL transmission/alpha glass).
 */
export function enforceOpaqueMaterials(root) {
  if (!root || typeof root.traverse !== "function") return 0;
  let fixed = 0;
  root.traverse((obj) => {
    if (obj.userData?.allowContactShadow) return;
    if (!obj.isMesh || !obj.material) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if ("transmission" in mat && mat.transmission > 0) {
        mat.transmission = 0;
        fixed++;
      }
      if (mat.transparent || mat.opacity < 1.0) {
        mat.transparent = false;
        mat.opacity = 1.0;
        fixed++;
      }
    }
  });
  return fixed;
}

/**
 * Configure ACES Filmic tone mapping, RoomEnvironment IBL, FogExp2, and motivated 3-point studio lighting.
 */
export function setupStudioLighting(scene, renderer, options = {}) {
  const bgHex = options.bgColor ?? 0x090c12;
  const shadowMapSize = options.shadowMapSize ?? 2048;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = options.exposure ?? 1.15;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  scene.background = new THREE.Color(bgHex);
  scene.fog = new THREE.FogExp2(bgHex, options.fogDensity ?? 0.048);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  if ("environmentIntensity" in scene) {
    scene.environmentIntensity = options.envIntensity ?? 0.42;
  }

  // Warm key light casting crisp soft shadows
  const keyLight = new THREE.DirectionalLight(0xfff0dd, options.keyIntensity ?? 2.9);
  keyLight.position.set(3.6, 2.2, 2.4);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(shadowMapSize, shadowMapSize);
  keyLight.shadow.bias = -0.0005;
  keyLight.shadow.normalBias = 0.015;
  keyLight.shadow.camera.near = 0.5;
  keyLight.shadow.camera.far = 16;
  keyLight.shadow.camera.left = -3.2;
  keyLight.shadow.camera.right = 3.2;
  keyLight.shadow.camera.top = 3.2;
  keyLight.shadow.camera.bottom = -3.2;
  scene.add(keyLight);

  // Cool silhouette rim light behind the hero
  const rimLight = new THREE.DirectionalLight(0x74c0ff, options.rimIntensity ?? 2.2);
  rimLight.position.set(-2.6, 2.6, -3.4);
  scene.add(rimLight);

  // Low studio ambient hemisphere fill
  const fillLight = new THREE.HemisphereLight(0xc8d8ec, 0x0a0d14, options.fillIntensity ?? 0.22);
  scene.add(fillLight);

  return { keyLight, rimLight, fillLight, pmrem, envTex };
}

const VignetteGrainShader = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0.0 },
    uVignetteOffset: { value: 1.08 },
    uVignetteDarkness: { value: 1.15 },
    uGrainAmount: { value: 0.032 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform float uVignetteOffset;
    uniform float uVignetteDarkness;
    uniform float uGrainAmount;
    varying vec2 vUv;

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    void main() {
      vec4 col = texture2D(tDiffuse, vUv);

      // Soft radial cinema vignette
      vec2 uv = (vUv - vec2(0.5)) * vec2(uVignetteOffset);
      float vig = smoothstep(0.92, 0.22, dot(uv, uv) * uVignetteDarkness);
      col.rgb *= mix(0.62, 1.0, vig);

      // Stepped 12 Hz deterministic film grain
      float steppedTime = floor(uTime * 12.0) / 12.0;
      float n = hash12(floor(gl_FragCoord.xy) + vec2(steppedTime * 137.0, steppedTime * 293.0)) - 0.5;
      col.rgb = clamp(col.rgb + n * uGrainAmount, 0.0, 1.0);

      gl_FragColor = col;
    }
  `,
};

/**
 * Build a lightweight EffectComposer with RenderPass, selective high-threshold UnrealBloomPass,
 * OutputPass (ACES + sRGB), and combined Vignette + 12 Hz deterministic Film Grain pass.
 */
export function setupPostPass(renderer, scene, camera, options = {}) {
  const size = renderer.getSize(new THREE.Vector2());
  const dpr = renderer.getPixelRatio();
  const width = Math.max(1, Math.floor(size.x * dpr));
  const height = Math.max(1, Math.floor(size.y * dpr));

  const renderTarget = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.HalfFloatType,
    samples: options.msaaSamples ?? 2,
  });

  const composer = new EffectComposer(renderer, renderTarget);
  const renderPass = new RenderPass(scene, camera);
  composer.addPass(renderPass);

  let bloomPass = null;
  if (options.bloomEnabled !== false) {
    bloomPass = new UnrealBloomPass(
      new THREE.Vector2(width, height),
      options.bloomStrength ?? 0.25,
      options.bloomRadius ?? 0.3,
      options.bloomThreshold ?? 0.85
    );
    composer.addPass(bloomPass);
  }

  const outputPass = new OutputPass();
  composer.addPass(outputPass);

  const vignetteGrainPass = new ShaderPass(VignetteGrainShader);
  vignetteGrainPass.uniforms.uGrainAmount.value = options.grainAmount ?? 0.032;
  vignetteGrainPass.uniforms.uVignetteDarkness.value = options.vignetteDarkness ?? 1.15;
  composer.addPass(vignetteGrainPass);

  function render(t = 0) {
    vignetteGrainPass.uniforms.uTime.value = Math.floor(Math.max(0, t) * 12.0) / 12.0;
    composer.render();
  }

  function resize(w, h) {
    renderer.setSize(w, h, false);
    composer.setPixelRatio(renderer.getPixelRatio());
    composer.setSize(w, h);
    if (bloomPass) bloomPass.resolution.set(w, h);
  }

  return { composer, renderPass, bloomPass, outputPass, vignetteGrainPass, render, resize };
}
