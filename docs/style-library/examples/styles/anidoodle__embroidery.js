import {
  clamp, lerp, drawTextileWeave, drawStitchedPath, prog, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "anidoodle/embroidery",
  title: "Hand embroidery",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawTextileWeave(ctx, w, h, {
    baseColor: "#DFD4C0",
    warpColor: "rgba(92, 72, 46, 0.085)",
    weftColor: "rgba(255, 250, 240, 0.16)",
    spacing: 7,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "EMBROIDERY · CHAIN STITCH", {
    bg: "#2D4F4A", fg: "#F5EFE4", border: "#C9A56D", font: "700 28px Georgia, serif"
  });

  const cx = safe.cx;
  const cy = safe.cy + 45;
  const hoopR = Math.min(safe.w * 0.45, 315);

  // Wooden circular embroidery hoop + brass tension screw
  ctx.fillStyle = "#C9A56D";
  ctx.fillRect(cx - 28, cy - hoopR - 46, 56, 36);
  ctx.strokeStyle = "#8B6A3E";
  ctx.lineWidth = 4;
  ctx.strokeRect(cx - 28, cy - hoopR - 46, 56, 36);

  ctx.strokeStyle = "#A47B46";
  ctx.lineWidth = 24;
  ctx.beginPath();
  ctx.arc(cx, cy, hoopR, 0, Math.PI * 2);
  ctx.stroke();
  ctx.strokeStyle = "#E2C18B";
  ctx.lineWidth = 8;
  ctx.stroke();

  // Inner taut linen
  ctx.fillStyle = "#F3ECDD";
  ctx.beginPath();
  ctx.arc(cx, cy, hoopR - 12, 0, Math.PI * 2);
  ctx.fill();

  const stem = [
    [cx, cy + 210], [cx - 14, cy + 95], [cx + 12, cy - 15], [cx, cy - 95]
  ];
  const leafL = [
    [cx - 10, cy + 75], [cx - 125, cy + 35], [cx - 150, cy - 35], [cx - 48, cy - 5], [cx - 10, cy + 75]
  ];
  const leafR = [
    [cx + 10, cy + 25], [cx + 128, cy - 15], [cx + 150, cy - 82], [cx + 46, cy - 46], [cx + 10, cy + 25]
  ];
  const bloomOuter = [
    [cx, cy - 95], [cx - 115, cy - 145], [cx - 65, cy - 235], [cx, cy - 175],
    [cx + 65, cy - 235], [cx + 115, cy - 145], [cx, cy - 95]
  ];
  const ringBorder = [];
  for (let i = 0; i <= 24; i++) {
    const a = -Math.PI * 0.5 + (i / 24) * Math.PI * 2;
    ringBorder.push([cx + Math.cos(a) * (hoopR - 46), cy + Math.sin(a) * (hoopR - 46)]);
  }

  const uRing = prog(t, 0.0, 2.8);
  const uStem = prog(t, 0.25, 1.45);
  const uLeafL = prog(t, 1.0, 2.25);
  const uLeafR = prog(t, 1.65, 2.85);
  const uBloom = prog(t, 2.35, 4.1);

  drawStitchedPath(ctx, ringBorder, uRing, { color: "#1E4B6E", highlight: "#93C5FD", stitchLen: 18, gapLen: 9, width: 9 });
  drawStitchedPath(ctx, stem, uStem, { color: "#2D6A4F", highlight: "#95D5B2", stitchLen: 18, gapLen: 8, width: 12 });
  drawStitchedPath(ctx, leafL, uLeafL, { color: "#2D6A4F", highlight: "#95D5B2", stitchLen: 16, gapLen: 7, width: 11 });
  drawStitchedPath(ctx, leafR, uLeafR, { color: "#2D6A4F", highlight: "#95D5B2", stitchLen: 16, gapLen: 7, width: 11 });

  // Progressive satin-stitched blossom center fill
  if (uBloom > 0.25) {
    ctx.save();
    ctx.globalAlpha = clamp((uBloom - 0.25) / 0.55);
    ctx.fillStyle = "#C9483B";
    ctx.beginPath();
    ctx.arc(cx, cy - 155, 58, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#E8B73B";
    ctx.beginPath();
    ctx.arc(cx, cy - 155, 22, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  drawStitchedPath(ctx, bloomOuter, uBloom, { color: "#B83227", highlight: "#F7D9C4", stitchLen: 16, gapLen: 7, width: 12 });

  // Travelling needle & crimson thread tail at active stitch head
  let tip = bloomOuter[Math.min(bloomOuter.length - 1, Math.floor(uBloom * (bloomOuter.length - 1)))];
  if (uBloom < 0.05) {
    tip = [lerp(cx - 20, cx + 10, uStem), lerp(cy + 200, cy - 90, uStem)];
  }
  if (tip && uBloom < 0.98) {
    ctx.strokeStyle = "#B83227";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(tip[0], tip[1]);
    ctx.quadraticCurveTo(tip[0] + 65, tip[1] - 25, tip[0] + 45, tip[1] - 85);
    ctx.stroke();
    ctx.strokeStyle = "#E2E8F0";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(tip[0] + 10, tip[1] - 18);
    ctx.lineTo(tip[0] + 45, tip[1] - 85);
    ctx.stroke();
  }
}
