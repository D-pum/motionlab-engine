import {
  clamp, lerp, prog, easeInOutCubic, drawTextileWeave, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/kalamkari",
  title: "Kalamkari Textile",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawTextileWeave(ctx, w, h, {
    baseColor: "#E8DEC9",
    warpColor: "rgba(92, 68, 42, 0.08)",
    weftColor: "rgba(255, 250, 240, 0.16)",
    spacing: 7,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "KALAMKARI · NATURAL DYE TREE", {
    bg: "#1D3557", fg: "#E8DEC9", border: "#C9972C", font: "700 28px Georgia, serif"
  });

  // Subtle taut cloth breathing wave + register pan from decorative top strip to main tree panel
  const panU = easeInOutCubic(prog(t, 0.0, 2.0));
  const dyeRadius = lerp(24, 520, prog(t, 1.35, 3.85));
  const clothWaveX = Math.sin(t * 2.2) * 8;
  const panelYOffset = lerp(70, -60, panU);

  const px = safe.x + 14 + clothWaveX;
  const py = safe.y + 84;
  const pw = safe.w - 28;
  const ph = safe.h - 104;

  ctx.save();
  ctx.beginPath();
  ctx.rect(px, py, pw, ph);
  ctx.clip();

  // Top decorative lotus register border moving with vertical cloth pan
  const regY = py + panelYOffset;
  ctx.fillStyle = "#1D3557";
  ctx.fillRect(px, regY - 90, pw, 96);
  ctx.fillStyle = "#C9972C";
  for (let x = px + 36; x < px + pw - 20; x += 68) {
    ctx.beginPath();
    ctx.arc(x, regY - 42, 20, 0, Math.PI * 2);
    ctx.fill();
  }

  // Organic dye reveal bleed inside circular kalam mask
  const treeCx = px + pw * 0.5;
  const treeCy = regY + 340;
  ctx.save();
  ctx.beginPath();
  ctx.arc(treeCx, treeCy, dyeRadius, 0, Math.PI * 2);
  ctx.clip();

  // Natural alizarin madder crimson + indigo canopy fill
  ctx.fillStyle = "#8B1E1E";
  ctx.beginPath();
  ctx.arc(treeCx, treeCy - 70, 195, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#C9972C";
  for (let a = 0; a < 7; a++) {
    const ang = -Math.PI + (a * Math.PI) / 6;
    ctx.beginPath();
    ctx.arc(treeCx + Math.cos(ang) * 140, treeCy - 80 + Math.sin(ang) * 120, 34, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.fillStyle = "#1D3557";
  ctx.fillRect(treeCx - 24, treeCy + 30, 48, 220);
  ctx.restore();

  // Iron-black kasim ink lines always crisp on the cloth surface
  ctx.strokeStyle = "#1A1817";
  ctx.lineWidth = 4.5;
  ctx.beginPath();
  ctx.arc(treeCx, treeCy - 70, 195, 0, Math.PI * 2);
  ctx.stroke();
  ctx.strokeRect(treeCx - 24, treeCy + 30, 48, 220);
  for (let a = 0; a < 7; a++) {
    const ang = -Math.PI + (a * Math.PI) / 6;
    ctx.beginPath();
    ctx.moveTo(treeCx, treeCy + 30);
    ctx.lineTo(treeCx + Math.cos(ang) * 140, treeCy - 80 + Math.sin(ang) * 120);
    ctx.stroke();
  }

  ctx.restore();
}
