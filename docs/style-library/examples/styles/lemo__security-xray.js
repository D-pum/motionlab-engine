import {
  lerp, prog, easeInOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/security-xray",
  title: "Security X-ray",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#0B1016";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "X-RAY SCAN · OBJECT DETECTED", {
    bg: "#111A24", fg: "#38BDF8", border: "#38BDF8", font: "700 28px 'IBM Plex Mono', monospace"
  });

  const cx = safe.cx;
  const cy = safe.cy + 40;
  const caseW = 520;
  const caseH = 340;
  const caseX = cx - caseW * 0.5;
  const caseY = cy - caseH * 0.5;

  // Opaque brushed-aluminum case exterior
  ctx.fillStyle = "#2E3A4A";
  ctx.strokeStyle = "#8899AD";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.roundRect(caseX, caseY, caseW, caseH, 24);
  ctx.fill();
  ctx.stroke();

  // Case handle
  ctx.strokeRect(cx - 80, caseY - 36, 160, 36);

  // Moving X-ray scanner band across case left-to-right (0.5..3.8s)
  const scanU = easeInOutCubic(prog(t, 0.45, 3.7));
  const scanX = lerp(caseX - 40, caseX + caseW - 80, scanU);
  const stripW = 195;

  ctx.save();
  ctx.beginPath();
  ctx.rect(scanX, caseY - 40, stripW, caseH + 80);
  ctx.clip();

  // Deep X-ray interior frame
  ctx.fillStyle = "#051420";
  ctx.fillRect(caseX, caseY, caseW, caseH);

  // Safe electronics block (cobalt/green density)
  ctx.fillStyle = "rgba(34, 197, 94, 0.45)";
  ctx.strokeStyle = "#22C55E";
  ctx.lineWidth = 3;
  ctx.fillRect(caseX + 48, caseY + 56, 180, 120);
  ctx.strokeRect(caseX + 48, caseY + 56, 180, 120);

  // Dense hidden metallic key & canister (amber/orange high-density X-ray signature!)
  ctx.fillStyle = "rgba(251, 146, 60, 0.85)";
  ctx.strokeStyle = "#FDBA74";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(cx + 85, cy, 42, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillRect(cx + 125, cy - 10, 95, 20);
  ctx.fillRect(cx + 185, cy + 10, 14, 24);
  ctx.fillRect(cx + 206, cy + 10, 14, 24);
  ctx.restore();

  // Glowing scanner laser beam frame
  ctx.strokeStyle = "#38BDF8";
  ctx.lineWidth = 4;
  ctx.strokeRect(scanX, caseY - 26, stripW, caseH + 52);

  if (scanU > 0.42) {
    drawBadge(ctx, safe.x, caseY + caseH + 34, "METALLIC PAYLOAD · DENSE SLOT B", {
      bg: "#26150B", fg: "#FB923C", border: "#FB923C", font: "700 28px 'IBM Plex Mono', monospace"
    });
  }
}
