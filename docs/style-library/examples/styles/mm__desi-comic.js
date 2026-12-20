import {
  clamp, lerp, prog, easeOutBack, drawHalftoneDots, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/desi-comic",
  title: "Desi Comic Panels",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#FAF1D6";
  ctx.fillRect(0, 0, w, h);
  drawHalftoneDots(ctx, 0, 0, w, h, { color: "rgba(17,17,17,0.06)", spacing: 18, radius: 2.5 });

  drawBadge(ctx, safe.x, safe.y, params.label || "DESI COMIC · PANEL ACTION", {
    bg: "#111111", fg: "#FFD43B", border: "#E03A24", font: "800 28px 'Archivo Black', Oswald, sans-serif"
  });

  const bx = safe.x + 12;
  const by = safe.y + 84;
  const bw = safe.w - 24;
  const bh = safe.h - 104;

  // Assemble 3 crisp ink-bordered comic panels first (0..1.4s), then trigger inner action inside selected Panel 2
  const p1U = easeOutBack(prog(t, 0.0, 0.55));
  const p2U = easeOutBack(prog(t, 0.35, 0.95));
  const p3U = easeOutBack(prog(t, 0.7, 1.3));
  const actionU = prog(t, 1.45, 3.6);

  const drawPanel = (x, y, pw, ph, u, bg, fn) => {
    if (u <= 0) return;
    ctx.save();
    ctx.translate(x + pw * 0.5, y + ph * 0.5);
    ctx.scale(clamp(u, 0, 1.04), clamp(u, 0, 1.04));
    ctx.translate(-(x + pw * 0.5), -(y + ph * 0.5));

    ctx.fillStyle = "#111111";
    ctx.fillRect(x + 8, y + 8, pw, ph);
    ctx.fillStyle = bg;
    ctx.strokeStyle = "#111111";
    ctx.lineWidth = 7;
    ctx.fillRect(x, y, pw, ph);
    ctx.strokeRect(x, y, pw, ph);
    ctx.beginPath();
    ctx.rect(x + 4, y + 4, pw - 8, ph - 8);
    ctx.clip();
    fn(x, y, pw, ph);
    ctx.restore();
  };

  // Panel 1 (Top left calm establishing sky/rooftop)
  drawPanel(bx, by, bw * 0.48, bh * 0.36, p1U, "#3484C4", (x, y, pw, ph) => {
    ctx.fillStyle = "#1A2238";
    ctx.fillRect(x, y + ph * 0.6, pw, ph * 0.4);
    ctx.fillStyle = "#FFD43B";
    ctx.beginPath();
    ctx.arc(x + pw * 0.72, y + ph * 0.32, 34, 0, Math.PI * 2);
    ctx.fill();
  });

  // Panel 3 (Top right bystander still)
  drawPanel(bx + bw * 0.52, by, bw * 0.48, bh * 0.36, p3U, "#F5B841", (x, y, pw, ph) => {
    drawHalftoneDots(ctx, x, y, pw, ph, { color: "rgba(224,58,36,0.22)", spacing: 14, radius: 3 });
    ctx.fillStyle = "#111111";
    ctx.beginPath();
    ctx.arc(x + pw * 0.5, y + ph * 0.48, 36, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillRect(x + pw * 0.32, y + ph * 0.65, pw * 0.36, ph * 0.35);
  });

  // Selected Panel 2 (Bottom wide action panel with character leaping across starburst!)
  const pop = actionU > 0 ? 1 + Math.sin(clamp(actionU * 1.4) * Math.PI) * 0.03 : 1;
  drawPanel(bx, by + bh * 0.4, bw, bh * 0.6, p2U * pop, "#FFF3CD", (x, y, pw, ph) => {
    drawHalftoneDots(ctx, x, y, pw, ph, { color: "rgba(242, 140, 40, 0.25)", spacing: 16, radius: 3 });
    const heroX = lerp(x + 110, x + pw - 140, prog(actionU, 0.0, 0.75));
    const heroY = y + ph * 0.78 - Math.sin(prog(actionU, 0, 0.75) * Math.PI) * 140;

    // Action starburst behind punch
    if (actionU > 0.25) {
      const burstS = easeOutBack(prog(actionU, 0.25, 0.65));
      ctx.save();
      ctx.translate(x + pw * 0.68, y + ph * 0.36);
      ctx.scale(burstS, burstS);
      ctx.fillStyle = "#E03A24";
      ctx.beginPath();
      for (let i = 0; i < 16; i++) {
        const r = i % 2 === 0 ? 112 : 66;
        const a = (i * Math.PI) / 8;
        ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = "#FFD43B";
      ctx.font = "900 32px Oswald, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("THWACK!", 0, 10);
      ctx.restore();
    }

    // Dynamic punching hero silhouette inside selected panel
    ctx.fillStyle = "#111111";
    ctx.beginPath();
    ctx.roundRect(heroX - 32, heroY - 96, 64, 96, 14);
    ctx.fill();
    ctx.fillStyle = "#F28C28";
    ctx.beginPath();
    ctx.arc(heroX + 8, heroY - 122, 26, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#111111";
    ctx.lineWidth = 6;
    ctx.stroke();
  });
}
