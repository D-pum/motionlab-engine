import {
  prog, stepTime, drawPaperGrain, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/warli",
  title: "Warli Stick Ritual",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, {
    baseColor: "#A64B2A",
    speckColor: "rgba(70, 28, 12, 0.14)",
    fibreColor: "rgba(255, 224, 192, 0.08)",
    seed: 909,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "WARLI · TARPA CIRCLE DANCE", {
    bg: "#7A341C", fg: "#F6F2E9", border: "#F6F2E9", font: "700 28px Georgia, serif"
  });

  const cx = safe.cx;
  const cy = safe.cy + 58;
  const ts = stepTime(t, 12);
  const rot = prog(ts, 0.25, 4.4) * Math.PI * 0.9;

  // White rice-paste Warli enclosure border
  ctx.strokeStyle = "#F6F2E9";
  ctx.lineWidth = 6;
  ctx.strokeRect(safe.x + 12, safe.y + 84, safe.w - 24, safe.h - 104);

  // Grounded concentric dance floor track (feet stand strictly on this track!)
  const ringR = 235;
  ctx.strokeStyle = "rgba(246, 242, 233, 0.45)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(cx, cy, ringR, 0, Math.PI * 2);
  ctx.stroke();

  // Fixed central Tarpa musician
  const drawWarliFigure = (x, y, legLift = 0, scale = 1, isPlayer = false) => {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.fillStyle = "#F6F2E9";
    ctx.strokeStyle = "#F6F2E9";
    ctx.lineWidth = 5;
    ctx.lineCap = "round";
    // Opposed geometric triangles (traditional Warli torso)
    ctx.beginPath();
    ctx.moveTo(-18, -48);
    ctx.lineTo(18, -48);
    ctx.lineTo(0, -24);
    ctx.closePath();
    ctx.fill();
    ctx.beginPath();
    ctx.moveTo(0, -24);
    ctx.lineTo(-20, 0);
    ctx.lineTo(20, 0);
    ctx.closePath();
    ctx.fill();
    // Head + topknot
    ctx.beginPath();
    ctx.arc(0, -64, 11, 0, Math.PI * 2);
    ctx.fill();
    // Grounded legs stepping on circle line
    ctx.beginPath();
    ctx.moveTo(-8, 0);
    ctx.lineTo(-14, 30 - legLift);
    ctx.moveTo(8, 0);
    ctx.lineTo(14, 30);
    ctx.stroke();
    if (isPlayer) {
      // Tarpa gourd wind instrument held in center
      ctx.beginPath();
      ctx.moveTo(8, -56);
      ctx.lineTo(42, -38);
      ctx.lineTo(54, -22);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(54, -22, 8, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  };

  drawWarliFigure(cx, cy, 0, 1.15, true);

  // Circle of 8 Warli dancers joined hand-in-hand around fixed Tarpa center
  const N = 8;
  const hands = [];
  for (let i = 0; i < N; i++) {
    const ang = rot + (i * Math.PI * 2) / N;
    const fx = cx + Math.cos(ang) * ringR;
    const fy = cy + Math.sin(ang) * ringR;
    const stepBeat = ((Math.floor(ts * 6) + i) % 2) * 8;
    drawWarliFigure(fx, fy - 30, stepBeat, 0.85, false);
    hands.push([fx, fy - 72]);
  }
  ctx.strokeStyle = "#F6F2E9";
  ctx.lineWidth = 4;
  ctx.beginPath();
  hands.forEach(([hx, hy], idx) => (idx === 0 ? ctx.moveTo(hx, hy) : ctx.lineTo(hx, hy)));
  ctx.closePath();
  ctx.stroke();
}
