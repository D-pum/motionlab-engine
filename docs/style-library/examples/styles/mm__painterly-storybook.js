import {
  clamp, lerp, prog, easeInOutCubic, drawPaperGrain, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/painterly-storybook",
  title: "Painterly Storybook",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, { baseColor: "#2C2420", speckColor: "rgba(255,245,220,0.05)", seed: 404 });

  drawBadge(ctx, safe.x, safe.y, params.label || "STORYBOOK · MONSOON EVENING", {
    bg: "#1E4B6E", fg: "#FDF8EC", border: "#F4C26B", font: "700 28px 'EB Garamond', Georgia, serif"
  });

  // Open illustrated book frame
  const bx = safe.x + 12;
  const by = safe.y + 84;
  const bw = safe.w - 24;
  const bh = safe.h - 104;
  const spineX = bx + bw * 0.5;

  ctx.save();
  ctx.fillStyle = "#FDF8EC";
  ctx.strokeStyle = "#8C6D4F";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.roundRect(bx, by, bw, bh, 12);
  ctx.fill();
  ctx.stroke();

  // Watercolor meadow wash inside right half + spread
  const skyGrad = ctx.createLinearGradient(0, by + 20, 0, by + bh - 20);
  skyGrad.addColorStop(0, "#DCEEF8");
  skyGrad.addColorStop(0.65, "#F6E7C8");
  skyGrad.addColorStop(1, "#C7D8B6");
  ctx.fillStyle = skyGrad;
  ctx.fillRect(bx + 18, by + 18, bw - 36, bh - 36);

  // Rolling painterly hills
  ctx.fillStyle = "#8CB388";
  ctx.beginPath();
  ctx.moveTo(bx + 18, by + bh * 0.66);
  ctx.quadraticCurveTo(bx + bw * 0.5, by + bh * 0.55, bx + bw - 18, by + bh * 0.68);
  ctx.lineTo(bx + bw - 18, by + bh - 18);
  ctx.lineTo(bx + 18, by + bh - 18);
  ctx.closePath();
  ctx.fill();

  // Animated flowing terracotta scarf (continuous wave ripple)
  const charX = spineX + 36;
  const charY = by + bh * 0.59;
  const waveT = t * 5.2;
  ctx.strokeStyle = "#D45D4E";
  ctx.lineCap = "round";
  ctx.lineWidth = 22;
  ctx.beginPath();
  ctx.moveTo(charX - 6, charY - 34);
  for (let i = 1; i <= 10; i++) {
    const sx = charX - 6 - i * 24;
    const sy = charY - 28 + Math.sin(waveT - i * 0.7) * (6 + i * 2.1);
    ctx.lineTo(sx, sy);
  }
  ctx.stroke();

  // Character tunic + head turn (profile look left -> turns toward viewer cleanly)
  ctx.fillStyle = "#3E6B89";
  ctx.beginPath();
  ctx.moveTo(charX - 36, charY + 86);
  ctx.lineTo(charX - 24, charY - 36);
  ctx.lineTo(charX + 26, charY - 36);
  ctx.lineTo(charX + 40, charY + 86);
  ctx.closePath();
  ctx.fill();

  const turnU = easeInOutCubic(prog(t, 1.45, 2.75));
  const headX = charX + 2;
  const headY = charY - 76;
  ctx.fillStyle = "#D99C72";
  ctx.beginPath();
  ctx.arc(headX, headY, 36, 0, Math.PI * 2);
  ctx.fill();

  // Dark swept hair + shifting facial features showing head turn
  ctx.fillStyle = "#2A1F1D";
  ctx.beginPath();
  ctx.arc(headX - lerp(10, 0, turnU), headY - 12, 37, Math.PI * 0.9, Math.PI * 2.1);
  ctx.fill();
  const eyeShift = lerp(-14, 0, turnU);
  ctx.fillStyle = "#1E1915";
  ctx.beginPath();
  ctx.arc(headX - 11 + eyeShift, headY - 2, 4.2, 0, Math.PI * 2);
  ctx.arc(headX + 11 + eyeShift * 0.4, headY - 2, 4.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#8C3D35";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(headX + eyeShift * 0.6, headY + 12, 9, 0.2, Math.PI - 0.2);
  ctx.stroke();

  // Subtle book spine crease
  const crease = ctx.createLinearGradient(spineX - 20, 0, spineX + 20, 0);
  crease.addColorStop(0, "rgba(0,0,0,0)");
  crease.addColorStop(0.5, "rgba(44,32,20,0.18)");
  crease.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = crease;
  ctx.fillRect(spineX - 20, by + 18, 40, bh - 36);

  // Page turn sweep across 0.0..1.35s revealing the scene
  const turnPage = prog(t, 0.0, 1.35);
  if (turnPage < 1) {
    const foldW = lerp(bw * 0.48, 0, easeInOutCubic(turnPage));
    const pageGrad = ctx.createLinearGradient(spineX, 0, spineX + foldW, 0);
    pageGrad.addColorStop(0, "#D5C6AE");
    pageGrad.addColorStop(0.85, "#FAF2E1");
    pageGrad.addColorStop(1, "#C9B99F");
    ctx.fillStyle = pageGrad;
    ctx.beginPath();
    ctx.moveTo(spineX, by + 18);
    ctx.lineTo(spineX + foldW, by + 32);
    ctx.lineTo(spineX + foldW, by + bh - 32);
    ctx.lineTo(spineX, by + bh - 18);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
}
