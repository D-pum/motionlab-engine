import assert from "node:assert/strict";
import test from "node:test";
import {
  bindCameraTimeline, cameraLayer, createVirtualCamera, cutPunch,
  expoSnap, heavySlam, maskSlide, registerAEEases, snapLock, tactileSettle,
  whipIn, whipInOut, whipOut, wordHits,
} from "../core/aeMotion.js";
import { animatedLens, recoilEval, springEval } from "../core/cinemaPhysics.js";

test("steep symmetric whip and precise snap endpoints", () => {
  assert.equal(whipInOut(0), 0);
  assert.equal(whipInOut(1), 1);
  assert.ok(whipInOut(0.25) < 0.05);
  assert.ok(whipInOut(0.75) > 0.95);
  for (let i = 1; i <= 100; i++) {
    assert.ok(whipInOut(i / 100) >= whipInOut((i - 1) / 100));
  }
  assert.equal(whipIn(0), 0);
  assert.equal(whipOut(1), 1);
  assert.equal(snapLock(0), 0);
  assert.equal(snapLock(0.62), 1.03);
  assert.equal(snapLock(1), 1);
  const registered = new Map();
  registerAEEases({ registerEase: (name, fn) => registered.set(name, fn) });
  assert.equal(registered.get("ae.whip"), whipInOut);
  assert.equal(registered.get("ae.snap"), snapLock);
  assert.equal(registered.get("ae.expoSnap"), expoSnap);
  assert.equal(registered.get("ae.heavySlam"), heavySlam);
  assert.equal(registered.get("ae.maskSlide"), maskSlide);
  assert.equal(registered.get("ae.tactileSettle"), tactileSettle);
  assert.equal(expoSnap(0), 0);
  assert.equal(expoSnap(1), 1);
  assert.ok(expoSnap(0.2) > 0.75);
  assert.equal(maskSlide(0), 0);
  assert.equal(maskSlide(1), 1);
  assert.equal(heavySlam(0), 0);
  assert.equal(heavySlam(1), 1);
  assert.ok(heavySlam(0.48) > 1.03);
  assert.equal(tactileSettle(0), 0);
  assert.equal(tactileSettle(1), 1);
});

test("configurable push range allows authored >3% camera pushes and per-shot overrides", () => {
  const cam = createVirtualCamera({
    duration: 6,
    cutTimestamps: [3],
    push: 0.12,
    shotPushes: [0.08, 0.18],
    handheld: 0,
  });
  assert.ok(cam.sample(2.999).scale > 1.07);
  assert.ok(cam.sample(5.999).scale > 1.17);
});

test("cinemaPhysics springEval, recoilEval, and animatedLens are closed-form and deterministic", () => {
  assert.equal(springEval(0, { from: 2, to: 1, startTime: 0.5 }), 2);
  const peak = springEval(0.18, { stiffness: 260, damping: 14, from: 0, to: 1 });
  assert.ok(peak > 1.0);
  assert.ok(Math.abs(springEval(4.0, { stiffness: 260, damping: 14, from: 0, to: 1 }) - 1) < 1e-4);

  const beforeImp = recoilEval(1.99, 2.0);
  assert.equal(beforeImp.chroma, 0);
  const atImp = recoilEval(2.01, 2.0, { chromaPeak: 0.012 });
  assert.ok(atImp.chroma > 0.005 && Math.abs(atImp.offset) > 0);
  assert.equal(recoilEval(3.0, 2.0).chroma, 0);

  let updated = 0;
  const fakeCam = { fov: 38, updateProjectionMatrix() { updated++; } };
  const f0 = animatedLens(fakeCam, 0, [{ t: 0, fov: 40 }, { t: 2, fov: 28 }], { breathAmp: 0 });
  const f1 = animatedLens(fakeCam, 2, [{ t: 0, fov: 40 }, { t: 2, fov: 28 }], { breathAmp: 0 });
  assert.equal(f0, 40);
  assert.equal(f1, 28);
  assert.equal(updated, 2);
});

test("word emphasis and overlapping cut hits are bounded and deterministic", () => {
  const words = [
    { w: "Service", s: 1.25, e: 1.5 },
    { w: "fee.", s: 1.5, e: 1.8 },
    { w: "Fees", s: 2, e: 2.3 },
    { w: "MONOPOLY!", s: 4, e: 4.5 },
  ];
  const hits = wordHits(words, ["service fee", "monopoly", "fee"], { strength: 0.8 });
  assert.deepEqual(hits, [1.25, 1.5, 4].map(t => ({ t, strength: 0.8 })));
  const cuts = [2, 2, { t: 2, strength: 0.4 }];
  assert.equal(cutPunch(2 - 2 / 30, cuts), 1);
  assert.equal(cutPunch(2, cuts), 1.035);
  assert.ok(cutPunch(2 + 1 / 30, cuts) < 1.035);
  assert.equal(cutPunch(2 + 6 / 30, cuts), 1);
});

test("scene push stays alive; transition momentum and two-frame flash survive reverse seek", () => {
  const camera = createVirtualCamera({
    duration: 8, cutTimestamps: [4],
    transitions: [{ t: 4, duration: 0.4, x: 240, zoom: 0.25 }],
  });
  assert.equal(camera.sample(0).scale, 1);
  assert.ok(camera.sample(3.4).scale > camera.sample(2.4).scale);
  assert.ok(camera.sample(7.8).scale > camera.sample(6.8).scale);
  const before = camera.sample(4 - 0.001);
  const after = camera.sample(4 + 0.001);
  assert.ok(before.x > 0 && after.x < 0);
  assert.ok(before.velocity.x > 0 && after.velocity.x > 0);
  assert.ok(Math.abs(before.velocity.x - after.velocity.x) < 15);
  assert.ok(after.blur.x > 0 && after.blur.zoom > 0);
  assert.equal(camera.sample(4 - 1 / 30).flash.exposure, 0);
  assert.ok(camera.sample(4).flash.chromaticPx > 0);
  assert.ok(camera.sample(4 + 1 / 30).flash.chromaticPx > 0);
  assert.equal(camera.sample(4 + 2 / 30).flash.exposure, 0);
  const sample = camera.sample(4.02);
  camera.sample(7);
  camera.sample(0);
  assert.deepEqual(camera.sample(4.02), sample);
  const background = cameraLayer(sample, "background");
  const hero = cameraLayer(sample, "hero");
  assert.ok(Math.abs(hero.x) > Math.abs(background.x));
  assert.deepEqual(cameraLayer(sample, 0), { x: -0, y: sample.y * 0, rotation: sample.rotation * 0, scale: 1 });
});

test("binding updates on property assignment, including reverse seeks and shot offset", () => {
  const camera = createVirtualCamera({ duration: 10 });
  let clock;
  const samples = [];
  const timeline = {
    fromTo(target, from, to, position) {
      clock = target;
      assert.equal(position, 0.2);
      assert.equal(from.time, 0);
      assert.equal(to.time, 3);
      assert.equal(to.ease, "none");
    },
  };
  bindCameraTimeline(timeline, camera, (state, time) => samples.push([state, time]), {
    startTime: 0.2, timeOffset: 4, duration: 3,
  });
  clock.time = 2;
  clock.time = 0.5;
  assert.deepEqual(samples.map(([, time]) => time), [4, 6, 4.5]);
  assert.deepEqual(samples.at(-1)[0], camera.sample(4.5));
});
