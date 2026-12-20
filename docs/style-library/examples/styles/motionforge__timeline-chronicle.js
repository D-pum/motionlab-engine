import {
  clamp, lerp, prog, easeOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "motionforge/timeline-chronicle",
  title: "Timeline Chronicle",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#12151C";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "CHRONICLE · 1969 -> 2024 DELTA", {
    bg: "#1B212E", fg: "#F2E9D8", border: "#D4A44A", font: "700 28px 'IBM Plex Mono', monospace"
  });

  const railY = safe.cy + 15;
  const xStart = safe.x + 24;
  const xEnd = safe.x + safe.w - 24;
  const aX = xStart + 115;
  const bX = xEnd - 115;

  // Chronicle brass timeline track
  ctx.strokeStyle = "#48536B";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(xStart, railY);
  ctx.lineTo(xEnd, railY);
  ctx.stroke();

  const uA = Math.max(0.25, easeOutCubic(prog(t, 0.0, 0.85)));
  const uB = easeOutCubic(prog(t, 0.85, 1.65));
  const uDelta = easeOutCubic(prog(t, 1.75, 3.65));

  // Anchored date nodes + vertical comparison bars showing observable metric jump
  const drawAnchor = (ax, year, valText, barH, u, col) => {
    if (u <= 0) return;
    ctx.save();
    ctx.globalAlpha = u;
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.arc(ax, railY, 15, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillRect(ax - 38, railY - 36 - barH * u, 76, barH * u);

    ctx.fillStyle = "#F2E9D8";
    ctx.font = "700 32px 'IBM Plex Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText(year, ax, railY + 46);
    ctx.fillStyle = col;
    ctx.font = "700 28px 'IBM Plex Mono', monospace";
    ctx.fillText(valText, ax, railY - 52 - barH * u);
    ctx.restore();
  };

  drawAnchor(aX, "1969", "1.0× BASE", 80, uA, "#6B9EE8");
  drawAnchor(bX, "2024", "4.0× OUTPUT", 290, uB, "#E86A42");

  // Highlighted amber delta bridge sweeping cleanly between anchored events
  if (uDelta > 0.05) {
    const curX = lerp(aX, bX, uDelta);
    ctx.strokeStyle = "#F7C948";
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.moveTo(aX, railY);
    ctx.lineTo(curX, railY);
    ctx.stroke();

    if (uDelta > 0.45) {
      drawBadge(ctx, safe.x + 84, railY + 86, "CHANGE BETWEEN MOMENTS: +300%", {
        bg: "#261E10", fg: "#F7C948", border: "#F7C948", font: "700 28px 'IBM Plex Mono', monospace"
      });
    }
  }
}
