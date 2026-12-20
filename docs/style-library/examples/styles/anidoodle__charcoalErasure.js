import {
  clamp, lerp, prog, easeInOutCubic, drawPaperGrain, drawPolylineProgress, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "anidoodle/charcoalErasure",
  title: "Charcoal, erased and redrawn",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  // Seeded toothy rag paper remains 100% preserved across the entire clip
  drawPaperGrain(ctx, w, h, {
    baseColor: "#EFE9DC",
    speckColor: "rgba(43, 40, 37, 0.11)",
    fibreColor: "rgba(68, 62, 54, 0.09)",
    speckCount: 540,
    fibreCount: 120,
    seed: 555,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "CHARCOAL · ERASE & REDRAW", {
    bg: "#2B2825", fg: "#EFE9DC", border: "#9E978E", font: "700 28px Georgia, serif"
  });

  const cx = safe.cx;
  const baseY = safe.y + safe.h * 0.78;
  const eraseU = prog(t, 1.05, 2.25);
  const redrawU = prog(t, 2.35, 3.85);

  // Permanent marble columns (never erased)
  ctx.strokeStyle = "#2B2825";
  ctx.lineWidth = 10;
  ctx.lineCap = "round";
  for (const colX of [cx - 170, cx + 170]) {
    ctx.beginPath();
    ctx.moveTo(colX, baseY);
    ctx.lineTo(colX, baseY - 260);
    ctx.stroke();
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(colX - 8, baseY - 12);
    ctx.lineTo(colX - 8, baseY - 248);
    ctx.stroke();
    ctx.lineWidth = 10;
  }
  ctx.beginPath();
  ctx.moveTo(cx - 230, baseY);
  ctx.lineTo(cx + 230, baseY);
  ctx.stroke();

  // Feature 1: Flat Roman lintel that gets selectively erased leaving pure paper grain behind
  const oldAlpha = 1 - eraseU;
  if (oldAlpha > 0.01) {
    ctx.save();
    ctx.globalAlpha = oldAlpha;
    ctx.strokeStyle = "rgba(43, 40, 37, 0.9)";
    ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.moveTo(cx - 190, baseY - 264);
    ctx.lineTo(cx + 190, baseY - 264);
    ctx.moveTo(cx - 170, baseY - 310);
    ctx.lineTo(cx + 170, baseY - 310);
    ctx.stroke();
    // Subtle charcoal smudge while erasing
    if (eraseU > 0.05) {
      ctx.fillStyle = "rgba(43, 40, 37, 0.14)";
      ctx.fillRect(cx - 195, baseY - 322, 390, 74);
    }
    ctx.restore();
  }

  // Sweeping putty eraser passing cleanly over ONLY the roof lintel zone
  if (eraseU > 0.01 && eraseU < 0.99) {
    const ex = lerp(cx - 200, cx + 200, easeInOutCubic(eraseU));
    const ey = baseY - 285 + Math.sin(eraseU * Math.PI * 5) * 14;
    ctx.save();
    ctx.translate(ex, ey);
    ctx.rotate(-0.22);
    ctx.fillStyle = "#D8A6A1";
    ctx.strokeStyle = "#2B2825";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.roundRect(-28, -16, 56, 32, 6);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  // Feature 2: Redrawn Gothic pointed vault arch directly onto the same preserved rag paper
  if (redrawU > 0.01) {
    const leftRib = [
      [cx - 172, baseY - 260],
      [cx - 145, baseY - 355],
      [cx - 75, baseY - 430],
      [cx, baseY - 472],
    ];
    const rightRib = [
      [cx, baseY - 472],
      [cx + 75, baseY - 430],
      [cx + 145, baseY - 355],
      [cx + 172, baseY - 260],
    ];
    const head1 = drawPolylineProgress(ctx, leftRib, clamp(redrawU * 1.9), {
      color: "#2B2825", width: 11, jitterAmp: 4.5, seed: 77
    });
    const head2 = drawPolylineProgress(ctx, rightRib, clamp((redrawU - 0.45) * 1.9), {
      color: "#2B2825", width: 11, jitterAmp: 4.5, seed: 88
    });
    const tip = head2 || head1;
    if (tip && redrawU < 0.98) {
      // Charcoal stick drawing tip
      ctx.fillStyle = "#1E1C1A";
      ctx.beginPath();
      ctx.moveTo(tip[0], tip[1]);
      ctx.lineTo(tip[0] + 28, tip[1] - 46);
      ctx.lineTo(tip[0] + 40, tip[1] - 38);
      ctx.closePath();
      ctx.fill();
    }
  }
}
