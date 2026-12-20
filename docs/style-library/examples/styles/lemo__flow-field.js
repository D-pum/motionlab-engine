import {
  createRng, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/flow-field",
  title: "Flow-field Wind Lines",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#0A0F18";
  ctx.fillRect(0, 0, w, h);

  // Smooth deterministic trig velocity field v(x, y)
  const velocity = (px, py) => {
    const nx = (px - safe.x) / safe.w;
    const ny = (py - safe.y) / safe.h;
    const vx = 165 * (0.75 + 0.35 * Math.cos(ny * Math.PI * 2.2));
    const vy = 110 * Math.sin(nx * Math.PI * 2.4 + ny * 1.3);
    return [vx, vy];
  };

  // Faint vector grid indicators inside safe frame
  ctx.strokeStyle = "rgba(148, 178, 210, 0.16)";
  ctx.lineWidth = 2;
  for (let gx = safe.x + 30; gx <= safe.x + safe.w - 30; gx += 72) {
    for (let gy = safe.y + 110; gy <= safe.y + safe.h - 110; gy += 72) {
      const [vx, vy] = velocity(gx, gy);
      const mag = Math.hypot(vx, vy) || 1;
      ctx.beginPath();
      ctx.moveTo(gx, gy);
      ctx.lineTo(gx + (vx / mag) * 20, gy + (vy / mag) * 20);
      ctx.stroke();
    }
  }

  // Deterministic advected ribbons tracing particle paths backwards along field
  const rand = createRng(707);
  const count = 64;
  ctx.save();
  ctx.beginPath();
  ctx.rect(safe.x, safe.y + 88, safe.w, safe.h - 168);
  ctx.clip();

  for (let i = 0; i < count; i++) {
    let x = safe.x + ((rand() * safe.w + t * (95 + (i % 5) * 24)) % safe.w);
    let y = safe.y + 100 + rand() * (safe.h - 200);
    const hot = i % 7 === 0;
    ctx.strokeStyle = hot ? "#F6C85F" : (i % 2 === 0 ? "#4DE1FF" : "#22A6C4");
    ctx.lineWidth = hot ? 4.5 : 3;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x, y);
    for (let step = 0; step < 9; step++) {
      const [vx, vy] = velocity(x, y);
      x -= vx * 0.035;
      y -= vy * 0.035;
      ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "VECTOR FIELD · STREAMLINES", {
    bg: "#101826", fg: "#4DE1FF", border: "#4DE1FF", font: "700 28px 'IBM Plex Mono', monospace"
  });
  drawBadge(ctx, safe.x, safe.y + safe.h - 64, "ILLUSTRATIVE FLOW FIELD (SEEDED)", {
    bg: "rgba(16, 24, 38, 0.92)", fg: "#F6C85F", border: "#F6C85F", font: "700 28px 'IBM Plex Mono', monospace"
  });
}
