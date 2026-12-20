import {
  clamp, lerp, prog, drawRadarSweep, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/dark-documentary",
  title: "Radar Sweep Documentary",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#0A0D12";
  ctx.fillRect(0, 0, w, h);

  // Faint dossier coordinate grid
  ctx.strokeStyle = "rgba(86, 214, 240, 0.08)";
  ctx.lineWidth = 1;
  for (let gx = safe.x; gx <= safe.x + safe.w; gx += 44) {
    ctx.beginPath(); ctx.moveTo(gx, safe.y); ctx.lineTo(gx, safe.y + safe.h); ctx.stroke();
  }
  for (let gy = safe.y; gy <= safe.y + safe.h; gy += 44) {
    ctx.beginPath(); ctx.moveTo(safe.x, gy); ctx.lineTo(safe.x + safe.w, gy); ctx.stroke();
  }

  drawBadge(ctx, safe.x, safe.y, params.label || "RADAR RECON · SECTOR 04", {
    bg: "#121821", fg: "#56D6F0", border: "#56D6F0", font: "700 28px 'IBM Plex Mono', monospace"
  });

  const cx = safe.cx;
  const cy = safe.cy + 18;
  const radius = Math.min(safe.w * 0.44, 305);

  //Sweep rotates cleanly from -2.1 rad past clue angle +0.55 rad (~1.6s) through 4.5s
  const startAng = -2.1;
  const clueAng = 0.55;
  const sweepAng = startAng + prog(t, 0.0, 4.3) * (Math.PI * 1.65);

  // Clue location at (clueAng, 0.64 * radius)
  const clueX = cx + Math.cos(clueAng) * radius * 0.64;
  const clueY = cy + Math.sin(clueAng) * radius * 0.64;
  const hitTime = ((clueAng - startAng) / (Math.PI * 1.65)) * 4.3;
  const revealU = prog(t, hitTime - 0.05, hitTime + 0.55);

  drawRadarSweep(ctx, cx, cy, radius, sweepAng, {
    sweepColor: "rgba(86, 214, 240, 0.38)",
    beamColor: "#9AF2FF",
    arcSpan: 0.78,
    rings: 4,
  });

  // Expanding sonar ping + red evidence tag triggered cleanly only when radar sweep reaches clue!
  if (revealU > 0) {
    const ringR = lerp(10, 68, clamp(prog(t, hitTime, hitTime + 1.1)));
    const ringAlpha = clamp(1 - prog(t, hitTime, hitTime + 1.1));
    ctx.strokeStyle = `rgba(255, 77, 59, ${ringAlpha})`;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(clueX, clueY, ringR, 0, Math.PI * 2);
    ctx.stroke();

    // Target blip & locked callout card
    ctx.fillStyle = "#FF4D3B";
    ctx.beginPath();
    ctx.arc(clueX, clueY, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#F4F6F9";
    ctx.lineWidth = 3;
    ctx.strokeRect(clueX - 24, clueY - 24, 48, 48);

    ctx.save();
    ctx.globalAlpha = revealU;
    drawBadge(ctx, safe.x + 20, cy + radius + 34, "CLUE REVEAL · PING 04:19 UTC", {
      bg: "#261013", fg: "#FFD7D2", border: "#FF4D3B", font: "700 28px 'IBM Plex Mono', monospace"
    });
    ctx.restore();
  }
}
