import assert from "node:assert/strict";
import test from "node:test";
import {
  clamp,
  createRng,
  evaluateSquashStretch,
  evaluateWalkCycle,
  fbm2D,
  solveTwoBoneLimb,
  stepTime,
  thermalColor,
} from "../core/stylePrimitives.js";

test("createRng produces identical sequences for identical seeds", () => {
  const a = createRng(1337);
  const b = createRng(1337);
  const seqA = Array.from({ length: 8 }, () => a());
  const seqB = Array.from({ length: 8 }, () => b());
  assert.deepEqual(seqA, seqB);
  assert.ok(seqA.every((v) => v >= 0 && v < 1));
});

test("stepTime quantizes continuous time to discrete on-twos cadences", () => {
  assert.equal(stepTime(0.05, 12), 0);
  assert.equal(Math.round(stepTime(0.10, 12) * 12), 1);
  assert.equal(stepTime(1.0, 24), 1);
});

test("evaluateSquashStretch conserves approximate volume and stays bounded", () => {
  const mid = evaluateSquashStretch(0.35, 0.28);
  assert.ok(mid.scaleY < 1 && mid.scaleX > 1);
  const area = mid.scaleX * mid.scaleY;
  assert.ok(area > 0.95 && area < 1.15);
  assert.deepEqual(evaluateSquashStretch(0), { scaleX: 1, scaleY: 1 });
  assert.deepEqual(evaluateSquashStretch(1), { scaleX: 1, scaleY: 1 });
});

test("solveTwoBoneLimb and evaluateWalkCycle return finite articulated points", () => {
  const cycle = evaluateWalkCycle(0.25);
  const limb = solveTwoBoneLimb(100, 200, 60, 50, cycle.leftHip, cycle.leftKnee);
  assert.ok(Number.isFinite(limb.jointX) && Number.isFinite(limb.endY));
  assert.equal(thermalColor(0), "rgb(14,10,42)");
  assert.equal(thermalColor(1), "rgb(255,248,198)");
  assert.equal(clamp(fbm2D(1.5, 2.5, 3, 7)), fbm2D(1.5, 2.5, 3, 7));
});
