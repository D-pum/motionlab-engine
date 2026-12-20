import assert from "node:assert/strict";
import test from "node:test";
import { samplePoissonXZ } from "../core/poissonPlacement.js";

function assertMinimumSeparation(points, minDistance) {
  for (let i = 0; i < points.length; i++) {
    for (let j = i + 1; j < points.length; j++) {
      const dist = Math.hypot(points[i].x - points[j].x, points[i].z - points[j].z);
      assert.ok(
        dist >= minDistance,
        `Pair (${i}, ${j}) violated minDistance=${minDistance}: dist=${dist}`,
      );
    }
  }
}

function assertInsideBounds(points, bounds) {
  for (const p of points) {
    assert.ok(Number.isFinite(p.x) && Number.isFinite(p.y) && Number.isFinite(p.z));
    assert.ok(p.x >= bounds.minX && p.x <= bounds.maxX, `x=${p.x} out of [${bounds.minX}, ${bounds.maxX}]`);
    assert.ok(p.z >= bounds.minZ && p.z <= bounds.maxZ, `z=${p.z} out of [${bounds.minZ}, ${bounds.maxZ}]`);
  }
}

test("exact repeatability without touching global Math.random, and different seeds differ", () => {
  const bounds = { minX: -12, maxX: 8, minZ: -5, maxZ: 15 };
  const minDistance = 1.75;
  const origRandom = Math.random;
  Math.random = () => {
    throw new Error("Math.random must not be called by samplePoissonXZ");
  };
  try {
    const a = samplePoissonXZ({ bounds, minDistance, seed: 42, maxCount: 200 });
    const b = samplePoissonXZ({ bounds, minDistance, seed: 42, maxCount: 200 });
    const c = samplePoissonXZ({ bounds, minDistance, seed: 43, maxCount: 200 });

    assert.ok(a.length >= 20, `Expected meaningful nonempty result, got ${a.length}`);
    assert.deepEqual(a, b);
    assert.notDeepEqual(a, c);
    assertInsideBounds(a, bounds);
    assertInsideBounds(c, bounds);
    assertMinimumSeparation(a, minDistance);
    assertMinimumSeparation(c, minDistance);
    for (const p of a) assert.equal(p.y, 0);
  } finally {
    Math.random = origRandom;
  }
});

test("terrainHeight populates y deterministically and defaults to 0 when omitted", () => {
  const bounds = { minX: 0, maxX: 20, minZ: 0, maxZ: 20 };
  const terrainHeight = (x, z) => Number((0.4 * Math.sin(x * 0.3) + 0.25 * Math.cos(z * 0.2)).toFixed(6));
  const points = samplePoissonXZ({ bounds, minDistance: 1.5, seed: 7, maxCount: 80, terrainHeight });
  assert.ok(points.length >= 30);
  assertInsideBounds(points, bounds);
  assertMinimumSeparation(points, 1.5);
  for (const p of points) {
    assert.equal(p.y, terrainHeight(p.x, p.z));
  }
});

test("exclusions and disconnected regions respect constraints without relaxing minDistance", () => {
  const bounds = { minX: 0, maxX: 24, minZ: 0, maxZ: 12 };
  const minDistance = 1.6;
  // River channel across x in [9, 15] (6m wide > 2 * minDistance) splits terrain into two islands,
  // plus a circular clearing around (4, 6).
  const isExcluded = (x, z) => (x >= 9 && x <= 15) || Math.hypot(x - 4, z - 6) < 2.5;
  const points = samplePoissonXZ({ bounds, minDistance, seed: 123, maxCount: 200, isExcluded });
  assert.ok(points.length > 0 && points.length < 200);
  assertInsideBounds(points, bounds);
  assertMinimumSeparation(points, minDistance);
  for (const p of points) {
    assert.equal(isExcluded(p.x, p.z), false);
  }
});

test("fully blocked terrain terminates in bounded time with empty output", () => {
  let evalCount = 0;
  const points = samplePoissonXZ({
    bounds: { minX: 0, maxX: 10, minZ: 0, maxZ: 10 },
    minDistance: 1.0,
    seed: 9,
    maxCount: 50,
    maxInitialAttempts: 64,
    isExcluded: () => {
      evalCount++;
      return true;
    },
  });
  assert.deepEqual(points, []);
  assert.equal(evalCount, 64);
});

test("impossible density never relaxes minimum separation and zero count returns empty array", () => {
  const minDistance = 2.0;
  const dense = samplePoissonXZ({
    bounds: { minX: 0, maxX: 4, minZ: 0, maxZ: 4 },
    minDistance,
    seed: 5,
    maxCount: 100,
  });
  assert.ok(dense.length >= 1 && dense.length < 100, `Unexpected dense count=${dense.length}`);
  assertMinimumSeparation(dense, minDistance);

  const zero = samplePoissonXZ({
    bounds: { minX: 0, maxX: 10, minZ: 0, maxZ: 10 },
    minDistance: 1.0,
    seed: 5,
    maxCount: 0,
  });
  assert.deepEqual(zero, []);
});

test("invalid inputs throw explicit errors", () => {
  const validBounds = { minX: 0, maxX: 10, minZ: 0, maxZ: 10 };
  assert.throws(() => samplePoissonXZ(), TypeError);
  assert.throws(() => samplePoissonXZ(null), TypeError);
  assert.throws(() => samplePoissonXZ({ bounds: null, minDistance: 1 }), TypeError);
  assert.throws(() => samplePoissonXZ({ bounds: { minX: 5, maxX: 5, minZ: 0, maxZ: 10 }, minDistance: 1 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: { minX: 6, maxX: 2, minZ: 0, maxZ: 10 }, minDistance: 1 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: { minX: 0, maxX: 10, minZ: NaN, maxZ: 10 }, minDistance: 1 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 0 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: -2 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: Infinity }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, seed: NaN }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, seed: "1" }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxCount: -1 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxCount: 1.5 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxCount: Infinity }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: -1, maxCount: 0 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxAttempts: 0 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxInitialAttempts: 0 }), RangeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, isExcluded: "yes" }), TypeError);
  assert.throws(() => samplePoissonXZ({ bounds: validBounds, minDistance: 1, terrainHeight: 12 }), TypeError);
  assert.throws(
    () => samplePoissonXZ({ bounds: validBounds, minDistance: 1, terrainHeight: () => NaN }),
    RangeError,
  );

  // Derived numerical edge cases (overflowed dimensions, underflowed cellSize, unsafe grid & counts)
  assert.throws(
    () => samplePoissonXZ({ bounds: { minX: -1e308, maxX: 1e308, minZ: 0, maxZ: 10 }, minDistance: 1 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: { minX: 0, maxX: 10, minZ: -1e308, maxZ: 1e308 }, minDistance: 1, maxCount: 0 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: validBounds, minDistance: Number.MIN_VALUE }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: validBounds, minDistance: 1e-20 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: { minX: 0, maxX: 1e300, minZ: 0, maxZ: 10 }, minDistance: 1e-10 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: { minX: 0, maxX: 1e9, minZ: 0, maxZ: 1e9 }, minDistance: 1 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxCount: Number.MAX_SAFE_INTEGER + 1 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxAttempts: Number.MAX_SAFE_INTEGER + 1 }),
    RangeError,
  );
  assert.throws(
    () => samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxInitialAttempts: 1e20 }),
    RangeError,
  );
  assert.deepEqual(
    samplePoissonXZ({ bounds: validBounds, minDistance: 1, maxAttempts: Number.MAX_SAFE_INTEGER, maxCount: 0 }),
    [],
  );
});

test("representative normal fixture produces meaningful nonempty points and records timing", () => {
  const bounds = { minX: -20, maxX: 20, minZ: -20, maxZ: 20 };
  const minDistance = 1.5;
  const startedNs = process.hrtime.bigint();
  const points = samplePoissonXZ({
    bounds,
    minDistance,
    seed: 2026,
    maxCount: 300,
    terrainHeight: (x, z) => 0.15 * Math.sin(x * 0.2) + 0.15 * Math.cos(z * 0.2),
  });
  const elapsedMs = Number(process.hrtime.bigint() - startedNs) / 1e6;

  assert.ok(points.length >= 200 && points.length <= 300, `Expected 200..300 points, got ${points.length}`);
  assertInsideBounds(points, bounds);
  assertMinimumSeparation(points, minDistance);
  console.log(`Representative Poisson XZ run: points=${points.length}, elapsed_ms=${elapsedMs.toFixed(3)}`);
});

test("large domain uses sparse grid fallback cleanly without OOM", () => {
  const bounds = { minX: 0, maxX: 5000, minZ: 0, maxZ: 5000 };
  const minDistance = 1.0;
  const points = samplePoissonXZ({ bounds, minDistance, seed: 99, maxCount: 25 });
  assert.equal(points.length, 25);
  assertInsideBounds(points, bounds);
  assertMinimumSeparation(points, minDistance);
});
