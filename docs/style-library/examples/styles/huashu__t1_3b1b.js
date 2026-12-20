import {
  lerp, prog, easeInOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "huashu/t1_3b1b",
  title: "3Blue1Brown Grammar",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#11131C";
  ctx.fillRect(0, 0, w, h);

  // Clean coordinate grid
  ctx.strokeStyle = "rgba(92, 214, 240, 0.14)";
  ctx.lineWidth = 1.5;
  for (let gx = safe.x; gx <= safe.x + safe.w; gx += 46) {
    ctx.beginPath(); ctx.moveTo(gx, safe.y + 80); ctx.lineTo(gx, safe.y + safe.h - 40); ctx.stroke();
  }
  for (let gy = safe.y + 80; gy <= safe.y + safe.h - 40; gy += 46) {
    ctx.beginPath(); ctx.moveTo(safe.x, gy); ctx.lineTo(safe.x + safe.w, gy); ctx.stroke();
  }

  drawBadge(ctx, safe.x, safe.y, params.label || "INVARIANT AREA · SHEAR MORPH", {
    bg: "#161B2A", fg: "#5CD6F0", border: "#F7C948", font: "700 28px 'IBM Plex Mono', monospace"
  });

  // Anchored base vertices (A and B never move!) while top vertices shear horizontally keeping height & area fixed!
  const ax = safe.cx - 170;
  const bx = safe.cx + 100;
  const baseY = safe.cy + 185;
  const heightPx = 260;
  const topY = baseY - heightPx;

  const morphU = easeInOutCubic(prog(t, 0.65, 3.35));
  const shear = lerp(0, 175, morphU);

  const P0 = [ax, baseY];
  const P1 = [bx, baseY];
  const P2 = [bx + shear, topY];
  const P3 = [ax + shear, topY];

  // Ghost original rectangle outline so viewer sees exact area preservation
  ctx.strokeStyle = "rgba(255, 255, 255, 0.25)";
  ctx.setLineDash([8, 8]);
  ctx.lineWidth = 3;
  ctx.strokeRect(ax, topY, bx - ax, heightPx);
  ctx.setLineDash([]);

  // Transformed parallelogram shaded in crisp 3B1B teal
  ctx.fillStyle = "rgba(62, 168, 224, 0.34)";
  ctx.strokeStyle = "#3EA8E0";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(P0[0], P0[1]);
  ctx.lineTo(P1[0], P1[1]);
  ctx.lineTo(P2[0], P2[1]);
  ctx.lineTo(P3[0], P3[1]);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Stable altitude h indicator line
  ctx.strokeStyle = "#FF6B6B";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(bx + 24, baseY);
  ctx.lineTo(bx + 24, topY);
  ctx.stroke();
  ctx.fillStyle = "#FF6B6B";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "left";
  ctx.fillText("h (FIXED)", bx + 38, (baseY + topY) * 0.5);

  // Fixed anchor dots A and B along baseline + baseline label
  for (const [vx, vy, lbl] of [[ax, baseY, "A (FIXED)"], [bx, baseY, "B (FIXED)"]]) {
    ctx.fillStyle = "#F7C948";
    ctx.beginPath();
    ctx.arc(vx, vy, 11, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#F4F6FC";
    ctx.font = "700 28px 'IBM Plex Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText(lbl, vx, vy + 42);
  }

  drawBadge(ctx, safe.x, safe.y + safe.h - 68, "AREA = b × h = CONSTANT (100%)", {
    bg: "#161B2A", fg: "#F7C948", border: "#3EA8E0", font: "700 28px 'IBM Plex Mono', monospace"
  });
}
