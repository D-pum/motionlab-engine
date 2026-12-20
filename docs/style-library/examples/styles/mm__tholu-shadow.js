import {
  lerp, prog, stepTime, solveTwoBoneLimb, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/tholu-shadow",
  title: "Leather Shadow Puppets",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#1E1208";
  ctx.fillRect(0, 0, w, h);

  // Backlit oiled parchment screen glow
  const sx = safe.x + 14;
  const sy = safe.y + 84;
  const sw = safe.w - 28;
  const sh = safe.h - 104;
  const lamp = ctx.createRadialGradient(safe.cx, safe.cy + 40, 20, safe.cx, safe.cy + 40, sw * 0.72);
  lamp.addColorStop(0, "#FFE29A");
  lamp.addColorStop(0.55, "#F2B65A");
  lamp.addColorStop(1, "#9E5B24");
  ctx.fillStyle = lamp;
  ctx.fillRect(sx, sy, sw, sh);

  // Screen distance modulation: closes up crisp -> pulls away (shrinks + blurs) -> presses close crisp again
  const distU = Math.sin(prog(t, 0.5, 4.1) * Math.PI);
  const puppetScale = lerp(1.05, 0.68, distU);
  const focusBlur = lerp(0.5, 16, distU);

  const ts = stepTime(t, 24);
  const armSwing = -0.35 + Math.sin(ts * 4.5) * 0.72;

  ctx.save();
  ctx.beginPath();
  ctx.rect(sx, sy, sw, sh);
  ctx.clip();

  ctx.translate(safe.cx, safe.cy + 150);
  ctx.scale(puppetScale, puppetScale);
  ctx.shadowColor = "rgba(40, 18, 6, 0.72)";
  ctx.shadowBlur = focusBlur;

  // Translucent dark-maroon / jewel perforated puppet body silhouette
  ctx.fillStyle = "rgba(38, 16, 12, 0.94)";
  ctx.beginPath();
  ctx.moveTo(-48, 95);
  ctx.lineTo(-34, -85);
  ctx.lineTo(36, -85);
  ctx.lineTo(54, 95);
  ctx.closePath();
  ctx.fill();

  // Ornate Tholu crown + silhouette face
  ctx.beginPath();
  ctx.arc(0, -124, 34, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.moveTo(-26, -150);
  ctx.lineTo(0, -210);
  ctx.lineTo(26, -150);
  ctx.closePath();
  ctx.fill();

  // Perforated amber/crimson stained jewel holes punched through leather
  ctx.shadowBlur = 0;
  ctx.fillStyle = "#FF6E24";
  for (let i = -2; i <= 2; i++) {
    ctx.beginPath();
    ctx.arc(i * 15, -30, 5.5, 0, Math.PI * 2);
    ctx.fill();
  }

  // Swinging jointed sword/bow arm + bamboo control rod
  const arm = solveTwoBoneLimb(34, -72, 68, 64, armSwing, -0.55);
  ctx.shadowColor = "rgba(40, 18, 6, 0.72)";
  ctx.shadowBlur = focusBlur;
  ctx.strokeStyle = "rgba(38, 16, 12, 0.95)";
  ctx.lineWidth = 20;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(34, -72);
  ctx.lineTo(arm.jointX, arm.jointY);
  ctx.lineTo(arm.endX, arm.endY);
  ctx.stroke();

  // Vertical bamboo manipulation rod
  ctx.strokeStyle = "rgba(25, 12, 6, 0.85)";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(arm.endX, arm.endY);
  ctx.lineTo(arm.endX + 8, arm.endY + 230);
  ctx.stroke();
  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "THOLU SHADOW · SCREEN FOCUS", {
    bg: "#1E1208", fg: "#FFE29A", border: "#C4452B", font: "700 28px Georgia, serif"
  });
}
