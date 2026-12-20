import {
  clamp, lerp, prog, drawPaperGrain, drawPolylineProgress, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/madhubani",
  title: "Madhubani Line Art",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, {
    baseColor: "#F6EDD9",
    speckColor: "rgba(96, 72, 44, 0.08)",
    seed: 808,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "MADHUBANI · MITHILA LOTUS FISH", {
    bg: "#111111", fg: "#F6EDD9", border: "#C83228", font: "700 28px Georgia, serif"
  });

  const bx = safe.x + 20;
  const by = safe.y + 92;
  const bw = safe.w - 40;
  const bh = safe.h - 116;
  const cx = bx + bw * 0.5;
  const cy = by + bh * 0.52;

  const outlineU = prog(t, 0.0, 1.45);
  const fillU = prog(t, 1.45, 2.85);
  const borderU = prog(t, 2.6, 4.15);

  // Fish polyline geometry
  const fishBody = [];
  for (let i = 0; i <= 32; i++) {
    const a = (i / 32) * Math.PI * 2;
    const rx = Math.cos(a) * 185;
    const ry = Math.sin(a) * 105 * (1 - 0.18 * Math.cos(a));
    fishBody.push([cx + rx * 0.92, cy + ry]);
  }
  const tail = [
    [cx - 168, cy],
    [cx - 245, cy - 76],
    [cx - 220, cy],
    [cx - 245, cy + 76],
    [cx - 168, cy],
  ];

  // Fill stage: turmeric + vermilion + indigo Mithila pigments inside drawn outline
  if (fillU > 0) {
    ctx.save();
    ctx.globalAlpha = fillU;
    ctx.fillStyle = "#E5A93C";
    ctx.beginPath();
    fishBody.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
    ctx.fill();

    ctx.fillStyle = "#C83228";
    ctx.beginPath();
    tail.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
    ctx.fill();

    // Traditional Kachni parallel hatch lines inside body
    ctx.strokeStyle = "#1F4B7A";
    ctx.lineWidth = 3.5;
    for (let hx = cx - 90; hx <= cx + 95; hx += 18) {
      ctx.beginPath();
      ctx.moveTo(hx, cy - 64);
      ctx.lineTo(hx, cy + 64);
      ctx.stroke();
    }
    ctx.restore();
  }

  // Stage 1: Double-line black mithila contour progression
  drawPolylineProgress(ctx, fishBody, outlineU, { color: "#111111", width: 8 });
  drawPolylineProgress(ctx, fishBody.map(([x, y]) => [x, y + 7]), clamp((outlineU - 0.15) / 0.85), { color: "#111111", width: 3 });
  drawPolylineProgress(ctx, tail, clamp((outlineU - 0.3) / 0.7), { color: "#111111", width: 7 });

  // Fish eye appears once outline completes
  if (outlineU > 0.7) {
    ctx.fillStyle = "#111111";
    ctx.beginPath();
    ctx.arc(cx + 110, cy - 16, 13, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#F6EDD9";
    ctx.lineWidth = 3;
    ctx.stroke();
  }

  // Stage 3: Ornamental lotus border grows segment by segment around frame perimeter
  const peri = [
    [bx, by], [bx + bw, by], [bx + bw, by + bh], [bx, by + bh], [bx, by]
  ];
  drawPolylineProgress(ctx, peri, borderU, { color: "#111111", width: 9 });
  drawPolylineProgress(ctx, [
    [bx + 16, by + 16], [bx + bw - 16, by + 16], [bx + bw - 16, by + bh - 16], [bx + 16, by + bh - 16], [bx + 16, by + 16]
  ], borderU, { color: "#C83228", width: 4 });

  // Border lotus petals along top/bottom revealed proportionally
  const petalCount = Math.floor(borderU * 14);
  ctx.fillStyle = "#2E7D4F";
  for (let i = 0; i < petalCount; i++) {
    const px = bx + 34 + (i * (bw - 68)) / 13;
    ctx.beginPath();
    ctx.moveTo(px - 14, by);
    ctx.lineTo(px, by + 22);
    ctx.lineTo(px + 14, by);
    ctx.fill();
    ctx.beginPath();
    ctx.moveTo(px - 14, by + bh);
    ctx.lineTo(px, by + bh - 22);
    ctx.lineTo(px + 14, by + bh);
    ctx.fill();
  }
}
