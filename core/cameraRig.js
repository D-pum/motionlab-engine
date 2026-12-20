import * as THREE from "./vendor/three/build/three.module.js";
import { animatedLens, recoilEval, springEval } from "./cinemaPhysics.js";

export { animatedLens, recoilEval, springEval };

export const LENS_PRESETS = Object.freeze({
  wide: 42,
  standard: 32,
  tele: 26,
});

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

function smoothstep(edge0, edge1, x) {
  const u = clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0, 1);
  return u * u * (3 - 2 * u);
}

/**
 * Optical constant-perceived-rate zoom between d0 and d1 over normalized u in [0, 1].
 */
export function logZoom(d0, d1, u) {
  const k = clamp(u, 0, 1);
  if (d0 <= 0 || d1 <= 0) return d0 + (d1 - d0) * k;
  return d0 * Math.pow(d1 / d0, k);
}

function toVec3(p) {
  return p instanceof THREE.Vector3 ? p.clone() : new THREE.Vector3(p[0], p[1], p[2]);
}

function makeCurve(points, tension = 0.5) {
  const vecs = points.map(toVec3);
  if (vecs.length === 1) vecs.push(vecs[0].clone());
  return new THREE.CatmullRomCurve3(vecs, false, "catmullrom", tension);
}

/**
 * Create a purely deterministic, time-seekable cinema camera rig for HyperFrames.
 */
export function createCameraRig(camera, config = {}) {
  const duration = Math.max(0.001, config.duration ?? 6.0);
  const startT = config.startT ?? 0.0;
  const leadSec = config.leadSec ?? 0.18;
  const handheld = clamp(config.handheld ?? 0.35, 0, 1);
  const creepAmount = config.creepAmount ?? 0.025;
  const bankMaxDeg = clamp(config.bankMaxDeg ?? 2.2, 0, 5);
  const bankRefSpeed = Math.max(0.05, config.bankRefSpeed ?? 0.65);
  const impacts = Array.isArray(config.impacts) ? config.impacts : [];
  const recoilAmpY = config.recoilAmpY ?? 0.045;
  const recoilRollRad = config.recoilRollRad ?? 0.018;

  const baseFov = config.fov ?? LENS_PRESETS[config.lens] ?? LENS_PRESETS.standard;
  const fovTrack = Array.isArray(config.lensKeyframes)
    ? config.lensKeyframes
    : (Array.isArray(config.fovTrack) ? config.fovTrack : null);
  const lensBreathAmp = config.lensBreathAmp ?? 0;
  const lensBreathHz = config.lensBreathHz ?? 0.32;

  const positionCurve =
    config.positionCurve ??
    makeCurve(config.positionPoints ?? [[0, 1.0, 3.0], [0, 1.0, 2.8]], config.tension ?? 0.5);
  const lookAtCurve =
    config.lookAtCurve ??
    makeCurve(config.lookAtPoints ?? [[0, 0.3, 0], [0, 0.3, 0]], config.tension ?? 0.5);

  const zoomCfg = config.zoom ?? null;
  const worldUp = new THREE.Vector3(0, 1, 0);
  const currentLookAt = new THREE.Vector3();

  // Reusable scratch objects (deterministic & allocation-free per seek)
  const _pos = new THREE.Vector3();
  const _posNext = new THREE.Vector3();
  const _posPrev = new THREE.Vector3();
  const _look = new THREE.Vector3();
  const _sight = new THREE.Vector3();
  const _forward = new THREE.Vector3();
  const _right = new THREE.Vector3();
  const _vel = new THREE.Vector3();
  const _extraEuler = new THREE.Euler(0, 0, 0, "YXZ");
  const _extraQuat = new THREE.Quaternion();

  function sampleFov(t) {
    if (typeof config.fovAt === "function") return config.fovAt(t);
    if (!fovTrack || fovTrack.length === 0) return baseFov;
    const mapped = fovTrack.map((kf) => ({
      t: kf.t,
      fov: kf.fov ?? (kf.lens in LENS_PRESETS ? LENS_PRESETS[kf.lens] : undefined),
      lens: typeof kf.lens === "number" ? kf.lens : undefined,
    }));
    return animatedLens(null, t, mapped, { breathAmp: lensBreathAmp, breathHz: lensBreathHz });
  }

  function samplePositionBase(t, outPos, outLook) {
    const uPos = clamp((t - startT) / duration, 0, 1);
    const uLook = clamp((t + leadSec - startT) / duration, 0, 1);
    positionCurve.getPointAt(uPos, outPos);
    lookAtCurve.getPointAt(uLook, outLook);

    // Optional log-space optical distance ramp between d0 and d1 along sightline
    if (zoomCfg) {
      const zs = zoomCfg.startT ?? startT;
      const ze = zoomCfg.endT ?? startT + duration;
      const zu = zoomCfg.smooth ? smoothstep(zs, ze, t) : clamp((t - zs) / Math.max(1e-6, ze - zs), 0, 1);
      const targetDist = logZoom(zoomCfg.d0, zoomCfg.d1, zu);
      _sight.copy(outPos).sub(outLook);
      if (_sight.lengthSq() > 1e-8) {
        _sight.normalize().multiplyScalar(targetDist);
        outPos.copy(outLook).add(_sight);
      }
    }

    // Automatic 2.5% subtle push + gentle azimuth creep so holds never freeze dead
    if (creepAmount > 0) {
      _sight.copy(outPos).sub(outLook);
      const dist = _sight.length();
      if (dist > 1e-6) {
        const shrink = 1 - creepAmount * uPos;
        const azim = creepAmount * 0.65 * Math.sin(uPos * Math.PI * 0.5);
        _sight.multiplyScalar(shrink).applyAxisAngle(worldUp, azim);
        outPos.copy(outLook).add(_sight);
      }
    }
  }

  function update(t) {
    const safeT = Math.max(0, t);
    samplePositionBase(safeT, _pos, _look);

    // Lateral velocity estimation for deterministic orbit banking
    const dtEps = 0.04;
    const tA = Math.max(0, safeT - dtEps);
    const tB = safeT + dtEps;
    samplePositionBase(tA, _posPrev, currentLookAt);
    samplePositionBase(tB, _posNext, currentLookAt);
    _vel.copy(_posNext).sub(_posPrev).divideScalar(Math.max(1e-4, tB - tA));

    _forward.copy(_look).sub(_pos);
    if (_forward.lengthSq() < 1e-8) _forward.set(0, 0, -1);
    _forward.normalize();
    _right.crossVectors(_forward, worldUp);
    if (_right.lengthSq() < 1e-8) _right.set(1, 0, 0);
    _right.normalize();

    const lateralVel = _vel.dot(_right);
    const maxBankRad = (bankMaxDeg * Math.PI) / 180;
    const bankRoll = -Math.tanh(lateralVel / bankRefSpeed) * maxBankRad;

    // Beat-synced impact recoil (analytical damped spring + uChroma spike)
    let recoilY = 0;
    let recoilRoll = 0;
    let chroma = 0;
    for (let i = 0; i < impacts.length; i++) {
      const imp = impacts[i];
      const rec = recoilEval(safeT, imp.t, {
        amplitude: imp.strength ?? 1.0,
        decay: imp.decay ?? 10.0,
        freq: imp.freq ?? 48.0,
        chromaPeak: imp.chromaPeak ?? 0.011,
        duration: 1.25,
      });
      recoilY += rec.offset * -recoilAmpY;
      recoilRoll += rec.offset * recoilRollRad;
      chroma = Math.max(chroma, rec.chroma);
    }

    // Layered deterministic handheld breathing (Â±0.2 deg at 0.35 Hz & 0.57 Hz)
    const maxBreathRad = (0.2 * Math.PI) / 180;
    const breathPitch =
      maxBreathRad *
      handheld *
      (0.65 * Math.sin(2 * Math.PI * 0.35 * safeT + 0.4) +
        0.35 * Math.sin(2 * Math.PI * 0.57 * safeT + 1.7));
    const breathYaw =
      maxBreathRad *
      handheld *
      (0.65 * Math.sin(2 * Math.PI * 0.35 * safeT + 1.9) +
        0.35 * Math.sin(2 * Math.PI * 0.57 * safeT + 3.1));

    // Apply transforms & FOV cleanly
    const nextFov = sampleFov(safeT);
    if (Math.abs(camera.fov - nextFov) > 1e-4) {
      camera.fov = nextFov;
      camera.updateProjectionMatrix();
    }

    camera.position.set(_pos.x, _pos.y + recoilY, _pos.z);
    currentLookAt.copy(_look);
    camera.lookAt(currentLookAt);

    _extraEuler.set(breathPitch, breathYaw, bankRoll + recoilRoll, "YXZ");
    _extraQuat.setFromEuler(_extraEuler);
    camera.quaternion.multiply(_extraQuat);
    camera.updateMatrixWorld(true);

    return {
      position: camera.position,
      lookAt: currentLookAt,
      fov: camera.fov,
      chroma,
    };
  }

  return {
    update,
    logZoom,
    LENS_PRESETS,
    positionCurve,
    lookAtCurve,
    getLookAt: () => currentLookAt.clone(),
  };
}
