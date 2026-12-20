/**
 * Deterministic, frame-indexed analytical cinema physics & optical lens helpers.
 * Zero stateful integration drift when seeking forwards/backwards in HyperFrames.
 */

const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));

function smoothstep(edge0, edge1, x) {
  const u = clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0, 1);
  return u * u * (3 - 2 * u);
}

/**
 * Closed-form damped harmonic oscillator solving m*x'' + c*x' + k*(x - to) = 0
 * with x(0) = from, x'(0) = 0 at t = startTime.
 */
export function springEval(t, {
  stiffness = 240,
  damping = 18,
  mass = 1,
  from = 0,
  to = 1,
  startTime = 0,
} = {}) {
  const dt = t - startTime;
  if (!Number.isFinite(dt) || dt <= 0) return from;

  const m = Math.max(1e-4, mass);
  const k = Math.max(1e-4, stiffness);
  const c = Math.max(0, damping);

  const omegaN = Math.sqrt(k / m);
  const zeta = c / (2 * Math.sqrt(k * m));
  const delta = from - to;

  if (zeta < 1 - 1e-4) {
    const omegaD = omegaN * Math.sqrt(1 - zeta * zeta);
    const decay = Math.exp(-zeta * omegaN * dt);
    const ratio = zeta / Math.sqrt(1 - zeta * zeta);
    return to + delta * decay * (Math.cos(omegaD * dt) + ratio * Math.sin(omegaD * dt));
  }
  if (zeta <= 1 + 1e-4) {
    const decay = Math.exp(-omegaN * dt);
    return to + delta * decay * (1 + omegaN * dt);
  }
  const gamma = omegaN * Math.sqrt(zeta * zeta - 1);
  const decay = Math.exp(-zeta * omegaN * dt);
  return to + delta * decay * (Math.cosh(gamma * dt) + ((zeta * omegaN) / gamma) * Math.sinh(gamma * dt));
}

/**
 * 2-to-4 frame physical camera/desk recoil impulse coupled with a brief uChroma spike.
 */
export function recoilEval(t, impactTime, {
  amplitude = 1.0,
  decay = 14.0,
  freq = 44.0,
  chromaPeak = 0.011,
  duration = 0.45,
} = {}) {
  const dt = t - impactTime;
  if (!Number.isFinite(dt) || dt < 0 || dt > duration) {
    return { offset: 0, y: 0, roll: 0, chroma: 0 };
  }
  const env = Math.exp(-decay * dt);
  const wave = env * Math.sin(freq * dt) * amplitude;
  // Peak chromatic split on the first 2-4 frames after impact
  const chroma = chromaPeak * Math.exp(-decay * 1.4 * dt) * Math.min(1, amplitude);
  return {
    offset: wave,
    y: -0.045 * wave,
    roll: 0.018 * wave,
    chroma,
  };
}

/**
 * Convert focal length (mm) for a 36mm vertical filmback to vertical FOV in degrees.
 */
export function focalLengthToFov(lensMm, sensorHeightMm = 36) {
  const mm = Math.max(8, lensMm);
  return (2 * Math.atan(sensorHeightMm / (2 * mm)) * 180) / Math.PI;
}

/**
 * Smooth deterministic focal-length / FOV breathing and rack-zoom transitions.
 * Calls camera.updateProjectionMatrix() when camera.fov changes.
 */
export function animatedLens(camera, t, keyframes = [], {
  sensorHeightMm = 36,
  breathAmp = 0.22,
  breathHz = 0.32,
} = {}) {
  const safeT = Math.max(0, t);
  const sorted = [...keyframes]
    .filter((k) => k && Number.isFinite(k.t))
    .sort((a, b) => a.t - b.t);

  const fovOf = (kf) => {
    if (Number.isFinite(kf.fov)) return kf.fov;
    if (Number.isFinite(kf.lens)) return focalLengthToFov(kf.lens, sensorHeightMm);
    return camera?.fov ?? 36;
  };

  let baseFov = camera?.fov ?? 36;
  if (sorted.length === 1) {
    baseFov = fovOf(sorted[0]);
  } else if (sorted.length > 1) {
    if (safeT <= sorted[0].t) {
      baseFov = fovOf(sorted[0]);
    } else if (safeT >= sorted[sorted.length - 1].t) {
      baseFov = fovOf(sorted[sorted.length - 1]);
    } else {
      for (let i = 1; i < sorted.length; i++) {
        const a = sorted[i - 1];
        const b = sorted[i];
        if (safeT <= b.t) {
          const k = smoothstep(a.t, b.t, safeT);
          baseFov = fovOf(a) + (fovOf(b) - fovOf(a)) * k;
          break;
        }
      }
    }
  }

  const breath = breathAmp * Math.sin(Math.PI * 2 * breathHz * safeT + 0.35);
  const finalFov = Math.max(10, Math.min(110, baseFov + breath));

  if (camera && Math.abs((camera.fov ?? 0) - finalFov) > 1e-4) {
    camera.fov = finalFov;
    if (typeof camera.updateProjectionMatrix === "function") {
      camera.updateProjectionMatrix();
    }
  }
  return finalFov;
}
