import {
  clamp, lerp, prog, easeInOutCubic, drawPaperGrain, drawPolylineProgress, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/colored-pencil",
  title: "Colored-Pencil Science Illustration",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, {
    baseColor: "#F6F2E8",
    speckColor: "rgba(92, 74, 52, 0.08)",
    fibreColor: "rgba(120, 96, 68, 0.08)",
    seed: 112,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "SOIL HORIZON · ROOT CUTAWAY", {
    bg: "#2A2622", fg: "#F6F2E8", border: "#5E8B4A", font: "700 28px 'EB Garamond', Georgia, serif"
  });

  const bx = safe.x + 18;
  const groundY = safe.cy - 10;
  const sliceU = easeInOutCubic(prog(t, 0.85, 2.35));
  const rootU = prog(t, 1.55, 3.85);

  // Colored pencil leaf stem above ground (always physical textbook look)
  const stemX = safe.cx - 40;
  ctx.strokeStyle = "#487638";
  ctx.lineWidth = 11;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(stemX, groundY + 4);
  ctx.quadraticCurveTo(stemX + 12, groundY - 110, stemX + 4, groundY - 210);
  ctx.stroke();

  // Pencil-hatched leaves
  for (const [lx, ly, ang] of [[stemX - 48, groundY - 125, -0.5], [stemX + 54, groundY - 150, 0.45]]) {
    ctx.save();
    ctx.translate(lx, ly);
    ctx.rotate(ang);
    ctx.fillStyle = "rgba(94, 139, 74, 0.86)";
    ctx.strokeStyle = "#2A2622";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.ellipse(0, 0, 58, 22, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  // Soil block cutaway reveal: intact surface mound peels back from left to expose cross-section strata
  const slabW = safe.w - 36;
  const slabH = 330;
  const coverW = lerp(slabW, 24, sliceU);

  // Exposed cutaway geological strata inside slab
  const strata = [
    ["O-HORIZON (HUMUS)", 0, 72, "#7C5234"],
    ["A-HORIZON (MINERAL)", 72, 118, "#A8663B"],
    ["C-HORIZON (SUBSOIL)", 190, 140, "#7A828C"],
  ];
  strata.forEach(([label, dy, dh, col]) => {
    ctx.fillStyle = col;
    ctx.fillRect(bx, groundY + dy, slabW, dh);
    // Directional colored-pencil crosshatching strokes
    ctx.strokeStyle = "rgba(42, 38, 34, 0.20)";
    ctx.lineWidth = 2;
    for (let sx = bx + 8; sx < bx + slabW - 8; sx += 14) {
      ctx.beginPath();
      ctx.moveTo(sx, groundY + dy + 6);
      ctx.lineTo(sx - 8, groundY + dy + dh - 6);
      ctx.stroke();
    }
    if (sliceU > 0.55) {
      ctx.fillStyle = "#F6F2E8";
      ctx.font = "700 28px 'IBM Plex Mono', monospace";
      ctx.textAlign = "right";
      ctx.fillText(label, bx + slabW - 18, groundY + dy + dh * 0.55);
    }
  });

  // Progressive branching colored-pencil root network inside exposed cutaway
  const rootPaths = [
    [[stemX, groundY + 4], [stemX - 18, groundY + 90], [stemX - 64, groundY + 185], [stemX - 96, groundY + 285]],
    [[stemX, groundY + 6], [stemX + 26, groundY + 115], [stemX + 54, groundY + 215], [stemX + 24, groundY + 305]],
    [[stemX - 18, groundY + 90], [stemX + 18, groundY + 145], [stemX - 12, groundY + 245]],
  ];
  rootPaths.forEach((pts, idx) => {
    drawPolylineProgress(ctx, pts, clamp((rootU - idx * 0.12) / 0.88), {
      color: "#F0DFC2", width: 7, jitterAmp: 2.5, seed: 30 + idx
    });
  });

  // Intact outer topsoil slice peeling right-to-left or rolling open smoothly
  if (coverW > 30) {
    ctx.fillStyle = "#6B4F37";
    ctx.fillRect(bx + (slabW - coverW), groundY, coverW, slabH);
    ctx.strokeStyle = "#2A2622";
    ctx.lineWidth = 4;
    ctx.strokeRect(bx + (slabW - coverW), groundY, coverW, slabH);
  }
}
