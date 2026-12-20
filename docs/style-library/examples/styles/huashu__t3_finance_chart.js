import {
  clamp, prog, easeOutBack, drawAxes, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "huashu/t3_finance_chart",
  title: "Finance Chart Grammar",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#F7F5EE";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "INDEX WATCH · Q3 INFLECTION", {
    bg: "#151922", fg: "#F7F5EE", border: "#1E8E6E", font: "800 28px Montserrat, sans-serif"
  });

  const axRect = {
    x: safe.x + 86,
    y: safe.y + 150,
    w: safe.w - 108,
    h: 455,
  };

  // Stage 1 (0..0.95s): Reveal axes cleanly
  const axU = prog(t, 0.0, 0.9);
  if (axU > 0) {
    ctx.save();
    ctx.globalAlpha = axU;
    drawAxes(ctx, axRect, {
      xLabel: "QUARTER",
      yLabel: "INDEX",
      xTicks: ["Q1", "Q2", "Q3", "Q4"],
      yTicks: ["100", "140", "180"],
      axisColor: "#151922",
      gridColor: "rgba(21, 25, 34, 0.12)",
      textColor: "#151922",
      font: "700 28px 'IBM Plex Mono', monospace",
    });
    ctx.restore();
  }

  // Verified series values where Q3 marks exact peak turning point (index 5)
  const vals = [110, 122, 138, 154, 174, 184, 152, 134, 126];
  const pts = vals.map((v, i) => [
    axRect.x + (i / (vals.length - 1)) * axRect.w,
    axRect.y + axRect.h - ((v - 100) / 88) * axRect.h,
  ]);

  const drawU = prog(t, 0.85, 2.55);
  const isoU = easeOutBack(prog(t, 2.6, 3.65));

  // Stage 2: Draw chart curve progressively
  if (drawU > 0) {
    const segLimit = drawU * (pts.length - 1);
    const full = Math.floor(segLimit);
    ctx.save();
    ctx.strokeStyle = isoU > 0.2 ? "rgba(30, 142, 110, 0.42)" : "#1E8E6E";
    ctx.lineWidth = 7;
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i <= full; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    if (full < pts.length - 1) {
      const f = segLimit - full;
      ctx.lineTo(
        pts[full][0] + (pts[full + 1][0] - pts[full][0]) * f,
        pts[full][1] + (pts[full + 1][1] - pts[full][1]) * f
      );
    }
    ctx.stroke();

    // Post-turning-point decline segment stays bold coral when isolated
    if (isoU > 0.1) {
      ctx.strokeStyle = "#D93829";
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.moveTo(pts[5][0], pts[5][1]);
      for (let i = 6; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.stroke();
    }
    ctx.restore();
  }

  // Stage 3: Isolate the exact Q3 turning point peak
  if (isoU > 0.05) {
    const [kx, ky] = pts[5];
    ctx.save();
    ctx.strokeStyle = "#D93829";
    ctx.setLineDash([7, 6]);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(kx, axRect.y);
    ctx.lineTo(kx, axRect.y + axRect.h);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "#D93829";
    ctx.beginPath();
    ctx.arc(kx, ky, 15 * clamp(isoU), 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#F7F5EE";
    ctx.lineWidth = 4;
    ctx.stroke();

    drawBadge(ctx, safe.x, axRect.y + axRect.h + 102, "TURNING POINT · Q3 PEAK (184 -> 126)", {
      bg: "#D93829", fg: "#FFFFFF", border: "#151922", font: "700 28px 'IBM Plex Mono', monospace"
    });
    ctx.restore();
  }
}
