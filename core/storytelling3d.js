/**
 * Deterministic Three.js + Custom GLSL 3D Storytelling Modules (lidar, earth, teardown)
 * with real 2K NASA Blue Marble Earth textures, BokehPass rack-focus DoF, and analytical lens motion.
 * Uses local three@0.187.0 pins only (zero CDN/esm.sh, zero Math.random(), zero Date.now()).
 */
import * as THREE from "./vendor/three/build/three.module.js";
import { RoomEnvironment } from "./vendor/three/examples/jsm/environments/RoomEnvironment.js";
import { EffectComposer } from "./vendor/three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "./vendor/three/examples/jsm/postprocessing/RenderPass.js";
import { BokehPass } from "./vendor/three/examples/jsm/postprocessing/BokehPass.js";
import { OutputPass } from "./vendor/three/examples/jsm/postprocessing/OutputPass.js";
import { animatedLens } from "./cinemaPhysics.js";

function makeRng(seed = 424242) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function clamp(v, lo = 0, hi = 1) {
  return Math.max(lo, Math.min(hi, v));
}

function smoothstep(edge0, edge1, x) {
  const u = clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0, 1);
  return u * u * (3 - 2 * u);
}

function hash2(ix, iz) {
  let n = Math.imul(ix, 374761393) + Math.imul(iz, 668265263);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177) >>> 0;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

function latLonToDir(latDeg, lonDeg) {
  const phi = ((lonDeg + 180) / 360) * Math.PI * 2;
  const theta = ((90 - latDeg) / 180) * Math.PI;
  return new THREE.Vector3(
    -Math.cos(phi) * Math.sin(theta),
    Math.cos(theta),
    Math.sin(phi) * Math.sin(theta)
  ).normalize();
}

// ============================================================================
// MODE A: LiDAR 144k-point Terrain & Architectural Compound + Roof Peel
// ============================================================================
function buildLidarGroup(trackGeo, trackMat) {
  const group = new THREE.Group();
  group.name = "MODE_LIDAR";

  const gridN = 380; // 144,400 points
  const count = gridN * gridN;
  const positions = new Float32Array(count * 3);
  const elevs = new Float32Array(count);
  const isRoof = new Float32Array(count);
  const seeds = new Float32Array(count);
  const rand = makeRng(918273);

  const span = 5.6;
  let idx = 0;

  for (let iz = 0; iz < gridN; iz++) {
    const vz = iz / (gridN - 1);
    const zBase = (vz - 0.5) * span;
    for (let ix = 0; ix < gridN; ix++) {
      const vx = ix / (gridN - 1);
      const xBase = (vx - 0.5) * span;
      const jitterX = (rand() - 0.5) * (span / gridN) * 0.85;
      const jitterZ = (rand() - 0.5) * (span / gridN) * 0.85;
      const x = xBase + jitterX;
      const z = zBase + jitterZ;

      const dist = Math.hypot(x, z);
      const ridge =
        0.32 * Math.sin(x * 1.15 + 0.4) * Math.cos(z * 0.95 - 0.2) +
        0.16 * Math.sin(x * 2.6 - z * 1.9);
      const terrace = Math.round((0.18 * dist + ridge) * 4.5) / 4.5;
      let y = Math.max(-0.15, terrace * 0.45);
      let roofFlag = 0.0;

      const inFootprint = Math.abs(x) < 1.15 && Math.abs(z) < 0.85;
      const onOuterWall =
        inFootprint && (Math.abs(x) > 1.03 || Math.abs(z) > 0.73);
      const onInnerVault =
        Math.abs(x) < 0.48 && Math.abs(z) < 0.36 && (Math.abs(x) > 0.38 || Math.abs(z) > 0.27);
      const onVaultCore = Math.abs(x) < 0.22 && Math.abs(z) < 0.18;

      if (inFootprint) {
        y = 0.05;
        if (onOuterWall) {
          y = 0.05 + 0.68 * (0.35 + 0.65 * rand());
        } else if (onInnerVault) {
          y = 0.05 + 0.54 * (0.3 + 0.7 * rand());
        } else if (onVaultCore) {
          y = 0.05 + 0.42 * rand() + 0.28;
        } else if (rand() < 0.28 && Math.abs(x) < 1.0 && Math.abs(z) < 0.7) {
          const roofStep = Math.abs(x) < 0.62 && Math.abs(z) < 0.44 ? 0.86 : 0.74;
          y = roofStep + (rand() - 0.5) * 0.025;
          roofFlag = 1.0;
        }
      }

      if (Math.hypot(x - 1.38, z + 0.96) < 0.065) {
        y = 0.2 + rand() * 1.15;
      }

      positions[idx * 3] = x;
      positions[idx * 3 + 1] = y;
      positions[idx * 3 + 2] = z;
      elevs[idx] = clamp((y + 0.15) / 1.15, 0, 1);
      isRoof[idx] = roofFlag;
      seeds[idx] = hash2(ix, iz);
      idx++;
    }
  }

  const geo = trackGeo(new THREE.BufferGeometry());
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("aElev", new THREE.BufferAttribute(elevs, 1));
  geo.setAttribute("aIsRoof", new THREE.BufferAttribute(isRoof, 1));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seeds, 1));

  const mat = trackMat(new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: true,
    uniforms: {
      uTime: { value: 0 },
      uProgress: { value: 0 },
      uPeel: { value: 0 },
      uChroma: { value: 0 },
      uPointScale: { value: 4.2 },
    },
    vertexShader: /* glsl */ `
      attribute float aElev;
      attribute float aIsRoof;
      attribute float aSeed;
      uniform float uTime;
      uniform float uPeel;
      uniform float uChroma;
      uniform float uPointScale;
      varying float vElev;
      varying float vPulse;
      varying float vAlpha;
      varying float vChroma;

      void main() {
        vec3 pos = position;
        float peelAmt = smoothstep(0.15, 0.85, uPeel);
        float roofWave = clamp((peelAmt * 2.4 - (pos.x + 1.15) / 2.3), 0.0, 1.0);
        float isRoofMask = step(0.5, aIsRoof);
        pos.y += isRoofMask * roofWave * (0.65 + 0.45 * aSeed);
        pos.x += isRoofMask * roofWave * (aSeed - 0.5) * 0.35;

        vAlpha = 1.0 - isRoofMask * smoothstep(0.25, 0.95, roofWave);
        float r = length(pos.xz);
        float ringR = mod(uTime * 1.45 + 0.9, 4.2);
        vPulse = exp(-pow((r - ringR) * 4.5, 2.0));
        vElev = aElev;
        vChroma = uChroma;

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        gl_Position = projectionMatrix * mvPosition;
        gl_PointSize = clamp((uPointScale + vPulse * 3.8) * (3.2 / max(0.8, -mvPosition.z)), 1.5, 9.0);
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vElev;
      varying float vPulse;
      varying float vAlpha;
      varying float vChroma;

      void main() {
        if (vAlpha < 0.04) discard;
        vec2 c = gl_PointCoord - 0.5;
        float d = length(c);
        if (d > 0.5) discard;

        vec3 lowCol = vec3(0.169, 0.357, 0.424);   // #2B5B6C Tactical Teal
        vec3 midCol = vec3(0.949, 0.910, 0.835);   // #F2E8D5 Archive Cream
        vec3 highCol = vec3(0.851, 0.220, 0.161);  // #D93829 Stamp Crimson

        vec3 col = vElev < 0.52
          ? mix(lowCol, midCol, vElev / 0.52)
          : mix(midCol, highCol, (vElev - 0.52) / 0.48);

        col = mix(col, vec3(0.98, 0.94, 0.86), vPulse * 0.72);
        if (vChroma > 0.0005) {
          col.r += clamp(c.x * vChroma * 90.0, 0.0, 0.35);
          col.b += clamp(-c.x * vChroma * 90.0, 0.0, 0.35);
        }
        float soft = smoothstep(0.5, 0.22, d);
        gl_FragColor = vec4(col, vAlpha * soft);
      }
    `,
  }));

  const points = new THREE.Points(geo, mat);
  group.add(points);

  function update(timeSec, progress01, chroma) {
    mat.uniforms.uTime.value = timeSec;
    mat.uniforms.uProgress.value = progress01;
    mat.uniforms.uPeel.value = smoothstep(0.12, 0.88, progress01);
    mat.uniforms.uChroma.value = chroma;
    group.rotation.y = -0.35 + timeSec * 0.18;
  }

  return { group, count, update };
}

// ============================================================================
// MODE B: 2K NASA Blue Marble Earth + Ocean Glint + Sleek Beacon + Radar
// ============================================================================
function buildEarthGroup(trackGeo, trackMat, earthColorTex, earthMaskTex, opts = {}) {
  const group = new THREE.Group();
  group.name = "MODE_EARTH";

  const radius = 1.16;
  const targetCoords = opts.earthTarget ?? [40.71, -74.01]; // Default: NYC / US East Coast
  const originCoords = opts.earthOrigin ?? [37.77, -122.42]; // Default: San Francisco
  const targetDir = latLonToDir(targetCoords[0], targetCoords[1]);
  const originDir = latLonToDir(originCoords[0], originCoords[1]);
  const autoBaseRotY = opts.earthTarget
    ? -Math.atan2(targetDir.x, targetDir.z) - 0.14
    : -0.35;

  const sphereGeo = trackGeo(new THREE.SphereGeometry(radius, 72, 48));
  const earthMat = trackMat(new THREE.ShaderMaterial({
    uniforms: {
      uColorMap: { value: earthColorTex },
      uSpecMask: { value: earthMaskTex },
      uTime: { value: 0 },
      uProgress: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.72, 0.44, 0.54).normalize() },
      uTargetDir: { value: targetDir.clone() },
      uChroma: { value: 0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormalWorld;
      varying vec3 vLocalDir;
      varying vec3 vViewDir;
      void main() {
        vUv = uv;
        vLocalDir = normalize(position);
        vec4 worldPos = modelMatrix * vec4(position, 1.0);
        vNormalWorld = normalize(mat3(modelMatrix) * normal);
        vViewDir = normalize(cameraPosition - worldPos.xyz);
        gl_Position = projectionMatrix * viewMatrix * worldPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uColorMap;
      uniform sampler2D uSpecMask;
      uniform float uTime;
      uniform float uProgress;
      uniform vec3 uSunDir;
      uniform vec3 uTargetDir;
      uniform float uChroma;
      varying vec2 vUv;
      varying vec3 vNormalWorld;
      varying vec3 vLocalDir;
      varying vec3 vViewDir;

      void main() {
        vec3 albedo = texture2D(uColorMap, vUv).rgb;
        float oceanMask = texture2D(uSpecMask, vUv).r;

        // Subtle editorial dark-study color grading on Blue Marble
        vec3 oceanTint = mix(albedo, vec3(0.06, 0.14, 0.21), 0.28);
        vec3 landTint = mix(albedo, albedo * vec3(1.06, 1.01, 0.92), 0.35);
        vec3 base = mix(landTint, oceanTint, oceanMask);

        vec3 N = normalize(vNormalWorld);
        vec3 V = normalize(vViewDir);
        vec3 L = normalize(uSunDir);
        vec3 H = normalize(L + V);

        // GLSL day/night terminator + twilight scatter
        float ndotl = dot(N, L);
        float day = smoothstep(-0.16, 0.22, ndotl);
        float terminator = exp(-pow(ndotl * 6.0, 2.0));
        vec3 lit = base * (0.14 + 0.98 * day) + vec3(0.82, 0.45, 0.18) * terminator * 0.28;

        // Subtle specular ocean glint masked to oceans only
        float spec = pow(max(dot(N, H), 0.0), 46.0) * oceanMask * day;
        lit += vec3(0.95, 0.88, 0.76) * spec * 0.58;

        // Atmospheric Fresnel rim
        float fresnel = pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 3.1);
        lit += vec3(0.20, 0.56, 0.72) * fresnel * 0.78;

        // Subtle crimson ground pulse glow at target coordinate
        float ang = acos(clamp(dot(normalize(vLocalDir), normalize(uTargetDir)), -1.0, 1.0));
        float targetGlow = exp(-pow(ang * 24.0, 2.0));
        lit += vec3(0.851, 0.220, 0.161) * targetGlow * 0.75;

        if (uChroma > 0.0005) {
          lit.r += fresnel * uChroma * 24.0;
          lit.b += (1.0 - fresnel) * uChroma * 14.0;
        }
        gl_FragColor = vec4(lit, 1.0);
      }
    `,
  }));

  const sphere = new THREE.Mesh(sphereGeo, earthMat);
  group.add(sphere);

  // Crisp 15-deg lat/lon graticule wireframe
  const gratVerts = [];
  const rGrat = radius * 1.005;
  for (let lat = -75; lat <= 75; lat += 15) {
    const phi = (lat * Math.PI) / 180;
    const y = rGrat * Math.sin(phi);
    const rr = rGrat * Math.cos(phi);
    for (let i = 0; i < 72; i++) {
      const a0 = (i / 72) * Math.PI * 2;
      const a1 = ((i + 1) / 72) * Math.PI * 2;
      gratVerts.push(rr * Math.cos(a0), y, rr * Math.sin(a0), rr * Math.cos(a1), y, rr * Math.sin(a1));
    }
  }
  for (let lon = 0; lon < 180; lon += 15) {
    const theta = (lon * Math.PI) / 180;
    const cx = Math.cos(theta);
    const sz = Math.sin(theta);
    for (let i = 0; i < 72; i++) {
      const a0 = (i / 72) * Math.PI * 2;
      const a1 = ((i + 1) / 72) * Math.PI * 2;
      gratVerts.push(
        rGrat * Math.cos(a0) * cx, rGrat * Math.sin(a0), rGrat * Math.cos(a0) * sz,
        rGrat * Math.cos(a1) * cx, rGrat * Math.sin(a1), rGrat * Math.cos(a1) * sz
      );
    }
  }
  const gratGeo = trackGeo(new THREE.BufferGeometry());
  gratGeo.setAttribute("position", new THREE.Float32BufferAttribute(gratVerts, 3));
  const gratMat = trackMat(new THREE.LineBasicMaterial({
    color: 0x3b7b8f,
    transparent: true,
    opacity: 0.34,
  }));
  group.add(new THREE.LineSegments(gratGeo, gratMat));

  // Zoom spline ballistic arc from originDir (SF) to targetDir (NYC)
  const midDir = originDir.clone().add(targetDir).normalize().multiplyScalar(radius * 1.24);
  const spline = new THREE.CatmullRomCurve3([
    originDir.clone().multiplyScalar(radius * 1.006),
    midDir,
    targetDir.clone().multiplyScalar(radius * 1.008),
  ]);
  const splineGeo = trackGeo(new THREE.TubeGeometry(spline, 48, 0.009, 8, false));
  const splineMat = trackMat(new THREE.MeshStandardMaterial({
    color: 0xc89d4c,
    emissive: 0xc89d4c,
    emissiveIntensity: 1.05,
    roughness: 0.22,
    metalness: 0.8,
  }));
  group.add(new THREE.Mesh(splineGeo, splineMat));

  // Sleek Glowing Crimson Ground Beacon + Altitude Telemetry Pin + Expanding Radar Rings
  const beaconGroup = new THREE.Group();
  beaconGroup.position.copy(targetDir).multiplyScalar(radius + 0.004);
  beaconGroup.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), targetDir);

  const groundDisc = new THREE.Mesh(
    trackGeo(new THREE.CircleGeometry(0.026, 28)),
    trackMat(new THREE.MeshBasicMaterial({ color: 0xd93829, side: THREE.DoubleSide }))
  );
  groundDisc.rotation.x = -Math.PI / 2;
  beaconGroup.add(groundDisc);

  const corePip = new THREE.Mesh(
    trackGeo(new THREE.SphereGeometry(0.014, 16, 12)),
    trackMat(new THREE.MeshStandardMaterial({
      color: 0xff5a45,
      emissive: 0xd93829,
      emissiveIntensity: 2.2,
      roughness: 0.2,
    }))
  );
  corePip.position.y = 0.01;
  beaconGroup.add(corePip);

  // Slender altitude telemetry pin + diamond apex cap
  const pinH = 0.22;
  const pinStem = new THREE.Mesh(
    trackGeo(new THREE.CylinderGeometry(0.0025, 0.0045, pinH, 12)),
    trackMat(new THREE.MeshStandardMaterial({
      color: 0xf2e8d5,
      emissive: 0xc89d4c,
      emissiveIntensity: 0.4,
      metalness: 0.85,
      roughness: 0.22,
    }))
  );
  pinStem.position.y = pinH * 0.5;
  beaconGroup.add(pinStem);

  const pinApex = new THREE.Mesh(
    trackGeo(new THREE.OctahedronGeometry(0.019, 0)),
    trackMat(new THREE.MeshStandardMaterial({
      color: 0xd93829,
      emissive: 0xd93829,
      emissiveIntensity: 1.8,
      roughness: 0.2,
    }))
  );
  pinApex.position.y = pinH + 0.014;
  beaconGroup.add(pinApex);

  // Two expanding radar pulse rings tangent to surface
  const radarRings = [];
  for (let rIdx = 0; rIdx < 2; rIdx++) {
    const rMat = trackMat(new THREE.MeshBasicMaterial({
      color: 0xd93829,
      transparent: true,
      opacity: 0.85,
      side: THREE.DoubleSide,
      depthWrite: false,
    }));
    const rMesh = new THREE.Mesh(trackGeo(new THREE.RingGeometry(0.048, 0.056, 48)), rMat);
    rMesh.rotation.x = -Math.PI / 2;
    rMesh.position.y = 0.006 + rIdx * 0.002;
    beaconGroup.add(rMesh);
    radarRings.push({ mesh: rMesh, mat: rMat, phase: rIdx * 0.5 });
  }

  group.add(beaconGroup);

  const _beaconWorld = new THREE.Vector3();

  function update(timeSec, progress01, chroma) {
    earthMat.uniforms.uTime.value = timeSec;
    earthMat.uniforms.uProgress.value = progress01;
    earthMat.uniforms.uChroma.value = chroma;

    // Orient target coordinate cleanly toward camera as it locks in
    group.rotation.y = autoBaseRotY + progress01 * 0.22;
    group.rotation.x = 0.36 - progress01 * 0.14;
    pinApex.rotation.y = timeSec * 2.1;

    for (const rr of radarRings) {
      const u = (timeSec * 0.85 + rr.phase) % 1.0;
      const s = 0.45 + u * 2.6;
      rr.mesh.scale.setScalar(s);
      rr.mat.opacity = (1.0 - u) * 0.88;
    }

    group.updateMatrixWorld(true);
    pinApex.getWorldPosition(_beaconWorld);
    return _beaconWorld;
  }

  return { group, update };
}

// ============================================================================
// MODE C: Multi-Part Dissection Teardown (Blueprint Wireframe -> PBR Scanline)
// ============================================================================
function makeBlueprintWipeMaterial(params, wipeUniform, trackMat) {
  const mat = trackMat(new THREE.MeshStandardMaterial(params));
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWipeY = wipeUniform;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vTeardownWorldPos;")
      .replace(
        "#include <project_vertex>",
        "#include <project_vertex>\nvTeardownWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;"
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        "#include <common>\nuniform float uWipeY;\nvarying vec3 vTeardownWorldPos;"
      )
      .replace(
        "#include <dithering_fragment>",
        /* glsl */ `
        #include <dithering_fragment>
        float isSolid = smoothstep(uWipeY + 0.04, uWipeY - 0.04, vTeardownWorldPos.y);
        float scanLine = exp(-pow((vTeardownWorldPos.y - uWipeY) * 28.0, 2.0));
        vec3 grid = abs(fract(vTeardownWorldPos * 12.0 - 0.5) - 0.5) / max(vec3(0.001), fwidth(vTeardownWorldPos * 12.0));
        float lineFactor = 1.0 - clamp(min(min(grid.x, grid.y), grid.z), 0.0, 1.0);
        vec3 bpCol = mix(vec3(0.05, 0.09, 0.13), vec3(0.24, 0.72, 0.84), lineFactor * 0.92 + 0.14);
        gl_FragColor.rgb = mix(bpCol, gl_FragColor.rgb, isSolid) + vec3(0.851, 0.220, 0.161) * scanLine * 0.95;
        `
      );
  };
  return mat;
}

function buildTeardownGroup(trackGeo, trackMat) {
  const group = new THREE.Group();
  group.name = "MODE_TEARDOWN";

  const wipeUniform = { value: -0.9 };

  const matSlate = makeBlueprintWipeMaterial({ color: 0x1a1d21, roughness: 0.42, metalness: 0.55 }, wipeUniform, trackMat);
  const matBrass = makeBlueprintWipeMaterial({ color: 0xc89d4c, roughness: 0.24, metalness: 0.92 }, wipeUniform, trackMat);
  const matCream = makeBlueprintWipeMaterial({ color: 0xf2e8d5, roughness: 0.45, metalness: 0.08 }, wipeUniform, trackMat);
  const matCrimson = makeBlueprintWipeMaterial({ color: 0xd93829, roughness: 0.32, metalness: 0.25 }, wipeUniform, trackMat);
  const matTeal = makeBlueprintWipeMaterial({ color: 0x2b5b6c, roughness: 0.28, metalness: 0.45 }, wipeUniform, trackMat);

  const parts = [];
  let coreMesh = null;

  function addPart(geo, mat, basePos, explodeVec, isCore = false) {
    const mesh = new THREE.Mesh(trackGeo(geo), mat);
    mesh.position.set(basePos[0], basePos[1], basePos[2]);
    group.add(mesh);
    parts.push({
      mesh,
      base: new THREE.Vector3(...basePos),
      delta: new THREE.Vector3(...explodeVec),
    });
    if (isCore) coreMesh = mesh;
  }

  addPart(new THREE.BoxGeometry(0.92, 0.10, 0.68), matSlate, [0, -0.24, 0], [0, -0.42, 0]);
  addPart(new THREE.BoxGeometry(0.82, 0.05, 0.58), matBrass, [0, -0.14, 0], [0, -0.18, 0.12]);
  addPart(new THREE.CylinderGeometry(0.11, 0.11, 0.26, 24), matCream, [-0.24, 0.04, -0.12], [-0.38, 0.14, -0.18]);
  addPart(new THREE.CylinderGeometry(0.11, 0.11, 0.26, 24), matCream, [0.24, 0.04, -0.12], [0.38, 0.14, -0.18]);
  addPart(new THREE.CylinderGeometry(0.15, 0.15, 0.22, 8), matCrimson, [0, 0.03, 0.08], [0, 0.16, 0.32], true);
  addPart(new THREE.BoxGeometry(0.32, 0.16, 0.22), matTeal, [0, 0.16, -0.02], [-0.28, 0.34, 0]);
  addPart(new THREE.BoxGeometry(0.84, 0.04, 0.60), matBrass, [0, 0.26, 0], [0, 0.48, -0.12]);
  addPart(new THREE.BoxGeometry(0.90, 0.08, 0.66), matCream, [0, 0.35, 0], [0, 0.72, 0]);

  const axisGeo = trackGeo(new THREE.BufferGeometry());
  const axisPos = new Float32Array([
    0, -0.75, 0, 0, 1.15, 0,
    -0.65, 0.15, -0.3, 0.65, 0.15, -0.3,
    0, 0.15, -0.45, 0, 0.15, 0.55,
  ]);
  axisGeo.setAttribute("position", new THREE.BufferAttribute(axisPos, 3));
  const axisMat = trackMat(new THREE.LineBasicMaterial({ color: 0xc89d4c, transparent: true, opacity: 0.45 }));
  group.add(new THREE.LineSegments(axisGeo, axisMat));

  const _coreWorld = new THREE.Vector3();

  function update(timeSec, progress01) {
    const p = clamp(progress01, 0, 1);
    const spring = p <= 0 ? 0 : 1 - Math.exp(-5.5 * p) * Math.cos(Math.PI * 1.4 * p);
    for (const part of parts) {
      part.mesh.position.copy(part.base).addScaledVector(part.delta, spring);
    }
    wipeUniform.value = -0.85 + 2.1 * smoothstep(0.08, 0.92, p);
    group.rotation.y = -0.48 + timeSec * 0.22;
    group.rotation.x = 0.26;
    group.updateMatrixWorld(true);
    if (coreMesh) coreMesh.getWorldPosition(_coreWorld);
    return _coreWorld;
  }

  return { group, update };
}

// ============================================================================
// PUBLIC STAGE FACTORY (with 2K Earth Textures + BokehPass Rack-Focus DoF)
// ============================================================================
export function createStorytellingStage(containerEl, opts = {}) {
  const width = opts.width ?? 1080;
  const height = opts.height ?? 1920;

  const canvas = opts.canvas || containerEl.ownerDocument.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  if (!canvas.parentElement && containerEl) {
    Object.assign(canvas.style, {
      position: "absolute",
      inset: "0",
      width: "100%",
      height: "100%",
      display: "block",
    });
    containerEl.appendChild(canvas);
  }

  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: false,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = opts.exposure ?? 1.15;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(opts.bgColor ?? 0x0b0b0c);

  const camera = new THREE.PerspectiveCamera(opts.fov ?? 38, width / height, 0.25, 24);
  camera.position.set(0, 1.35, 4.25);
  camera.lookAt(0, 0.1, 0);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  let envTarget;
  try {
    envTarget = pmrem.fromScene(room, 0.04);
  } finally {
    room.dispose();
  }
  scene.environment = envTarget.texture;
  scene.environmentIntensity = 0.55;

  const keyLight = new THREE.DirectionalLight(0xfff1dc, 2.6);
  keyLight.position.set(3.2, 4.5, 2.8);
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight(0x4ea6c8, 1.8);
  rimLight.position.set(-3.4, 2.2, -2.6);
  scene.add(rimLight);

  const geometries = new Set();
  const materials = new Set();
  const textures = new Set();
  const trackGeo = (g) => { geometries.add(g); return g; };
  const trackMat = (m) => { materials.add(m); return m; };
  const trackTex = (t) => { textures.add(t); return t; };

  // Seed placeholder 1x1 textures synchronously, then swap in 2K NASA Blue Marble offline
  const placeholderColor = trackTex(new THREE.DataTexture(new Uint8Array([18, 36, 54, 255]), 1, 1));
  placeholderColor.needsUpdate = true;
  const placeholderMask = trackTex(new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1));
  placeholderMask.needsUpdate = true;

  const lidar = buildLidarGroup(trackGeo, trackMat);
  const earth = buildEarthGroup(trackGeo, trackMat, placeholderColor, placeholderMask, opts);
  const teardown = buildTeardownGroup(trackGeo, trackMat);

  scene.add(lidar.group, earth.group, teardown.group);

  // Composer pipeline: RenderPass -> BokehPass (DoF BEFORE OutputPass) -> OutputPass
  const composerTarget = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.HalfFloatType,
  });
  const composer = new EffectComposer(renderer, composerTarget);
  composer.setSize(width, height);
  const renderPass = new RenderPass(scene, camera);
  const bokehPass = new BokehPass(scene, camera, {
    focus: opts.dof?.focus ?? 2.6,
    aperture: opts.dof?.aperture ?? 0.008,
    maxblur: opts.dof?.maxblur ?? 0.012,
  });
  bokehPass.enabled = Boolean(opts.dof?.enabled);
  const outputPass = new OutputPass();
  composer.addPass(renderPass);
  composer.addPass(bokehPass);
  composer.addPass(outputPass);

  // Load cached 2K Earth textures offline
  const loader = new THREE.TextureLoader();
  const colorUrl = opts.earthColorUrl ?? "assets/textures/earth_2k.jpg";
  const maskUrl = opts.earthMaskUrl ?? "assets/textures/earth_mask_2k.png";
  const ready = Promise.all([
    loader.loadAsync(colorUrl),
    loader.loadAsync(maskUrl),
  ]).then(([colorTex, maskTex]) => {
    colorTex.colorSpace = THREE.SRGBColorSpace;
    colorTex.wrapS = THREE.RepeatWrapping;
    colorTex.wrapT = THREE.ClampToEdgeWrapping;
    colorTex.anisotropy = 4;
    maskTex.colorSpace = THREE.NoColorSpace;
    maskTex.wrapS = THREE.RepeatWrapping;
    maskTex.wrapT = THREE.ClampToEdgeWrapping;
    trackTex(colorTex);
    trackTex(maskTex);

    const earthMesh = earth.group.children[0];
    earthMesh.material.uniforms.uColorMap.value = colorTex;
    earthMesh.material.uniforms.uSpecMask.value = maskTex;
    earthMesh.material.needsUpdate = true;
  });

  let disposed = false;

  function renderAt(timeSec, state = {}) {
    if (disposed) return;
    const mode = state.mode ?? "lidar";
    const progress01 = clamp(state.progress01 ?? 0, 0, 1);
    const chroma = state.chroma ?? 0;

    lidar.group.visible = mode === "lidar";
    earth.group.visible = mode === "earth";
    teardown.group.visible = mode === "teardown";

    let focusTargetPos = null;
    if (mode === "lidar") {
      camera.position.set(
        Math.sin(timeSec * 0.25) * 0.45,
        1.78 - 0.35 * progress01,
        3.95 - 0.65 * progress01
      );
      camera.lookAt(0, 0.24, 0);
      lidar.update(timeSec, progress01, chroma);
    } else if (mode === "earth") {
      const zDist = 3.75 - 1.15 * smoothstep(0.05, 0.92, progress01);
      camera.position.set(0.14 * progress01, 0.36 * progress01, zDist);
      camera.lookAt(0.08 * progress01, 0.14 * progress01, 0);
      focusTargetPos = earth.update(timeSec, progress01, chroma);
    } else {
      camera.position.set(0.2, 0.55 + 0.15 * progress01, 3.05 - 0.42 * progress01);
      camera.lookAt(0, 0.08, 0);
      focusTargetPos = teardown.update(timeSec, progress01);
    }

    if (Array.isArray(state.lensKeyframes)) {
      animatedLens(camera, timeSec, state.lensKeyframes, state.lensOpts ?? {});
    }
    camera.updateMatrixWorld(true);

    // Toggleable BokehPass optical rack-focus DoF BEFORE OutputPass
    const dof = state.dof ?? opts.dof;
    const useDof = Boolean(dof?.enabled);
    bokehPass.enabled = useDof;
    if (useDof) {
      const autoFocus = focusTargetPos ? camera.position.distanceTo(focusTargetPos) : 2.6;
      bokehPass.uniforms.focus.value = dof.focus ?? autoFocus;
      bokehPass.uniforms.aperture.value = dof.aperture ?? 0.008;
      bokehPass.uniforms.maxblur.value = dof.maxblur ?? 0.012;
      bokehPass.uniforms.aspect.value = camera.aspect;
    }

    composer.render();
  }

  function getMemoryInfo() {
    return {
      geometries: renderer.info.memory.geometries,
      textures: renderer.info.memory.textures,
    };
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    scene.environment = null;
    bokehPass.dispose();
    renderPass.dispose();
    outputPass.dispose();
    composer.dispose();
    for (const g of geometries) g.dispose();
    for (const m of materials) m.dispose();
    for (const t of textures) t.dispose();
    geometries.clear();
    materials.clear();
    textures.clear();
    if (envTarget) envTarget.dispose();
    pmrem.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
  }

  return {
    canvas,
    renderer,
    scene,
    camera,
    composer,
    bokehPass,
    pointCount: lidar.count,
    ready,
    renderAt,
    getMemoryInfo,
    dispose,
  };
}
