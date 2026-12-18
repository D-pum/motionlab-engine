import assert from "node:assert/strict";
import test from "node:test";
import {
  bindCameraTimeline, cameraLayer, createVirtualCamera, cutPunch,
  registerAEEases, snapLock, whipIn, whipInOut, whipOut, wordHits,
} from "../core/aeMotion.js";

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
