import {
  clamp, lerp, prog, easeInOutCubic, drawPaperGrain, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "motionforge/nature-field-notes",
  title: "Nature Field Notes",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, {
    baseColor: "#F4EFE2",
    speckColor: "rgba(68, 52, 34, 0.08)",
    seed: 912,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "FIELD NOTES · WING VENATION", {
    bg: "#264638", fg: "#F4EFE2", border: "#95A879", font: "700 28px 'EB Garamond', Georgia, serif"
  });

  const zoomU = easeInOutCubic(prog(t, 0.85, 2.35));
  const pinU = prog(t, 2.35, 3.6);

  // Full monarch / butterfly wing specimen anchored cleanly on left
  const specCx = safe.x + 210;
  const specCy = safe.cy - 20;

  ctx.save();
  ctx.fillStyle = "#D97434";
  ctx.strokeStyle = "#2A241E";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.ellipse(specCx - 54, specCy - 45, 76, 52, -0.35, 0, Math.PI * 2);
  ctx.ellipse(specCx + 54, specCy - 45, 76, 52, 0.35, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Specimen body
  ctx.fillStyle = "#2A241E";
  ctx.beginPath();
  ctx.roundRect(specCx - 10, specCy - 88, 20, 145, 10);
  ctx.fill();

  // Exact vein cell feature anchor on right forewing
  const featX = specCx + 68;
  const featY = specCy - 52;
  ctx.strokeStyle = "#2A241E";
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(specCx + 10, specCy - 45);
  ctx.lineTo(featX, featY);
  ctx.lineTo(featX + 42, featY - 12);
  ctx.stroke();

  // Moving botanical loupe lens inspecting that exact wing vein cell
  const loupeX = lerp(safe.cx, featX, zoomU);
  const loupeY = lerp(safe.y + 180, featY, zoomU);
  ctx.strokeStyle = "#264638";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.arc(loupeX, loupeY, 36, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();

  // Detail inset + leader pinning observation to the exact inspected wing vein
  if (zoomU > 0.25) {
    const detX = safe.x + 280;
    const detY = safe.cy + 145;
    const detW = safe.w - 295;
    const detH = 220;

    ctx.save();
    ctx.globalAlpha = clamp((zoomU - 0.2) / 0.8);
    ctx.fillStyle = "#FFFFFF";
    ctx.strokeStyle = "#264638";
    ctx.lineWidth = 4;
    ctx.fillRect(detX, detY, detW, detH);
    ctx.strokeRect(detX, detY, detW, detH);

    // Magnified hexagonal iridescent scale rows inside inset
    for (let rx = 0; rx < 6; rx++) {
      for (let ry = 0; ry < 3; ry++) {
        ctx.fillStyle = (rx + ry) % 2 === 0 ? "#D97434" : "#E8A252";
        ctx.fillRect(detX + 26 + rx * 64, detY + 26 + ry * 36, 54, 28);
      }
    }

    ctx.fillStyle = "#2A241E";
    ctx.font = "700 28px 'EB Garamond', Georgia, serif";
    ctx.textAlign = "left";
    ctx.fillText("OBS #04: Micro-scale vein rib", detX + 20, detY + detH - 22);
    ctx.restore();

    if (pinU > 0.05) {
      const lx = lerp(featX, detX + 24, pinU);
      const ly = lerp(featY, detY, pinU);
      ctx.strokeStyle = "#C83E2B";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(featX, featY);
      ctx.lineTo(lx, ly);
      ctx.stroke();
      ctx.fillStyle = "#C83E2B";
      ctx.beginPath();
      ctx.arc(featX, featY, 9, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}
