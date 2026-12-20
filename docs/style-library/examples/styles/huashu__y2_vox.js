import {
  clamp, lerp, prog, easeOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "huashu/y2_vox",
  title: "Vox Grammar",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#FAF9F5";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "VOX BRIEF · SOURCE & DATA", {
    bg: "#181818", fg: "#F7D117", border: "#181818", font: "800 28px Montserrat, sans-serif"
  });

  const clipU = easeOutCubic(prog(t, 0.0, 0.9));
  const markU = prog(t, 0.95, 2.05);
  const linkU = prog(t, 1.95, 3.25);

  // Stage 1: Attributed clipping card
  const cx = safe.x;
  const cy = safe.y + 92;
  const cw = safe.w;
  const ch = 225;

  ctx.save();
  ctx.globalAlpha = clipU;
  ctx.fillStyle = "#FFFFFF";
  ctx.strokeStyle = "#181818";
  ctx.lineWidth = 4;
  ctx.fillRect(cx, cy, cw, ch);
  ctx.strokeRect(cx, cy, cw, ch);

  ctx.fillStyle = "#525866";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "left";
  ctx.fillText("GRID AUDIT BULLETIN · PAGE 14", cx + 22, cy + 44);

  // Yellow Vox highlighter band scrubbing across exact factual claim
  const hlX = cx + 18;
  const hlY = cy + 78;
  const hlW = (cw - 36) * clamp(markU);
  if (hlW > 2) {
    ctx.fillStyle = "#F7D117";
    ctx.fillRect(hlX, hlY, hlW, 46);
  }

  ctx.fillStyle = "#181818";
  ctx.font = "800 32px Georgia, serif";
  ctx.fillText("Peak cooling demand doubled in 5 yrs", cx + 22, cy + 112);
  ctx.font = "500 28px Inter, sans-serif";
  ctx.fillText("Verified utility load report (2019–2024)", cx + 22, cy + 178);
  ctx.restore();

  // Stage 2: Comparison bar chart directly below clipping
  const diagX = safe.x;
  const diagY = cy + ch + 115;
  const diagW = safe.w;
  const diagH = 385;

  ctx.fillStyle = "#FFFFFF";
  ctx.strokeStyle = "#181818";
  ctx.lineWidth = 3;
  ctx.fillRect(diagX, diagY, diagW, diagH);
  ctx.strokeRect(diagX, diagY, diagW, diagH);

  const bar1H = 115;
  const bar2H = 230;
  const bBaseY = diagY + diagH - 65;

  ctx.fillStyle = "#94A3B8";
  ctx.fillRect(diagX + 120, bBaseY - bar1H, 140, bar1H);
  ctx.fillStyle = linkU > 0.7 ? "#D93829" : "#2563EB";
  ctx.fillRect(diagX + diagW - 260, bBaseY - bar2H, 140, bar2H);

  ctx.fillStyle = "#181818";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "center";
  ctx.fillText("2019 (1.0×)", diagX + 190, bBaseY + 42);
  ctx.fillText("2024 (2.0×)", diagX + diagW - 190, bBaseY + 42);

  // Red thread linking highlighted claim directly to the 2.0x column!
  if (linkU > 0.02) {
    const startX = cx + cw - 120;
    const startY = hlY + 46;
    const endX = diagX + diagW - 190;
    const endY = bBaseY - bar2H - 12;
    const curX = lerp(startX, endX, easeOutCubic(linkU));
    const curY = lerp(startY, endY, easeOutCubic(linkU));
    ctx.strokeStyle = "#D93829";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(startX, startY);
    ctx.lineTo(curX, curY);
    ctx.stroke();

    if (linkU > 0.85) {
      ctx.fillStyle = "#D93829";
      ctx.beginPath();
      ctx.arc(endX, endY, 12, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}
