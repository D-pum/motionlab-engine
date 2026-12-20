import {
  clamp, lerp, prog, stepTime, drawPaperGrain, drawScrollFrame,
  evaluateWalkCycle, solveTwoBoneLimb, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/folk-scroll",
  title: "Painted Scroll Folklore",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, { baseColor: "#24130D", speckColor: "rgba(255,220,160,0.08)", seed: 101 });

  // Full-bleed Rajasthani lotus tapestry background bands
  ctx.fillStyle = "#361810";
  ctx.fillRect(0, 0, w, 240);
  ctx.fillRect(0, 1400, w, h - 1400);
  ctx.strokeStyle = "rgba(221, 168, 46, 0.25)";
  ctx.lineWidth = 3;
  for (let lx = 60; lx < w; lx += 120) {
    ctx.beginPath(); ctx.arc(lx, 120, 42, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(lx, 1620, 56, 0, Math.PI * 2); ctx.stroke();
  }

  // Header badge in safe zone
  drawBadge(ctx, safe.x, safe.y, params.label || "PHAD SCROLL · PABUJI TALE", {
    bg: "#2D150E", fg: "#F5EBD6", border: "#DDA82E", font: "700 28px Georgia, serif"
  });

  // Unroll scroll from center while keeping outer carved border locked
  const open = prog(t, 0.0, 1.35);
  const frameX = safe.x + 14;
  const frameY = safe.y + 84;
  const frameW = safe.w - 28;
  const frameH = safe.h - 102;

  const inner = drawScrollFrame(ctx, frameX, frameY, frameW, frameH, open, {
    paperColor: "#F5EBD6",
    borderColor: "#B8321F",
    goldColor: "#DDA82E",
    rollerColor: "#4A2511",
    fixedBorder: true,
  });

  if (inner.w < 40) return;

  ctx.save();
  ctx.beginPath();
  ctx.rect(inner.x, inner.y, inner.w, inner.h);
  ctx.clip();

  // Warm parchment motifs & horizon ground plane
  const groundY = inner.y + inner.h * 0.72;
  ctx.fillStyle = "#E5CFA2";
  ctx.fillRect(inner.x, inner.y, inner.w, inner.h * 0.14);
  ctx.strokeStyle = "#B8321F";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(inner.x, inner.y + inner.h * 0.14);
  ctx.lineTo(inner.x + inner.w, inner.y + inner.h * 0.14);
  ctx.stroke();

  // Sun medallion + Phad folk tree motifs
  const sunX = inner.x + inner.w * 0.82;
  const sunY = inner.y + inner.h * 0.28;
  ctx.fillStyle = "#DDA82E";
  ctx.beginPath();
  ctx.arc(sunX, sunY, 38, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#1E1915";
  ctx.lineWidth = 3;
  ctx.stroke();

  const treeX = inner.x + inner.w * 0.18;
  ctx.fillStyle = "#3E6B48";
  ctx.beginPath();
  ctx.arc(treeX, groundY - 120, 48, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#4A2511";
  ctx.fillRect(treeX - 8, groundY - 76, 16, 76);

  // Ground line
  ctx.fillStyle = "#D4B883";
  ctx.fillRect(inner.x, groundY, inner.w, inner.y + inner.h - groundY);
  ctx.strokeStyle = "#1E1915";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(inner.x, groundY);
  ctx.lineTo(inner.x + inner.w, groundY);
  ctx.stroke();

  // Articulated 24fps stepped walking folk hero inside revealed scroll
  const ts = stepTime(t, 24);
  const walkU = prog(ts, 0.75, 4.3);
  const charX = lerp(inner.x + 80, inner.x + inner.w - 110, walkU);
  const phase = (walkU * 3.4) % 1;
  const cycle = evaluateWalkCycle(phase, { stride: 0.48, kneeBend: 0.52, bobPx: 7 });
  const hipX = charX;
  const hipY = groundY - 122 + cycle.bodyBob;

  // Ground contact shadow
  ctx.fillStyle = "rgba(30, 25, 21, 0.22)";
  ctx.beginPath();
  ctx.ellipse(charX, groundY + 6, 44, 10, 0, 0, Math.PI * 2);
  ctx.fill();

  const drawFolkLeg = (hipAng, kneeAng, fill) => {
    const leg = solveTwoBoneLimb(hipX, hipY, 64, 62, hipAng, kneeAng);
    ctx.strokeStyle = "#1E1915";
    ctx.lineCap = "round";
    ctx.lineWidth = 17;
    ctx.beginPath();
    ctx.moveTo(hipX, hipY);
    ctx.lineTo(leg.jointX, leg.jointY);
    ctx.lineTo(leg.endX, Math.min(groundY, leg.endY));
    ctx.stroke();
    ctx.strokeStyle = fill;
    ctx.lineWidth = 10;
    ctx.stroke();
  };

  // Back leg & arm
  drawFolkLeg(cycle.rightHip, cycle.rightKnee, "#8E281B");

  const shoulderX = hipX + 2;
  const shoulderY = hipY - 76;
  const backArm = solveTwoBoneLimb(shoulderX, shoulderY, 46, 44, -cycle.armSwing, 0.45);
  ctx.strokeStyle = "#1E1915";
  ctx.lineWidth = 12;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(shoulderX, shoulderY);
  ctx.lineTo(backArm.jointX, backArm.jointY);
  ctx.lineTo(backArm.endX, backArm.endY);
  ctx.stroke();

  // Dhoti & ornate Phad tunic
  ctx.fillStyle = "#B8321F";
  ctx.strokeStyle = "#1E1915";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(shoulderX - 24, shoulderY - 8);
  ctx.lineTo(shoulderX + 26, shoulderY - 8);
  ctx.lineTo(hipX + 34, hipY + 12);
  ctx.lineTo(hipX - 30, hipY + 12);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Front leg
  drawFolkLeg(cycle.leftHip, cycle.leftKnee, "#E4B23E");

  // Head + Rajasthan turban + curved mustache
  const headX = shoulderX + 4;
  const headY = shoulderY - 36;
  ctx.fillStyle = "#E8B788";
  ctx.beginPath();
  ctx.arc(headX, headY, 24, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Profile eye & mustache
  ctx.fillStyle = "#1E1915";
  ctx.beginPath();
  ctx.arc(headX + 10, headY - 4, 3.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.moveTo(headX + 4, headY + 7);
  ctx.quadraticCurveTo(headX + 20, headY + 12, headX + 22, headY + 3);
  ctx.stroke();

  // Crimson & gold layered turban
  ctx.fillStyle = "#C93320";
  ctx.beginPath();
  ctx.ellipse(headX - 4, headY - 18, 30, 17, -0.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#DDA82E";
  ctx.beginPath();
  ctx.arc(headX + 12, headY - 22, 8, 0, Math.PI * 2);
  ctx.fill();

  // Front arm carrying brass lance/staff
  const frontArm = solveTwoBoneLimb(shoulderX, shoulderY, 46, 44, cycle.armSwing, 0.55);
  ctx.strokeStyle = "#1E1915";
  ctx.lineWidth = 13;
  ctx.beginPath();
  ctx.moveTo(shoulderX, shoulderY);
  ctx.lineTo(frontArm.jointX, frontArm.jointY);
  ctx.lineTo(frontArm.endX, frontArm.endY);
  ctx.stroke();
  ctx.strokeStyle = "#F0BA49";
  ctx.lineWidth = 7;
  ctx.stroke();

  // Tall folk spear
  ctx.strokeStyle = "#3E2314";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(frontArm.endX - 6, frontArm.endY + 70);
  ctx.lineTo(frontArm.endX + 14, frontArm.endY - 115);
  ctx.stroke();

  ctx.restore();
}
