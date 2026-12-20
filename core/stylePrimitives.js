/**
 * Shared deterministic style & motion primitives for MotionLab HyperFrames compositions.
 * Covers seeded PRNG/noise, stepped on-twos timing, safe-zone geometry, 2D puppet joints,
 * progressive paths/stitches, scroll masks, paper/textile surfaces, radar/thermal ramps,
 * and technical chart axes. Zero Math.random(), zero Date.now(), zero network calls.
 */

export const SAFE_ZONE_9X16 = Object.freeze({
  left: 118,
  right: 210,
  top: 295,
  contentBottom: 1160,
  captionTop: 1180,
  captionBottom: 1350,
});

export function getSafeRect(width = 1080, height = 1920) {
  if (width >= height) {
    const padX = Math.round(width * 0.06);
    const padTop = Math.round(height * 0.08);
    const padBottom = Math.round(height * 0.14);
    const w = width - padX * 2;
    const h = height - padTop - padBottom;
    return { x: padX, y: padTop, w, h, cx: padX + w * 0.5, cy: padTop + h * 0.5 };
  }
  const left = SAFE_ZONE_9X16.left;
  const right = width - SAFE_ZONE_9X16.right;
  const top = SAFE_ZONE_9X16.top;
  const bottom = Math.min(height - 570, SAFE_ZONE_9X16.contentBottom);
  const w = Math.max(200, right - left);
  const h = Math.max(240, bottom - top);
  return { x: left, y: top, w, h, cx: left + w * 0.5, cy: top + h * 0.5 };
}

export const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const prog = (t, a, b) => clamp((t - a) / Math.max(1e-6, b - a));
export const smoothstep = (a, b, x) => {
  const u = prog(x, a, b);
  return u * u * (3 - 2 * u);
};
export const easeOutCubic = (x) => 1 - Math.pow(1 - clamp(x), 3);
export const easeInOutCubic = (x) => {
  const u = clamp(x);
  return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
};
export const easeOutBack = (x, s = 1.70158) => {
  const u = clamp(x) - 1;
  return 1 + (s + 1) * u * u * u + s * u * u;
};

/** Quantize continuous time to stepped stop-motion / sprite cadence (e.g., 12 fps on twos). */
export function stepTime(t, fpsStep = 12) {
  const step = Math.max(1, Number(fpsStep) || 12);
  return Math.floor(Math.max(0, t) * step + 1e-9) / step;
}

/** Deterministic Park-Miller / LCG seeded PRNG returning floats in [0, 1). */
export function createRng(seed = 1) {
  let s = (Math.floor(seed) >>> 0) || 1;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function hash2D(ix, iy, seed = 1) {
  let n = Math.imul(ix | 0, 374761393) + Math.imul(iy | 0, 668265263) + Math.imul(seed | 0, 1442695041);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

export function valueNoise2D(x, y, seed = 1) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx);
  const uy = fy * fy * (3 - 2 * fy);
  const a = hash2D(ix, iy, seed);
  const b = hash2D(ix + 1, iy, seed);
  const c = hash2D(ix, iy + 1, seed);
  const d = hash2D(ix + 1, iy + 1, seed);
  return lerp(lerp(a, b, ux), lerp(c, d, ux), uy);
}

export function fbm2D(x, y, octaves = 3, seed = 1) {
  let sum = 0;
  let amp = 0.5;
  let freq = 1;
  let norm = 0;
  for (let i = 0; i < octaves; i++) {
    sum += amp * valueNoise2D(x * freq, y * freq, seed + i * 31);
    norm += amp;
    amp *= 0.5;
    freq *= 2.02;
  }
  return norm > 0 ? sum / norm : 0;
}

/** Deterministic Ironbow false-color thermal ramp for t in [0, 1]. */
export function thermalColor(t01) {
  const t = clamp(t01);
  const stops = [
    [0.0, [14, 10, 42]],
    [0.25, [88, 18, 128]],
    [0.52, [202, 52, 92]],
    [0.78, [246, 148, 36]],
    [1.0, [255, 248, 198]],
  ];
  for (let i = 0; i < stops.length - 1; i++) {
    const [t0, c0] = stops[i];
    const [t1, c1] = stops[i + 1];
    if (t <= t1) {
      const u = (t - t0) / Math.max(1e-6, t1 - t0);
      const r = Math.round(lerp(c0[0], c1[0], u));
      const g = Math.round(lerp(c0[1], c1[1], u));
      const b = Math.round(lerp(c0[2], c1[2], u));
      return `rgb(${r},${g},${b})`;
    }
  }
  return "rgb(255,248,198)";
}

/** Draw deterministic paper grain + cotton fibers on a 2D canvas. */
export function drawPaperGrain(ctx, width, height, {
  baseColor = "#F4EFE2",
  speckColor = "rgba(64, 48, 32, 0.08)",
  fibreColor = "rgba(90, 72, 52, 0.06)",
  speckCount = 420,
  fibreCount = 90,
  seed = 17,
} = {}) {
  ctx.save();
  ctx.fillStyle = baseColor;
  ctx.fillRect(0, 0, width, height);

  const rand = createRng(seed);
  ctx.fillStyle = speckColor;
  for (let i = 0; i < speckCount; i++) {
    const x = rand() * width;
    const y = rand() * height;
    const r = 0.8 + rand() * 1.9;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.strokeStyle = fibreColor;
  ctx.lineWidth = 1.1;
  for (let i = 0; i < fibreCount; i++) {
    const x = rand() * width;
    const y = rand() * height;
    const ang = rand() * Math.PI * 2;
    const len = 8 + rand() * 22;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len);
    ctx.stroke();
  }
  ctx.restore();
}

/** Draw subtle woven linen/cloth texture lines. */
export function drawTextileWeave(ctx, width, height, {
  baseColor = "#E8DEC9",
  warpColor = "rgba(70, 52, 34, 0.065)",
  weftColor = "rgba(255, 250, 240, 0.14)",
  spacing = 8,
} = {}) {
  ctx.save();
  ctx.fillStyle = baseColor;
  ctx.fillRect(0, 0, width, height);
  ctx.lineWidth = 1;
  ctx.strokeStyle = warpColor;
  for (let x = 0; x < width; x += spacing) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, height);
    ctx.stroke();
  }
  ctx.strokeStyle = weftColor;
  for (let y = 0; y < height; y += spacing) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }
  ctx.restore();
}

export function drawHalftoneDots(ctx, x, y, w, h, {
  color = "rgba(17, 17, 17, 0.16)",
  spacing = 14,
  radius = 3.2,
} = {}) {
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
  ctx.fillStyle = color;
  let row = 0;
  for (let py = y; py <= y + h + spacing; py += spacing) {
    const offset = (row % 2) * (spacing * 0.5);
    for (let px = x + offset; px <= x + w + spacing; px += spacing) {
      ctx.beginPath();
      ctx.arc(px, py, radius, 0, Math.PI * 2);
      ctx.fill();
    }
    row++;
  }
  ctx.restore();
}

export function drawScanlines(ctx, width, height, { alpha = 0.14, step = 4 } = {}) {
  ctx.save();
  ctx.fillStyle = `rgba(0, 0, 0, ${alpha})`;
  for (let y = 0; y < height; y += step) {
    ctx.fillRect(0, y, width, 1.5);
  }
  ctx.restore();
}

/** Forward kinematics for a two-segment 2D puppet limb. */
export function solveTwoBoneLimb(rootX, rootY, len1, len2, angle1Rad, angle2RelRad) {
  const jointX = rootX + Math.sin(angle1Rad) * len1;
  const jointY = rootY + Math.cos(angle1Rad) * len1;
  const totalAng = angle1Rad + angle2RelRad;
  const endX = jointX + Math.sin(totalAng) * len2;
  const endY = jointY + Math.cos(totalAng) * len2;
  return { jointX, jointY, endX, endY };
}

export function drawSplitPin(ctx, x, y, radius = 5, fill = "#D4AF37", rim = "#2B2B2B") {
  ctx.save();
  ctx.fillStyle = fill;
  ctx.strokeStyle = rim;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x - radius * 0.55, y);
  ctx.lineTo(x + radius * 0.55, y);
  ctx.stroke();
  ctx.restore();
}

export function drawJointedLimb(ctx, x1, y1, x2, y2, width = 18, {
  color = "#E0703A",
  outlineColor = "#2B2B2B",
  lineWidth = 3,
  pinColor = "#F2C14E",
  shadow = true,
} = {}) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  const ang = Math.atan2(dy, dx);
  ctx.save();
  ctx.translate(x1, y1);
  ctx.rotate(ang);
  if (shadow) {
    ctx.shadowColor = "rgba(0,0,0,0.22)";
    ctx.shadowBlur = 8;
    ctx.shadowOffsetX = 4;
    ctx.shadowOffsetY = 6;
  }
  ctx.fillStyle = color;
  ctx.strokeStyle = outlineColor;
  ctx.lineWidth = lineWidth;
  const r = width * 0.5;
  ctx.beginPath();
  ctx.roundRect(-r * 0.65, -r, len + r * 1.3, width, r);
  ctx.fill();
  ctx.shadowColor = "transparent";
  ctx.stroke();
  ctx.restore();
  if (pinColor) drawSplitPin(ctx, x1, y1, Math.max(4, width * 0.22), pinColor, outlineColor);
}

/** Compute deterministic 2D walk cycle joint angles from phase in [0, 1). */
export function evaluateWalkCycle(phase, { stride = 0.52, kneeBend = 0.55, bobPx = 8 } = {}) {
  const p = phase * Math.PI * 2;
  const leftHip = Math.sin(p) * stride;
  const rightHip = Math.sin(p + Math.PI) * stride;
  const leftKnee = Math.max(0, -Math.cos(p)) * kneeBend;
  const rightKnee = Math.max(0, -Math.cos(p + Math.PI)) * kneeBend;
  const bodyBob = -Math.abs(Math.sin(p)) * bobPx;
  const armSwing = Math.sin(p + Math.PI) * (stride * 0.85);
  return { leftHip, leftKnee, rightHip, rightKnee, bodyBob, armSwing };
}

/** Volume-preserving squash & stretch curve for landing impact in [0, 1]. */
export function evaluateSquashStretch(impactProgress, maxSquash = 0.28) {
  const u = clamp(impactProgress);
  if (u <= 0 || u >= 1) return { scaleX: 1, scaleY: 1 };
  const env = Math.sin(u * Math.PI) * Math.exp(-3.2 * u);
  const sy = Math.max(0.55, 1 - maxSquash * Math.sin(u * Math.PI * 1.5) * Math.exp(-2.6 * u));
  const sx = 1 / sy + env * 0.04;
  return { scaleX: sx, scaleY: sy };
}

/** Measure total length of a polyline and draw up to `progress` in [0, 1]. */
export function drawPolylineProgress(ctx, points, progress, {
  color = "#111111",
  width = 4,
  cap = "round",
  join = "round",
  jitterAmp = 0,
  seed = 1,
} = {}) {
  const p = clamp(progress);
  if (p <= 0 || points.length < 2) return null;
  const segLens = [];
  let total = 0;
  for (let i = 1; i < points.length; i++) {
    const d = Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    segLens.push(d);
    total += d;
  }
  if (total <= 0) return null;
  const target = total * p;
  let acc = 0;
  let head = points[0];

  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = cap;
  ctx.lineJoin = join;
  ctx.beginPath();
  ctx.moveTo(points[0][0], points[0][1]);

  for (let i = 1; i < points.length; i++) {
    const seg = segLens[i - 1];
    const [x0, y0] = points[i - 1];
    const [x1, y1] = points[i];
    const jx = jitterAmp ? (hash2D(i, 1, seed) - 0.5) * jitterAmp : 0;
    const jy = jitterAmp ? (hash2D(i, 2, seed) - 0.5) * jitterAmp : 0;
    if (acc + seg <= target) {
      ctx.lineTo(x1 + jx, y1 + jy);
      head = [x1 + jx, y1 + jy];
      acc += seg;
    } else {
      const f = seg > 0 ? (target - acc) / seg : 1;
      const hx = lerp(x0, x1, f) + jx * f;
      const hy = lerp(y0, y1, f) + jy * f;
      ctx.lineTo(hx, hy);
      head = [hx, hy];
      break;
    }
  }
  ctx.stroke();
  ctx.restore();
  return head;
}

/** Progressively render discrete hand-embroidery stitches along a polyline. */
export function drawStitchedPath(ctx, points, progress, {
  color = "#C9483B",
  highlight = "#F7D9C4",
  stitchLen = 14,
  gapLen = 6,
  width = 5,
} = {}) {
  const p = clamp(progress);
  if (p <= 0 || points.length < 2) return;
  const step = stitchLen + gapLen;
  let total = 0;
  const samples = [];
  for (let i = 1; i < points.length; i++) {
    const [x0, y0] = points[i - 1];
    const [x1, y1] = points[i];
    const d = Math.hypot(x1 - x0, y1 - y0);
    const count = Math.max(1, Math.floor(d / step));
    for (let k = 0; k < count; k++) {
      const u0 = (k * step) / Math.max(1e-6, d);
      const u1 = Math.min(1, (k * step + stitchLen) / Math.max(1e-6, d));
      samples.push([lerp(x0, x1, u0), lerp(y0, y1, u0), lerp(x0, x1, u1), lerp(y0, y1, u1), total + u0 * d]);
    }
    total += d;
  }
  const cutoff = total * p;
  ctx.save();
  ctx.lineCap = "round";
  for (const [ax, ay, bx, by, dist] of samples) {
    if (dist > cutoff) break;
    ctx.strokeStyle = "rgba(0,0,0,0.22)";
    ctx.lineWidth = width + 2;
    ctx.beginPath();
    ctx.moveTo(ax + 1.5, ay + 2);
    ctx.lineTo(bx + 1.5, by + 2);
    ctx.stroke();

    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(bx, by);
    ctx.stroke();

    ctx.strokeStyle = highlight;
    ctx.lineWidth = Math.max(1.2, width * 0.28);
    ctx.beginPath();
    ctx.moveTo(lerp(ax, bx, 0.2), lerp(ay, by, 0.2) - 0.6);
    ctx.lineTo(lerp(ax, bx, 0.8), lerp(ay, by, 0.8) - 0.6);
    ctx.stroke();
  }
  ctx.restore();
}

/** Draw an unrolling story scroll whose ornate border stays fixed while inner cloth reveals. */
export function drawScrollFrame(ctx, x, y, w, h, openProgress, {
  paperColor = "#F2E2B6",
  borderColor = "#B8321F",
  goldColor = "#DDA82E",
  rollerColor = "#4A2511",
  fixedBorder = true,
} = {}) {
  const open = clamp(openProgress);
  const revealW = lerp(w * 0.14, w, easeInOutCubic(open));
  const rx = x + (w - revealW) * 0.5;
  ctx.save();
  // Fixed outer decorative frame if requested
  if (fixedBorder) {
    ctx.strokeStyle = borderColor;
    ctx.lineWidth = 10;
    ctx.strokeRect(x - 16, y - 16, w + 32, h + 32);
    ctx.strokeStyle = goldColor;
    ctx.lineWidth = 3;
    ctx.strokeRect(x - 8, y - 8, w + 16, h + 16);
  }
  ctx.fillStyle = paperColor;
  ctx.fillRect(rx, y, revealW, h);
  ctx.strokeStyle = borderColor;
  ctx.lineWidth = 5;
  ctx.strokeRect(rx + 8, y + 8, Math.max(4, revealW - 16), h - 16);

  // Wooden scroll dowels on left and right edges
  for (const dx of [rx - 10, rx + revealW - 6]) {
    ctx.fillStyle = rollerColor;
    ctx.beginPath();
    ctx.roundRect(dx, y - 22, 16, h + 44, 6);
    ctx.fill();
    ctx.fillStyle = goldColor;
    ctx.fillRect(dx - 2, y - 28, 20, 10);
    ctx.fillRect(dx - 2, y + h + 18, 20, 10);
  }
  ctx.restore();
  return { x: rx + 14, y: y + 14, w: Math.max(0, revealW - 28), h: h - 28 };
}

export function drawRadarSweep(ctx, cx, cy, radius, angleRad, {
  sweepColor = "rgba(86, 214, 240, 0.36)",
  beamColor = "#9AF2FF",
  arcSpan = 0.72,
  rings = 4,
} = {}) {
  ctx.save();
  ctx.strokeStyle = "rgba(120, 210, 230, 0.25)";
  ctx.lineWidth = 1.5;
  for (let i = 1; i <= rings; i++) {
    ctx.beginPath();
    ctx.arc(cx, cy, (radius * i) / rings, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.moveTo(cx - radius, cy);
  ctx.lineTo(cx + radius, cy);
  ctx.moveTo(cx, cy - radius);
  ctx.lineTo(cx, cy + radius);
  ctx.stroke();

  const slices = 14;
  for (let i = 0; i < slices; i++) {
    const a0 = angleRad - (arcSpan * (i + 1)) / slices;
    const a1 = angleRad - (arcSpan * i) / slices;
    const alpha = (1 - i / slices) * 0.35;
    ctx.fillStyle = sweepColor.replace(/[\d.]+\)$/, `${alpha.toFixed(3)})`);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, a0, a1);
    ctx.closePath();
    ctx.fill();
  }
  ctx.strokeStyle = beamColor;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(cx + Math.cos(angleRad) * radius, cy + Math.sin(angleRad) * radius);
  ctx.stroke();
  ctx.restore();
}

export function drawAxes(ctx, rect, {
  xLabel = "",
  yLabel = "",
  xTicks = [],
  yTicks = [],
  axisColor = "#9FB0C4",
  gridColor = "rgba(159, 176, 196, 0.16)",
  textColor = "#DCE4EE",
  font = "600 28px 'IBM Plex Mono', monospace",
} = {}) {
  const { x, y, w, h } = rect;
  ctx.save();
  ctx.font = font;
  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 1;

  for (let i = 0; i < yTicks.length; i++) {
    const py = y + h - (h * i) / Math.max(1, yTicks.length - 1);
    ctx.beginPath();
    ctx.moveTo(x, py);
    ctx.lineTo(x + w, py);
    ctx.stroke();
    ctx.fillStyle = textColor;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.fillText(String(yTicks[i]), x - 12, py);
  }
  for (let i = 0; i < xTicks.length; i++) {
    const px = x + (w * i) / Math.max(1, xTicks.length - 1);
    ctx.beginPath();
    ctx.moveTo(px, y);
    ctx.lineTo(px, y + h);
    ctx.stroke();
    ctx.fillStyle = textColor;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText(String(xTicks[i]), px, y + h + 12);
  }

  ctx.strokeStyle = axisColor;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x, y + h);
  ctx.lineTo(x + w, y + h);
  ctx.stroke();

  if (xLabel) {
    ctx.fillStyle = textColor;
    ctx.textAlign = "right";
    ctx.textBaseline = "top";
    ctx.fillText(xLabel, x + w, y + h + 46);
  }
  if (yLabel) {
    ctx.fillStyle = textColor;
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText(yLabel, x + 8, y - 10);
  }
  ctx.restore();
}

export function drawArrow(ctx, x1, y1, x2, y2, { color = "#D93829", width = 4, headSize = 14 } = {}) {
  const ang = Math.atan2(y2 - y1, x2 - x1);
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x2, y2);
  ctx.lineTo(x2 - headSize * Math.cos(ang - 0.45), y2 - headSize * Math.sin(ang - 0.45));
  ctx.lineTo(x2 - headSize * Math.cos(ang + 0.45), y2 - headSize * Math.sin(ang + 0.45));
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

export function drawBadge(ctx, x, y, text, {
  bg = "#14181E",
  fg = "#F2E8D5",
  border = "#C89D4C",
  font = "700 28px 'IBM Plex Mono', monospace",
  paddingX = 16,
  paddingY = 10,
  align = "left",
} = {}) {
  ctx.save();
  ctx.font = font;
  const metrics = ctx.measureText(text);
  const bw = Math.ceil(metrics.width + paddingX * 2);
  const bh = Math.ceil(36 + paddingY * 2);
  const bx = align === "center" ? x - bw * 0.5 : (align === "right" ? x - bw : x);
  ctx.fillStyle = bg;
  ctx.fillRect(bx, y, bw, bh);
  if (border) {
    ctx.strokeStyle = border;
    ctx.lineWidth = 2;
    ctx.strokeRect(bx, y, bw, bh);
  }
  ctx.fillStyle = fg;
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  ctx.fillText(text, bx + paddingX, y + bh * 0.5);
  ctx.restore();
  return { x: bx, y, w: bw, h: bh };
}
