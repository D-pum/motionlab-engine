import {
  clamp, lerp, prog, easeOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/cinematic-cel",
  title: "Cinematic Cel-Shaded Epic",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  // Deep anime dusk sky
  const bg = ctx.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0, "#0C1324");
  bg.addColorStop(0.65, "#1E2642");
  bg.addColorStop(1, "#12101A");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Diagonal anime speed backdrop
  ctx.strokeStyle = "rgba(255, 198, 92, 0.14)";
  ctx.lineWidth = 3;
  for (let i = 0; i < 16; i++) {
    const sy = safe.y + i * 54;
    ctx.beginPath();
    ctx.moveTo(safe.x - 40, sy + 40);
    ctx.lineTo(safe.x + safe.w + 40, sy - 90);
    ctx.stroke();
  }

  // Dramatic ground ridge
  const groundY = safe.y + safe.h * 0.78;
  ctx.fillStyle = "#0A0C16";
  ctx.fillRect(safe.x - 20, groundY, safe.w + 40, safe.y + safe.h - groundY + 40);

  // 3-beat choreography: 0..1.1 anticipation crouch -> 1.1..1.75 decisive dash strike -> 1.75..4.5 locked hold w/ cape ripple
  const antU = prog(t, 0.0, 1.1);
  const strikeU = prog(t, 1.1, 1.65);
  const holdU = prog(t, 1.65, 4.5);

  const heroX = lerp(safe.x + 160, safe.cx + 95, easeOutCubic(strikeU));
  const crouch = Math.sin(antU * Math.PI) * 34;
  const heroY = groundY + crouch;

  // Shockwave slash arc during decisive strike
  if (strikeU > 0.05) {
    const arcAlpha = clamp(1 - prog(t, 1.65, 2.55));
    if (arcAlpha > 0) {
      ctx.save();
      ctx.strokeStyle = `rgba(255, 198, 66, ${arcAlpha})`;
      ctx.lineWidth = 18 * arcAlpha + 6;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.arc(heroX - 30, heroY - 125, 170, -1.2, lerp(-1.1, 0.65, strikeU));
      ctx.stroke();
      ctx.restore();
    }
  }

  // Dampened follow-through on trailing crimson cape during hold
  const capeWhip = holdU > 0
    ? Math.exp(-holdU * 2.2) * Math.sin(holdU * 14) * 58 + Math.sin(t * 4.5) * 14
    : -25 * antU;

  ctx.save();
  ctx.fillStyle = "#B8281C";
  ctx.beginPath();
  ctx.moveTo(heroX - 18, heroY - 170);
  ctx.quadraticCurveTo(heroX - 140, heroY - 140 + capeWhip, heroX - 195, heroY - 35 + capeWhip * 1.1);
  ctx.lineTo(heroX - 42, heroY - 30);
  ctx.closePath();
  ctx.fill();

  // Sharp cel-shaded warrior silhouette + rim highlight
  ctx.fillStyle = "#161B2E";
  ctx.strokeStyle = "#FF8C24";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(heroX - 46, heroY);
  ctx.lineTo(heroX - 24, heroY - 175);
  ctx.lineTo(heroX + 34, heroY - 175);
  ctx.lineTo(heroX + 62, heroY);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Head + glowing eyes + blade extension
  ctx.fillStyle = "#161B2E";
  ctx.beginPath();
  ctx.arc(heroX + 12, heroY - 210, 32, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#FFD166";
  ctx.fillRect(heroX + 16, heroY - 216, 18, 6);

  const bladeAng = lerp(-2.2, 0.32, easeOutCubic(strikeU));
  ctx.save();
  ctx.translate(heroX + 26, heroY - 132);
  ctx.rotate(bladeAng);
  ctx.fillStyle = "#F4F6FC";
  ctx.strokeStyle = "#FF6E24";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(0, -8);
  ctx.lineTo(190, -14);
  ctx.lineTo(222, 0);
  ctx.lineTo(190, 8);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();
  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "CEL EPIC · DECISIVE STRIKE", {
    bg: "#12172A", fg: "#FFC842", border: "#FF6E24", font: "800 28px Montserrat, sans-serif"
  });
}
