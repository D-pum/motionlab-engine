import {
  clamp, lerp, prog, evaluateSquashStretch, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/chibi-cartoon",
  title: "Chibi Cartoon",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#FFF7E8";
  ctx.fillRect(0, 0, w, h);

  // Soft pastel backdrop dots
  ctx.fillStyle = "#FFE5BE";
  ctx.beginPath();
  ctx.arc(safe.cx, safe.cy + 30, 270, 0, Math.PI * 2);
  ctx.fill();

  const groundY = safe.y + safe.h * 0.78;
  ctx.fillStyle = "#7AD1B8";
  ctx.fillRect(safe.x, groundY, safe.w, safe.y + safe.h - groundY);

  // 0..0.85 surprise spark -> 0.85..1.35 pre-hop squash -> 1.35..2.35 joyful hop -> 2.35..3.3 squash & bounce recovery -> hold
  const crouchU = prog(t, 0.75, 1.3);
  const hopU = prog(t, 1.3, 2.35);
  const landU = prog(t, 2.35, 3.4);

  const preSquashY = crouchU > 0 && hopU === 0 ? lerp(1, 0.78, Math.sin(crouchU * Math.PI * 0.5)) : 1;
  const preSquashX = 1 / preSquashY;
  const sq = landU > 0 ? evaluateSquashStretch(landU, 0.30) : { scaleX: preSquashX, scaleY: preSquashY };
  const hopHeight = Math.sin(hopU * Math.PI) * 185;

  const cx = safe.cx;
  const cy = groundY - hopHeight;

  // Shadow underneath
  const shadowR = 72 * sq.scaleX * (1 - hopHeight / 420);
  ctx.fillStyle = "rgba(42, 42, 46, 0.18)";
  ctx.beginPath();
  ctx.ellipse(cx, groundY + 12, shadowR, 14, 0, 0, Math.PI * 2);
  ctx.fill();

  // Floating reaction star burst
  if (hopU > 0.15) {
    ctx.fillStyle = "#FF5D4B";
    ctx.font = "800 36px Outfit, sans-serif";
    ctx.textAlign = "center";
    const starLift = Math.sin(prog(t, 1.3, 3.8) * Math.PI) * 26;
    ctx.fillText("★ WOO! ★", cx + 125, safe.y + 195 - starLift);
  }

  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(sq.scaleX, sq.scaleY);

  // Cute round chibi body (1:1 head-to-body ratio)
  ctx.fillStyle = "#2E6F95";
  ctx.strokeStyle = "#2A2A2E";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.roundRect(-52, -108, 104, 108, 34);
  ctx.fill();
  ctx.stroke();

  // Scarf accent
  ctx.fillStyle = "#FF5D4B";
  ctx.beginPath();
  ctx.roundRect(-58, -118, 116, 26, 12);
  ctx.fill();
  ctx.stroke();

  // Oversized expressive chibi head
  ctx.fillStyle = "#F6B98E";
  ctx.beginPath();
  ctx.arc(0, -186, 86, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // Hair tuft
  ctx.fillStyle = "#2A2A2E";
  ctx.beginPath();
  ctx.arc(0, -214, 82, Math.PI * 1.02, Math.PI * 1.98);
  ctx.fill();

  // Big anime eyes reacting across beat
  const happy = hopU > 0.2;
  ctx.fillStyle = "#2A2A2E";
  if (happy) {
    ctx.lineWidth = 7;
    ctx.lineCap = "round";
    for (const ex of [-30, 30]) {
      ctx.beginPath();
      ctx.arc(ex, -184, 14, Math.PI + 0.3, -0.3);
      ctx.stroke();
    }
  } else {
    ctx.beginPath();
    ctx.arc(-30, -184, 13, 0, Math.PI * 2);
    ctx.arc(30, -184, 13, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.beginPath();
    ctx.arc(-26, -188, 5, 0, Math.PI * 2);
    ctx.arc(34, -188, 5, 0, Math.PI * 2);
    ctx.fill();
  }

  // Rosy cheeks + smile
  ctx.fillStyle = "rgba(255, 93, 75, 0.35)";
  ctx.beginPath();
  ctx.ellipse(-48, -162, 14, 8, 0, 0, Math.PI * 2);
  ctx.ellipse(48, -162, 14, 8, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#2A2A2E";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.arc(0, -162, happy ? 16 : 9, 0.1, Math.PI - 0.1);
  ctx.stroke();

  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "CHIBI REACTION · BOUNCE", {
    bg: "#FF5D4B", fg: "#FFFFFF", border: "#2A2A2E", font: "800 28px Outfit, sans-serif"
  });
}
