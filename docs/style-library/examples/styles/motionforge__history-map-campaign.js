import {
  clamp, lerp, prog, easeInOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "motionforge/history-map-campaign",
  title: "History Map Campaign",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#EFE4CA";
  ctx.fillRect(0, 0, w, h);

  const mapX = safe.x + 12;
  const mapY = safe.y + 84;
  const mapW = safe.w - 24;
  const mapH = safe.h - 172;

  // Fixed ocean & subcontinent silhouette (100% locked map registration!)
  ctx.fillStyle = "#B7CED6";
  ctx.fillRect(mapX, mapY, mapW, mapH);

  // Landmass outline locked statically inside frame
  const land = [
    [mapX + 75, mapY + 75],
    [mapX + mapW - 70, mapY + 85],
    [mapX + mapW - 95, mapY + 280],
    [mapX + mapW * 0.52, mapY + mapH - 60],
    [mapX + 185, mapY + 340],
    [mapX + 60, mapY + 200],
  ];
  ctx.fillStyle = "#DFD0AE";
  ctx.strokeStyle = "#5B4A35";
  ctx.lineWidth = 4;
  ctx.beginPath();
  land.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Animated verified dated boundary expansion inside the fixed landmass clip
  const u = easeInOutCubic(prog(t, 0.4, 3.8));
  const rx = lerp(70, 255, u);
  const ry = lerp(52, 235, u);
  const coreX = mapX + mapW * 0.56;
  const coreY = mapY + 195;

  ctx.save();
  ctx.beginPath();
  land.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
  ctx.clip();

  ctx.fillStyle = "rgba(182, 62, 46, 0.58)";
  ctx.strokeStyle = "#8C2216";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.ellipse(coreX - u * 45, coreY + u * 65, rx, ry, 0.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  // Registered permanent city pins NEVER drift with boundary growth
  const cities = [
    [mapX + 170, mapY + 145, "TAXILA"],
    [mapX + 475, mapY + 195, "PATALIPUTRA"],
    [mapX + 350, mapY + 360, "UJJAIN"],
  ];
  cities.forEach(([cx, cy, name]) => {
    ctx.fillStyle = "#1E1A16";
    ctx.beginPath();
    ctx.arc(cx, cy, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#1E1A16";
    ctx.font = "700 28px 'EB Garamond', Georgia, serif";
    ctx.textAlign = "center";
    ctx.fillText(name, cx, cy - 16);
  });

  const yearBce = Math.round(lerp(321, 265, u));
  drawBadge(ctx, safe.x, safe.y, params.label || `BOUNDARY REG · ${yearBce} BCE`, {
    bg: "#2D241C", fg: "#EFE4CA", border: "#B63E2E", font: "700 28px 'IBM Plex Mono', monospace"
  });
  drawBadge(ctx, safe.x, safe.y + safe.h - 68, "REGISTERED COASTLINE & PINS LOCKED", {
    bg: "#2D241C", fg: "#DFD0AE", border: "#5B4A35", font: "700 28px 'IBM Plex Mono', monospace"
  });
}
