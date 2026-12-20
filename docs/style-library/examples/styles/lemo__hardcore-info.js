import {
  lerp, prog, easeInOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/hardcore-info",
  title: "Line-Art Cutaway",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#ECEAE4";
  ctx.fillRect(0, 0, w, h);

  // Blueprint rules
  ctx.strokeStyle = "rgba(22, 27, 36, 0.09)";
  ctx.lineWidth = 1.5;
  for (let gx = safe.x; gx <= safe.x + safe.w; gx += 46) {
    ctx.beginPath(); ctx.moveTo(gx, safe.y); ctx.lineTo(gx, safe.y + safe.h); ctx.stroke();
  }

  drawBadge(ctx, safe.x, safe.y, params.label || "CUTAWAY · CYLINDER MECHANISM", {
    bg: "#161B24", fg: "#ECEAE4", border: "#E0442E", font: "700 28px 'IBM Plex Mono', monospace"
  });

  // Stationary steel housing outline (remains completely locked!)
  const cx = safe.cx;
  const shellW = 300;
  const shellH = 520;
  const shellX = cx - shellW * 0.5;
  const shellY = safe.y + 110;

  ctx.fillStyle = "#D4D2CA";
  ctx.strokeStyle = "#161B24";
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.roundRect(shellX, shellY, shellW, shellH, 24);
  ctx.fill();
  ctx.stroke();

  // Animated cutaway aperture exposing interior reciprocating crank & piston
  const peelU = easeInOutCubic(prog(t, 0.25, 1.35));
  const winW = lerp(0, shellW - 54, peelU);
  const winH = shellH - 76;
  const winX = cx - winW * 0.5;
  const winY = shellY + 38;

  if (winW > 10) {
    ctx.save();
    ctx.beginPath();
    ctx.roundRect(winX, winY, winW, winH, 14);
    ctx.fillStyle = "#1D2430";
    ctx.fill();
    ctx.clip();

    // Reciprocating crank mechanics inside fixed shell
    const theta = t * 5.2;
    const crankCx = cx;
    const crankCy = winY + winH - 110;
    const crankR = 64;
    const pinX = crankCx + Math.cos(theta) * crankR;
    const pinY = crankCy + Math.sin(theta) * crankR;
    const rodLen = 190;
    const pistonY = pinY - Math.sqrt(Math.max(100, rodLen * rodLen - (pinX - cx) * (pinX - cx)));

    // Crank flywheel
    ctx.fillStyle = "#48556A";
    ctx.beginPath();
    ctx.arc(crankCx, crankCy, 86, 0, Math.PI * 2);
    ctx.fill();

    // Connecting rod
    ctx.strokeStyle = "#E8BA46";
    ctx.lineWidth = 18;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(pinX, pinY);
    ctx.lineTo(cx, pistonY);
    ctx.stroke();

    // Crimson reciprocating piston head
    ctx.fillStyle = "#E0442E";
    ctx.fillRect(cx - 78, pistonY - 46, 156, 76);
    ctx.strokeStyle = "#ECEAE4";
    ctx.lineWidth = 4;
    ctx.strokeRect(cx - 78, pistonY - 46, 156, 76);

    ctx.restore();
    ctx.strokeStyle = "#1D6FA3";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.roundRect(winX, winY, winW, winH, 14);
    ctx.stroke();
  }
}
