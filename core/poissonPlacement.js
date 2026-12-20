/**
 * Seeded Poisson-disk sampling in the XZ plane using Bridson's algorithm on a
 * spatial grid with finite candidate attempts and a bounded output count.
 *
 * Pure ES module: zero Three.js dependency, zero Math.random() mutation, and
 * zero reliance on clocks or frame order.
 *
 * Note on blocked or disconnected regions:
 * - Sampling starts from the first unexcluded random seed point found within
 *   `maxInitialAttempts` and expands outward across annuli `[minDistance, 2 * minDistance]`.
 * - Because minimum separation is never relaxed to satisfy `maxCount`, blocked
 *   areas, impossible densities, or disconnected valid regions separated by gaps
 *   wider than `2 * minDistance` may legitimately yield fewer than `maxCount`
 *   points (or `[]` if no valid initial seed point is found within bounds).
 */

function makeRng(seed) {
  const f64 = new Float64Array([seed === 0 ? 0 : seed]);
  const u32 = new Uint32Array(f64.buffer);
  let h = (u32[0] ^ Math.imul(u32[1], 0x9e3779b1)) >>> 0;
  h ^= h >>> 16;
  h = Math.imul(h, 0x85ebca6b) >>> 0;
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35) >>> 0;
  h = (h ^ (h >>> 16)) >>> 0;
  let state = h || 0x6d2b79f5;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function validateBounds(bounds) {
  if (!bounds || typeof bounds !== "object") {
    throw new TypeError("bounds must be an object with { minX, maxX, minZ, maxZ }");
  }
  const { minX, maxX, minZ, maxZ } = bounds;
  for (const [label, value] of [["minX", minX], ["maxX", maxX], ["minZ", minZ], ["maxZ", maxZ]]) {
    if (typeof value !== "number" || !Number.isFinite(value)) {
      throw new RangeError(`bounds.${label} must be a finite number`);
    }
  }
  if (maxX <= minX || maxZ <= minZ) {
    throw new RangeError("bounds must have positive width (maxX > minX) and depth (maxZ > minZ)");
  }
  const width = maxX - minX;
  const depth = maxZ - minZ;
  if (!Number.isFinite(width) || width <= 0 || !Number.isFinite(depth) || depth <= 0) {
    throw new RangeError("bounds derived width and depth must be positive finite numbers");
  }
  return { minX, maxX, minZ, maxZ, width, depth };
}

/**
 * Sample deterministic minimum-distance XZ positions inside rectangular bounds.
 *
 * @param {object} options
 * @param {{ minX: number, maxX: number, minZ: number, maxZ: number }} options.bounds Rectangular XZ bounds in meters.
 * @param {number} options.minDistance Positive minimum Euclidean XZ separation in meters.
 * @param {number} [options.seed=1] Deterministic numeric seed.
 * @param {number} [options.maxCount=1024] Maximum number of points to return (>= 0 integer).
 * @param {number} [options.maxAttempts=30] Finite candidate attempts per active point (>= 1 integer).
 * @param {number} [options.maxInitialAttempts] Bounded initial seed attempts when terrain may be excluded (>= 1 integer).
 * @param {(x: number, z: number) => boolean} [options.isExcluded] Optional exclusion predicate returning true to forbid (x, z).
 * @param {(x: number, z: number) => number} [options.terrainHeight] Optional height callback returning finite y in meters.
 * @returns {Array<{ x: number, y: number, z: number }>}
 */
export function samplePoissonXZ(options) {
  if (!options || typeof options !== "object") {
    throw new TypeError("samplePoissonXZ requires an options object");
  }

  const { minX, maxX, minZ, maxZ, width, depth } = validateBounds(options.bounds);
  const { minDistance } = options;
  if (typeof minDistance !== "number" || !Number.isFinite(minDistance) || minDistance <= 0) {
    throw new RangeError("minDistance must be a positive finite number");
  }

  const cellSize = minDistance / Math.SQRT2;
  if (!Number.isFinite(cellSize) || cellSize <= 0) {
    throw new RangeError("derived grid cellSize must be a positive finite number");
  }

  const rawCols = width / cellSize;
  const rawRows = depth / cellSize;
  if (!Number.isFinite(rawCols) || !Number.isFinite(rawRows)) {
    throw new RangeError("derived grid dimensions must be finite");
  }
  const cols = Math.max(1, Math.ceil(rawCols));
  const rows = Math.max(1, Math.ceil(rawRows));
  if (
    !Number.isSafeInteger(cols) ||
    !Number.isSafeInteger(rows) ||
    cols < 1 ||
    rows < 1 ||
    cols > Math.floor(Number.MAX_SAFE_INTEGER / rows)
  ) {
    throw new RangeError("derived grid dimensions exceed safe integer range");
  }

  const seed = options.seed === undefined ? 1 : options.seed;
  if (typeof seed !== "number" || !Number.isFinite(seed)) {
    throw new RangeError("seed must be a finite number");
  }

  const maxCount = options.maxCount === undefined ? 1024 : options.maxCount;
  if (typeof maxCount !== "number" || !Number.isSafeInteger(maxCount) || maxCount < 0) {
    throw new RangeError("maxCount must be a non-negative safe integer");
  }

  const maxAttempts = options.maxAttempts === undefined ? 30 : options.maxAttempts;
  if (typeof maxAttempts !== "number" || !Number.isSafeInteger(maxAttempts) || maxAttempts < 1) {
    throw new RangeError("maxAttempts must be a positive safe integer");
  }

  const maxInitialAttempts = options.maxInitialAttempts === undefined
    ? Math.min(Number.MAX_SAFE_INTEGER, Math.max(256, maxAttempts * 16))
    : options.maxInitialAttempts;
  if (typeof maxInitialAttempts !== "number" || !Number.isSafeInteger(maxInitialAttempts) || maxInitialAttempts < 1) {
    throw new RangeError("maxInitialAttempts must be a positive safe integer");
  }

  const { isExcluded, terrainHeight } = options;
  if (isExcluded !== undefined && typeof isExcluded !== "function") {
    throw new TypeError("isExcluded must be a function");
  }
  if (terrainHeight !== undefined && typeof terrainHeight !== "function") {
    throw new TypeError("terrainHeight must be a function");
  }

  if (maxCount === 0) {
    return [];
  }

  const rand = makeRng(seed);

  const useDenseGrid = cols * rows <= 1048576;
  const denseGrid = useDenseGrid ? new Int32Array(cols * rows).fill(-1) : null;
  const sparseGrid = useDenseGrid ? null : new Map();

  const getCell = (gx, gz) => {
    if (useDenseGrid) {
      return denseGrid[gz * cols + gx];
    }
    const idx = sparseGrid.get(`${gx},${gz}`);
    return idx === undefined ? -1 : idx;
  };

  const setCell = (gx, gz, pointIndex) => {
    if (useDenseGrid) {
      denseGrid[gz * cols + gx] = pointIndex;
    } else {
      sparseGrid.set(`${gx},${gz}`, pointIndex);
    }
  };

  const points = [];
  const active = [];

  const gridCoordX = (x) => Math.min(cols - 1, Math.max(0, Math.floor((x - minX) / cellSize)));
  const gridCoordZ = (z) => Math.min(rows - 1, Math.max(0, Math.floor((z - minZ) / cellSize)));

  const canAccept = (x, z) => {
    if (x < minX || x > maxX || z < minZ || z > maxZ) {
      return false;
    }
    const gx = gridCoordX(x);
    const gz = gridCoordZ(z);
    const startX = Math.max(0, gx - 2);
    const endX = Math.min(cols - 1, gx + 2);
    const startZ = Math.max(0, gz - 2);
    const endZ = Math.min(rows - 1, gz + 2);

    for (let nz = startZ; nz <= endZ; nz++) {
      for (let nx = startX; nx <= endX; nx++) {
        const neighborIdx = getCell(nx, nz);
        if (neighborIdx !== -1) {
          const neighbor = points[neighborIdx];
          if (Math.hypot(x - neighbor.x, z - neighbor.z) < minDistance) {
            return false;
          }
        }
      }
    }

    if (isExcluded && isExcluded(x, z)) {
      return false;
    }
    return true;
  };

  const acceptPoint = (x, z) => {
    const y = terrainHeight ? terrainHeight(x, z) : 0;
    if (typeof y !== "number" || !Number.isFinite(y)) {
      throw new RangeError("terrainHeight(x, z) must return a finite number");
    }
    const idx = points.length;
    points.push({ x, y, z });
    setCell(gridCoordX(x), gridCoordZ(z), idx);
    active.push(idx);
  };

  for (let attempt = 0; attempt < maxInitialAttempts; attempt++) {
    const x0 = minX + rand() * width;
    const z0 = minZ + rand() * depth;
    if (!isExcluded || !isExcluded(x0, z0)) {
      acceptPoint(x0, z0);
      break;
    }
  }

  if (points.length === 0) {
    return points;
  }

  while (active.length > 0 && points.length < maxCount) {
    const activePos = Math.floor(rand() * active.length);
    const origin = points[active[activePos]];
    let accepted = false;

    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      const angle = rand() * Math.PI * 2;
      const radius = minDistance * (1 + 1e-7 + rand() * (1 - 1e-7));
      const cx = origin.x + radius * Math.cos(angle);
      const cz = origin.z + radius * Math.sin(angle);
      if (canAccept(cx, cz)) {
        acceptPoint(cx, cz);
        accepted = true;
        break;
      }
    }

    if (!accepted) {
      active[activePos] = active[active.length - 1];
      active.pop();
    }
  }

  return points;
}
