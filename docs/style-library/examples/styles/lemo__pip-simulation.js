import {
  createRng, lerp, prog, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/pip-simulation",
  title: "Blob Simulation",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#F8F7F2";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "SEEDED SIM · SIR RULE #42", {
    bg: "#263238", fg: "#F8F7F2", border: "#31A38B", font: "700 28px 'IBM Plex Mono', monospace"
  });

  const bx = safe.x;
  const by = safe.y + 88;
  const bw = safe.w;
  const bh = safe.h - 210;

  ctx.fillStyle = "#FFFFFF";
  ctx.strokeStyle = "#263238";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.roundRect(bx, by, bw, bh, 16);
  ctx.fill();
  ctx.stroke();

  // Deterministic seeded simulation over discrete ticks matching t
  const N = 22;
  const rand = createRng(42);
  const agents = [];
  for (let i = 0; i < N; i++) {
    agents.push({
      x: bx + 44 + rand() * (bw - 88),
      y: by + 44 + rand() * (bh - 88),
      vx: (rand() - 0.5) * 140,
      vy: (rand() - 0.5) * 140,
      infected: i < 2,
    });
  }

  const dtStep = 0.08;
  const steps = Math.floor(t / dtStep);
  for (let s = 0; s < steps; s++) {
    for (const a of agents) {
      a.x += a.vx * dtStep;
      a.y += a.vy * dtStep;
      if (a.x < bx + 28 || a.x > bx + bw - 28) a.vx *= -1;
      if (a.y < by + 28 || a.y > by + bh - 28) a.vy *= -1;
      a.x = Math.max(bx + 28, Math.min(bx + bw - 28, a.x));
      a.y = Math.max(by + 28, Math.min(by + bh - 28, a.y));
    }
    for (let i = 0; i < N; i++) {
      if (!agents[i].infected) continue;
      for (let j = 0; j < N; j++) {
        if (agents[j].infected) continue;
        if (Math.hypot(agents[i].x - agents[j].x, agents[i].y - agents[j].y) < 74) {
          agents[j].infected = true;
        }
      }
    }
  }

  let infCount = 0;
  for (const a of agents) {
    if (a.infected) infCount++;
    ctx.fillStyle = a.infected ? "#E05252" : "#31A38B";
    ctx.beginPath();
    ctx.arc(a.x, a.y, 19, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#263238";
    ctx.lineWidth = 3;
    ctx.stroke();
  }

  // Population chart readout underneath tank
  const barY = by + bh + 20;
  ctx.fillStyle = "#263238";
  ctx.fillRect(bx, barY, bw, 66);
  ctx.fillStyle = "#E05252";
  ctx.fillRect(bx + 8, barY + 8, (bw - 16) * (infCount / N), 12);
  ctx.fillStyle = "#FFFFFF";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "center";
  ctx.fillText(`ACTIVE: ${infCount}/${N} · SUSCEPTIBLE: ${N - infCount}`, safe.cx, barY + 50);
}
