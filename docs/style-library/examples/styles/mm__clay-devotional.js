import {
  prog, stepTime, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/clay-devotional",
  title: "Claymation Story",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#F0E4D2";
  ctx.fillRect(0, 0, w, h);

  // Soft overhead studio diorama lighting
  const halo = ctx.createRadialGradient(safe.cx, safe.cy - 40, 30, safe.cx, safe.cy + 30, 480);
  halo.addColorStop(0, "#FFF9EE");
  halo.addColorStop(1, "#D9C3A3");
  ctx.fillStyle = halo;
  ctx.fillRect(safe.x, safe.y + 80, safe.w, safe.h - 90);

  // Sculpted clay pedestal
  const tableY = safe.y + safe.h * 0.78;
  ctx.fillStyle = "#8C583A";
  ctx.fillRect(safe.x + 20, tableY, safe.w - 40, safe.y + safe.h - tableY - 12);

  // Strictly stepped on-twos clay cadence (12 fps)
  const ts = stepTime(t, 12);
  const frameStep = Math.floor(ts * 12);
  const poseIdx = Math.min(3, Math.floor(prog(ts, 0, dur) * 4));
  const mouthShapes = ["closed", "openO", "wideE", "openO", "smile", "openO", "closed"];
  const mouth = mouthShapes[Math.floor(ts * 3.8) % mouthShapes.length];
  const poseTilts = [-0.08, 0.04, 0.11, 0.0];
  const armRises = [0.2, -0.35, -0.65, -0.25];

  const cx = safe.cx;
  const cy = tableY;

  ctx.fillStyle = "rgba(70, 44, 24, 0.25)";
  ctx.beginPath();
  ctx.ellipse(cx, cy + 12, 94, 18, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(poseTilts[poseIdx]);

  // Rounded clay shawl & torso with subtle specular shading
  const bodyGrad = ctx.createRadialGradient(-24, -150, 12, 0, -110, 140);
  bodyGrad.addColorStop(0, "#E36A53");
  bodyGrad.addColorStop(1, "#A83B28");
  ctx.fillStyle = bodyGrad;
  ctx.beginPath();
  ctx.roundRect(-78, -210, 156, 210, 58);
  ctx.fill();

  // Clay arm stepping into blessing gesture
  ctx.save();
  ctx.translate(64, -160);
  ctx.rotate(armRises[poseIdx]);
  ctx.fillStyle = "#DDA074";
  ctx.beginPath();
  ctx.roundRect(-18, -10, 44, 108, 22);
  ctx.fill();
  ctx.restore();

  // Sculpted clay head + stepped texture band subtly nudged per clay frame
  const headGrad = ctx.createRadialGradient(-26, -290, 14, 0, -270, 92);
  headGrad.addColorStop(0, "#F2BA8E");
  headGrad.addColorStop(1, "#C47D4E");
  ctx.fillStyle = headGrad;
  ctx.beginPath();
  ctx.arc(0, -270, 74, 0, Math.PI * 2);
  ctx.fill();

  // Thumbprint clay texture crescent shifting per stepped frame
  ctx.strokeStyle = "rgba(255,255,255,0.18)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(-28 + (frameStep % 3) * 2, -292, 22, 0.2, 2.2);
  ctx.stroke();

  // Stepped clay ball eyes
  ctx.fillStyle = "#2E211B";
  ctx.beginPath();
  ctx.arc(-24, -280, 9, 0, Math.PI * 2);
  ctx.arc(24, -280, 9, 0, Math.PI * 2);
  ctx.fill();

  // Distinct clay mouth disc replacements for spoken beat
  ctx.fillStyle = "#5C1B1B";
  ctx.strokeStyle = "#F5D0B8";
  ctx.lineWidth = 3;
  ctx.beginPath();
  if (mouth === "openO") {
    ctx.arc(0, -242, 13, 0, Math.PI * 2);
    ctx.fill();
  } else if (mouth === "wideE") {
    ctx.ellipse(0, -242, 22, 10, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (mouth === "smile") {
    ctx.lineWidth = 6;
    ctx.strokeStyle = "#5C1B1B";
    ctx.arc(0, -248, 18, 0.2, Math.PI - 0.2);
    ctx.stroke();
  } else {
    ctx.fillRect(-14, -244, 28, 5);
  }
  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "CLAYMATION · 12FPS ON TWOS", {
    bg: "#613C24", fg: "#FFF6E8", border: "#E36A53", font: "800 28px Nunito, sans-serif"
  });
}
