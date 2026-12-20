import {
  clamp, lerp, prog, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "motionforge/science-lab",
  title: "Science Lab",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#131A22";
  ctx.fillRect(0, 0, w, h);

  // Variable readout (ONLY pH variable changes; apparatus remains stationary!)
  const titrateU = prog(t, 0.75, 3.6);
  const ph = lerp(4.2, 9.6, titrateU);
  const isBasic = ph >= 8.2;

  drawBadge(ctx, safe.x, safe.y, params.label || `VARIABLE: pH ${ph.toFixed(1)}`, {
    bg: "#1B2531",
    fg: isBasic ? "#FF79C6" : "#F8E16C",
    border: isBasic ? "#E84393" : "#4ECDC4",
    font: "700 28px 'IBM Plex Mono', monospace",
  });

  // Lab bench + metal burette stand (strictly fixed geometry)
  const cx = safe.cx + 15;
  const benchY = safe.y + safe.h - 70;
  ctx.fillStyle = "#2A3646";
  ctx.fillRect(safe.x + 12, benchY, safe.w - 24, 24);
  ctx.fillStyle = "#7D8FA6";
  ctx.fillRect(safe.x + 68, safe.y + 115, 16, benchY - (safe.y + 115));
  ctx.fillRect(safe.x + 68, safe.y + 185, cx - (safe.x + 68) + 18, 12);

  // Fixed burette pipette above flask
  ctx.strokeStyle = "#DCE6F2";
  ctx.lineWidth = 4;
  ctx.fillStyle = "rgba(78, 205, 196, 0.4)";
  ctx.fillRect(cx - 18, safe.y + 130, 36, 205);
  ctx.strokeRect(cx - 18, safe.y + 130, 36, 205);

  // Animated falling indicator droplet inside gap [0.7..3.4s]
  if (titrateU > 0 && titrateU < 0.96) {
    const dropFrac = (t * 2.2) % 1;
    const dropY = lerp(safe.y + 345, benchY - 180, dropFrac);
    ctx.fillStyle = "#4ECDC4";
    ctx.beginPath();
    ctx.arc(cx, dropY, 9, 0, Math.PI * 2);
    ctx.fill();
  }

  // Fixed Erlenmeyer flask silhouette with phenolphthalein color change reaction
  const r = lerp(240, 232, clamp((ph - 7.0) / 2.0));
  const g = lerp(225, 67, clamp((ph - 7.0) / 2.0));
  const b = lerp(110, 147, clamp((ph - 7.0) / 2.0));
  const liquidCol = `rgb(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)})`;

  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx - 28, benchY - 220);
  ctx.lineTo(cx + 28, benchY - 220);
  ctx.lineTo(cx + 125, benchY);
  ctx.lineTo(cx - 125, benchY);
  ctx.closePath();
  ctx.clip();

  ctx.fillStyle = liquidCol;
  ctx.fillRect(cx - 135, benchY - 128, 270, 130);
  ctx.restore();

  // Sharp glass outline on top
  ctx.strokeStyle = "#DCE6F2";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(cx - 28, benchY - 220);
  ctx.lineTo(cx - 28, benchY - 170);
  ctx.lineTo(cx - 125, benchY);
  ctx.lineTo(cx + 125, benchY);
  ctx.lineTo(cx + 28, benchY - 170);
  ctx.lineTo(cx + 28, benchY - 220);
  ctx.stroke();

  drawBadge(ctx, safe.x, benchY + 34, isBasic ? "EFFECT: MAGENTA INDICATOR" : "EFFECT: CLEAR SOLUTION", {
    bg: "#1B2531", fg: isBasic ? "#FF79C6" : "#DCE6F2", border: "#7D8FA6", font: "700 28px 'IBM Plex Mono', monospace"
  });
}
