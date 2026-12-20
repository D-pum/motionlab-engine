import {
  drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/precise-mechanism",
  title: "Color-Coded Mechanism",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#F3F5F8";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "LINKED FORCE · GEAR TRAIN", {
    bg: "#1E293B", fg: "#F3F5F8", border: "#2563EB", font: "700 28px 'IBM Plex Mono', monospace"
  });

  const drawGear = (cx, cy, r, teeth, angle, fill) => {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angle);
    ctx.fillStyle = fill;
    ctx.strokeStyle = "#1E293B";
    ctx.lineWidth = 4;
    ctx.beginPath();
    for (let i = 0; i < teeth * 2; i++) {
      const a = (i * Math.PI) / teeth;
      const rad = i % 2 === 0 ? r + 15 : r;
      const px = Math.cos(a) * rad;
      const py = Math.sin(a) * rad;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Inner hub & timing spoke to visualize exact angular ratio
    ctx.fillStyle = "#F3F5F8";
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.28, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(r * 0.8, 0);
    ctx.stroke();
    ctx.restore();
  };

  // Linked meshed gear train obeying exact angular gear ratios
  const thetaDrive = t * 1.8;
  const g1 = { cx: safe.x + 155, cy: safe.cy + 115, r: 95, teeth: 14, color: "#2563EB" };
  const thetaIdler = -thetaDrive * (14 / 10) + Math.PI / 10;
  const g2 = { cx: g1.cx + 206, cy: g1.cy - 48, r: 68, teeth: 10, color: "#D97706" };
  const thetaOut = thetaDrive * (14 / 12);
  const g3 = { cx: g2.cx + 188, cy: g2.cy + 70, r: 82, teeth: 12, color: "#16A34A" };

  drawGear(g1.cx, g1.cy, g1.r, g1.teeth, thetaDrive, g1.color);
  drawGear(g2.cx, g2.cy, g2.r, g2.teeth, thetaIdler, g2.color);
  drawGear(g3.cx, g3.cy, g3.r, g3.teeth, thetaOut, g3.color);

  // Legend row locking color consistency
  const legY = safe.y + safe.h - 72;
  const items = [
    ["INPUT", "#2563EB", safe.x + 18],
    ["RELAY", "#D97706", safe.x + 258],
    ["OUTPUT", "#16A34A", safe.x + 498],
  ];
  items.forEach(([txt, col, lx]) => {
    ctx.fillStyle = col;
    ctx.fillRect(lx, legY, 32, 32);
    ctx.fillStyle = "#1E293B";
    ctx.font = "700 28px 'IBM Plex Mono', monospace";
    ctx.textAlign = "left";
    ctx.fillText(txt, lx + 44, legY + 26);
  });
}
