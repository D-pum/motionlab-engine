import {
  clamp, lerp, prog, easeInOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/flat-space-explainer",
  title: "Scale Zoom Explainer",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#F1EFE8";
  ctx.fillRect(0, 0, w, h);

  const zoomU = easeInOutCubic(prog(t, 0.3, 4.0));
  const power = lerp(0, 2, zoomU); // 10^0 (1 m) -> 10^1 (10 m) -> 10^2 (100 m)
  const scaleFactor = Math.pow(10, -power);
  const unitMeters = Math.round(Math.pow(10, power));

  const cx = safe.cx;
  const cy = safe.cy + 40;

  // Macro rings expanding / contracting continuously around persistent reference
  const tiers = [
    { meters: 100, label: "100 m CITY BLOCK", color: "#1A5F9E" },
    { meters: 10, label: "10 m COURTYARD", color: "#D97732" },
    { meters: 1, label: "1 m UNIT RING", color: "#2D9B83" },
  ];

  tiers.forEach((tier) => {
    const r = 180 * tier.meters * scaleFactor;
    if (r < 6 || r > 900) return;
    ctx.save();
    ctx.strokeStyle = tier.color;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();

    if (r >= 68 && r <= 315) {
      ctx.fillStyle = tier.color;
      ctx.font = "700 28px 'IBM Plex Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText(tier.label, cx, cy - r - 14);
    }
    ctx.restore();
  });

  // Persistent 1-meter orange reference beacon anchored clearly at center across every scale!
  ctx.fillStyle = "#D9482B";
  ctx.beginPath();
  ctx.arc(cx, cy, 14, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#161B24";
  ctx.lineWidth = 3;
  ctx.stroke();

  // Reference callout leader always readable
  ctx.strokeStyle = "#161B24";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(cx + 12, cy + 12);
  ctx.lineTo(cx + 68, cy + 68);
  ctx.lineTo(cx + 225, cy + 68);
  ctx.stroke();
  ctx.fillStyle = "#161B24";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "left";
  ctx.fillText("1 m ANCHOR", cx + 68, cy + 56);

  drawBadge(ctx, safe.x, safe.y, params.label || `SCALE VIEW · ${unitMeters} m SPAN`, {
    bg: "#161B24", fg: "#F1EFE8", border: "#D9482B", font: "700 28px 'IBM Plex Mono', monospace"
  });
}
