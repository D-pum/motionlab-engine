import {
  clamp, lerp, prog, solveTwoBoneLimb, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/temple-diorama",
  title: "Luminous Temple Diorama",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  const bg = ctx.createRadialGradient(safe.cx, safe.cy + 80, 30, safe.cx, safe.cy, 920);
  bg.addColorStop(0, "#3A2218");
  bg.addColorStop(0.55, "#1E151B");
  bg.addColorStop(1, "#0E0A0E");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  const camDrift = Math.sin(prog(t, 0, dur) * Math.PI * 1.4) * 24;

  // Depth Layer 1: distant sanctum shikhara silhouettes
  ctx.save();
  ctx.translate(camDrift * 0.25, 0);
  ctx.fillStyle = "#241920";
  ctx.fillRect(safe.cx - 190, safe.y + 110, 380, safe.h - 140);
  ctx.fillStyle = "#2C1D24";
  ctx.beginPath();
  ctx.moveTo(safe.cx - 210, safe.y + 340);
  ctx.lineTo(safe.cx, safe.y + 90);
  ctx.lineTo(safe.cx + 210, safe.y + 340);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // Depth Layer 2: glowing incense haze
  const diyaPulse = 0.85 + Math.sin(t * 7.2) * 0.15;
  const altarGlow = ctx.createRadialGradient(safe.cx, safe.cy + 140, 10, safe.cx, safe.cy + 140, 340 * diyaPulse);
  altarGlow.addColorStop(0, "rgba(255, 198, 72, 0.34)");
  altarGlow.addColorStop(0.6, "rgba(255, 118, 42, 0.12)");
  altarGlow.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = altarGlow;
  ctx.fillRect(safe.x - 40, safe.y + 60, safe.w + 80, safe.h - 60);

  // Depth Layer 3: mid temple stone pillars with warm edge light
  ctx.save();
  ctx.translate(camDrift * 0.6, 0);
  for (const side of [-1, 1]) {
    const px = safe.cx + side * 215;
    ctx.fillStyle = "#2D2125";
    ctx.fillRect(px - 36, safe.y + 120, 72, safe.h - 160);
    ctx.fillStyle = `rgba(247, 183, 51, ${0.22 * diyaPulse})`;
    ctx.fillRect(side < 0 ? px + 26 : px - 36, safe.y + 120, 10, safe.h - 160);
  }
  ctx.restore();

  // Depth Layer 4: carved pedestal & priest/devotee character lifting diya gesture
  const floorY = safe.y + safe.h - 55;
  ctx.fillStyle = "#45302B";
  ctx.fillRect(safe.x + 20, floorY, safe.w - 40, 50);

  const gesture = Math.sin(prog(t, 0.8, 3.4) * Math.PI);
  const figX = safe.cx - 35;
  const figY = floorY;

  ctx.save();
  ctx.fillStyle = "#8E3422";
  ctx.beginPath();
  ctx.moveTo(figX - 42, figY);
  ctx.lineTo(figX - 28, figY - 190);
  ctx.lineTo(figX + 32, figY - 190);
  ctx.lineTo(figX + 46, figY);
  ctx.closePath();
  ctx.fill();

  // Head + crown rim highlight
  ctx.fillStyle = "#C98552";
  ctx.beginPath();
  ctx.arc(figX + 2, figY - 225, 30, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = `rgba(247, 183, 51, ${0.75 * diyaPulse})`;
  ctx.lineWidth = 3;
  ctx.stroke();

  // Extending right arm carrying offering diya
  const shX = figX + 26;
  const shY = figY - 172;
  const arm = solveTwoBoneLimb(shX, shY, 64, 58, lerp(-0.5, -1.22, gesture), lerp(0.55, 0.9, gesture));
  ctx.strokeStyle = "#C98552";
  ctx.lineWidth = 18;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(shX, shY);
  ctx.lineTo(arm.jointX, arm.jointY);
  ctx.lineTo(arm.endX, arm.endY);
  ctx.stroke();

  // Brass hand diya + flickering sacred flame
  const lampX = arm.endX + 18;
  const lampY = arm.endY - 6;
  ctx.fillStyle = "#DDA82E";
  ctx.beginPath();
  ctx.arc(lampX, lampY + 4, 20, 0, Math.PI);
  ctx.fill();

  const flicker = Math.sin(t * 14) * 3;
  ctx.fillStyle = "#FF7A2F";
  ctx.beginPath();
  ctx.moveTo(lampX - 9, lampY);
  ctx.quadraticCurveTo(lampX + flicker, lampY - 40, lampX + 9, lampY);
  ctx.fill();
  ctx.fillStyle = "#FFF4B8";
  ctx.beginPath();
  ctx.arc(lampX + flicker * 0.4, lampY - 12, 6, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Foreground Layer 5: dark framing pillar vignettes & safe title badge
  ctx.save();
  ctx.translate(camDrift * 1.15, 0);
  ctx.fillStyle = "#0F0B0D";
  ctx.fillRect(0, safe.y + 80, safe.x - 10, safe.h);
  ctx.fillRect(safe.x + safe.w + 20, safe.y + 80, w - (safe.x + safe.w + 20), safe.h);
  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "TEMPLE DIORAMA · SANCTUM AARTI", {
    bg: "rgba(22, 17, 24, 0.9)", fg: "#F7B733", border: "#FF7A2F", font: "700 28px Georgia, serif"
  });
}
