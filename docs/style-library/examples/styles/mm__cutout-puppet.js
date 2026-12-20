import {
  clamp, lerp, prog, stepTime, drawPaperGrain,
  solveTwoBoneLimb, drawJointedLimb, drawSplitPin,
  evaluateSquashStretch, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/cutout-puppet",
  title: "Paper Cut-out Puppets",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, {
    baseColor: "#F4E9D4",
    speckColor: "rgba(92, 68, 44, 0.08)",
    fibreColor: "rgba(120, 82, 52, 0.07)",
    seed: 202,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "PAPER STAGE · PANCHATANTRA", {
    bg: "#7A2E3B", fg: "#FFF6E6", border: "#F2C14E", font: "800 28px Nunito, sans-serif"
  });

  // Layered paper proscenium stage
  const stageY = safe.y + safe.h * 0.78;
  ctx.save();
  ctx.fillStyle = "#2F5D8C";
  ctx.beginPath();
  ctx.roundRect(safe.x, safe.y + 82, safe.w, safe.h - 90, 20);
  ctx.fill();

  // Layered cutout hills with paper drop shadows
  ctx.shadowColor = "rgba(0,0,0,0.22)";
  ctx.shadowBlur = 14;
  ctx.shadowOffsetY = 8;
  ctx.fillStyle = "#5B8E7D";
  ctx.beginPath();
  ctx.moveTo(safe.x, stageY);
  ctx.quadraticCurveTo(safe.x + safe.w * 0.35, stageY - 170, safe.x + safe.w, stageY - 30);
  ctx.lineTo(safe.x + safe.w, safe.y + safe.h - 8);
  ctx.lineTo(safe.x, safe.y + safe.h - 8);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = "#D4A359";
  ctx.fillRect(safe.x, stageY, safe.w, safe.y + safe.h - stageY - 8);
  ctx.restore();

  // 12fps stepped stop-motion cadence
  const ts = stepTime(t, 12);
  const hopU = prog(ts, 0.9, 2.35);
  const landU = prog(ts, 2.35, 3.15);
  const hopArc = Math.sin(hopU * Math.PI) * 195;
  const { scaleX, scaleY } = evaluateSquashStretch(landU, 0.28);

  const px = lerp(safe.x + 170, safe.cx + 30, clamp(prog(ts, 0.2, 2.35)));
  const py = stageY - hopArc;

  // Ground shadow shrinking on hop height
  const shadowScale = 1 - (hopArc / 260) * 0.55;
  ctx.fillStyle = "rgba(43,43,43,0.25)";
  ctx.beginPath();
  ctx.ellipse(px, stageY + 10, 62 * shadowScale * scaleX, 13 * shadowScale, 0, 0, Math.PI * 2);
  ctx.fill();

  // Pivot puppet body anchored at feet
  ctx.save();
  ctx.translate(px, py);
  ctx.scale(scaleX, scaleY);

  const hipY = -125;
  const legSwing = Math.sin(hopU * Math.PI * 2) * 0.55;
  const armWave = prog(ts, 2.6, 4.3) > 0
    ? -0.9 - Math.sin(prog(ts, 2.6, 4.3) * Math.PI * 6) * 0.45
    : 0.45 * Math.cos(hopU * Math.PI);

  // Legs with split pins
  const legL = solveTwoBoneLimb(-18, hipY, 64, 58, legSwing, 0.35);
  const legR = solveTwoBoneLimb(18, hipY, 64, 58, -legSwing, 0.25);
  drawJointedLimb(ctx, -18, hipY, legL.jointX, legL.jointY, 22, { color: "#A24626", pinColor: "#F2C14E" });
  drawJointedLimb(ctx, legL.jointX, legL.jointY, legL.endX, legL.endY, 18, { color: "#E0703A", pinColor: "#F2C14E" });
  drawJointedLimb(ctx, 18, hipY, legR.jointX, legR.jointY, 22, { color: "#A24626", pinColor: "#F2C14E" });
  drawJointedLimb(ctx, legR.jointX, legR.jointY, legR.endX, legR.endY, 18, { color: "#E0703A", pinColor: "#F2C14E" });

  // Torso cutout
  ctx.save();
  ctx.shadowColor = "rgba(0,0,0,0.22)";
  ctx.shadowBlur = 10;
  ctx.shadowOffsetX = 4;
  ctx.shadowOffsetY = 6;
  ctx.fillStyle = "#E0703A";
  ctx.strokeStyle = "#2B2B2B";
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.roundRect(-40, hipY - 96, 80, 102, 24);
  ctx.fill();
  ctx.shadowColor = "transparent";
  ctx.stroke();

  // Golden waistcloth emblem
  ctx.fillStyle = "#F2C14E";
  ctx.beginPath();
  ctx.roundRect(-30, hipY - 26, 60, 22, 8);
  ctx.fill();
  ctx.restore();

  // Jointed arms
  const shY = hipY - 82;
  const armL = solveTwoBoneLimb(-36, shY, 50, 48, -0.45, -0.35);
  const armR = solveTwoBoneLimb(36, shY, 52, 48, armWave, -0.55);
  drawJointedLimb(ctx, -36, shY, armL.jointX, armL.jointY, 18, { color: "#E0703A" });
  drawJointedLimb(ctx, armL.jointX, armL.jointY, armL.endX, armL.endY, 16, { color: "#F2C14E" });
  drawJointedLimb(ctx, 36, shY, armR.jointX, armR.jointY, 18, { color: "#E0703A" });
  drawJointedLimb(ctx, armR.jointX, armR.jointY, armR.endX, armR.endY, 16, { color: "#F2C14E" });

  // Head + ears + split-pin neck
  ctx.fillStyle = "#E89B62";
  ctx.strokeStyle = "#2B2B2B";
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.arc(0, shY - 52, 44, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#F7E5C8";
  ctx.beginPath();
  ctx.ellipse(0, shY - 40, 28, 22, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#2B2B2B";
  ctx.beginPath();
  ctx.arc(-13, shY - 56, 5, 0, Math.PI * 2);
  ctx.arc(13, shY - 56, 5, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(0, shY - 38, 12, 0.2, Math.PI - 0.2);
  ctx.stroke();
  drawSplitPin(ctx, 0, shY - 12, 6, "#F2C14E", "#2B2B2B");

  ctx.restore();
}
