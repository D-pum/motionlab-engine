import {
  clamp, lerp, prog, thermalColor, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/thermal-camera",
  title: "Thermal Camera",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#0E0A2A";
  ctx.fillRect(0, 0, w, h);

  const heatU = clamp(prog(t, 0.45, 3.85));
  const peakTemp = lerp(24.0, 92.4, heatU);

  const gx0 = safe.x + 12;
  const gy0 = safe.y + 92;
  const gw = safe.w - 125;
  const gh = safe.h - 190;

  // Rasterize coarse deterministic Ironbow thermal sensor blocks
  const cols = 32;
  const rows = 36;
  const cw = gw / cols;
  const ch = gh / rows;
  const hotspotX = 0.48;
  const hotspotY = 0.50;

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const nx = (c + 0.5) / cols;
      const ny = (r + 0.5) / rows;
      const dist = Math.hypot(nx - hotspotX, (ny - hotspotY) * 1.1);
      const val = clamp(0.14 + heatU * 0.86 * Math.exp(-dist * dist * 9.5));
      ctx.fillStyle = thermalColor(val);
      ctx.fillRect(gx0 + c * cw, gy0 + r * ch, Math.ceil(cw), Math.ceil(ch));
    }
  }

  // Faint vector housing outline centered over thermal hotspot
  ctx.strokeStyle = "rgba(255, 248, 198, 0.78)";
  ctx.lineWidth = 3;
  ctx.strokeRect(gx0 + gw * 0.25, gy0 + gh * 0.28, gw * 0.5, gh * 0.44);

  // Calibrated Ironbow vertical temperature legend bar inside right safe margin
  const barX = gx0 + gw + 26;
  const barW = 36;
  for (let i = 0; i < 60; i++) {
    const frac = 1 - i / 59;
    ctx.fillStyle = thermalColor(frac);
    ctx.fillRect(barX, gy0 + (i * gh) / 60, barW, gh / 58);
  }
  ctx.strokeStyle = "#FFF8C6";
  ctx.lineWidth = 2;
  ctx.strokeRect(barX, gy0, barW, gh);
  ctx.fillStyle = "#FFF8C6";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "left";
  ctx.fillText("95°C", barX - 4, gy0 - 12);
  ctx.fillText("18°C", barX - 4, gy0 + gh + 32);

  drawBadge(ctx, safe.x, safe.y, params.label || "SIMULATED THERMAL CAM · IRONBOW", {
    bg: "#1A103D", fg: "#FFF8C6", border: "#F69424", font: "700 28px 'IBM Plex Mono', monospace"
  });
  drawBadge(ctx, safe.x, safe.y + safe.h - 68, `SIMULATED PEAK: ${peakTemp.toFixed(1)} °C`, {
    bg: "#1A103D", fg: "#FF9F43", border: "#CA345C", font: "700 28px 'IBM Plex Mono', monospace"
  });
}
