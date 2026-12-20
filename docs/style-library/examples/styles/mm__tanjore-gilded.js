import {
  lerp, prog, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/tanjore-gilded",
  title: "Tanjore Gold Relief",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#0B2426";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "TANJORE · GILDED MANDAPA", {
    bg: "#0D3B3E", fg: "#FFF6D8", border: "#E2B74B", font: "700 28px Georgia, serif"
  });

  const cx = safe.cx;
  const cy = safe.cy + 50;
  const archX = safe.x + 28;
  const archY = safe.y + 92;
  const archW = safe.w - 56;
  const archH = safe.h - 114;

  // Inner teakwood panel
  ctx.fillStyle = "#0D3B3E";
  ctx.fillRect(archX, archY, archW, archH);

  // Calm rock-steady posed figure skin & crimson silk (ZERO shimmer here!)
  ctx.fillStyle = "#9C1C26";
  ctx.beginPath();
  ctx.moveTo(cx - 125, archY + archH - 40);
  ctx.lineTo(cx - 70, cy + 10);
  ctx.lineTo(cx + 70, cy + 10);
  ctx.lineTo(cx + 125, archY + archH - 40);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = "#D49B68";
  ctx.beginPath();
  ctx.arc(cx, cy - 48, 56, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#141010";
  ctx.beginPath();
  ctx.arc(cx - 18, cy - 52, 5, 0, Math.PI * 2);
  ctx.arc(cx + 18, cy - 52, 5, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#8C2C24";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(cx, cy - 32, 12, 0.2, Math.PI - 0.2);
  ctx.stroke();

  // Confine gold relief + crown + necklaces + arch border inside explicit path clip!
  ctx.save();
  ctx.beginPath();
  // Arch border
  ctx.rect(archX, archY, archW, 44);
  ctx.rect(archX, archY, 44, archH);
  ctx.rect(archX + archW - 44, archY, 44, archH);
  ctx.rect(archX, archY + archH - 44, archW, 44);
  // Crown silhouette
  ctx.moveTo(cx - 58, cy - 92);
  ctx.lineTo(cx, cy - 220);
  ctx.lineTo(cx + 58, cy - 92);
  ctx.closePath();
  // Layered gold necklace crescent
  ctx.moveTo(cx - 64, cy + 8);
  ctx.arc(cx, cy - 8, 66, 0.15, Math.PI - 0.15);
  ctx.closePath();
  ctx.clip();

  // Base 22k gold leaf paint
  ctx.fillStyle = "#C99B32";
  ctx.fillRect(archX, archY, archW, archH);

  // Moving specular sweep strictly confined inside the clipped gold paths!
  const sweepX = lerp(archX - 240, archX + archW + 240, prog(t, 0.3, 4.1));
  const spec = ctx.createLinearGradient(sweepX - 110, archY, sweepX + 110, archY + archH);
  spec.addColorStop(0, "rgba(255,248,210,0)");
  spec.addColorStop(0.5, "rgba(255,248,210,0.92)");
  spec.addColorStop(1, "rgba(255,248,210,0)");
  ctx.fillStyle = spec;
  ctx.fillRect(archX, archY, archW, archH);
  ctx.restore();

  // Ruby & emerald uncut Jaipur stone highlights on crown center
  ctx.fillStyle = "#9C1C26";
  ctx.beginPath();
  ctx.arc(cx, cy - 135, 11, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#2E8B57";
  ctx.beginPath();
  ctx.arc(cx - 28, cy - 110, 7, 0, Math.PI * 2);
  ctx.arc(cx + 28, cy - 110, 7, 0, Math.PI * 2);
  ctx.fill();
}
