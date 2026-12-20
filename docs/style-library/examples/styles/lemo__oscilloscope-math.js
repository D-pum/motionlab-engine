import {
  clamp, lerp, prog, easeInOutCubic, drawAxes, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/oscilloscope-math",
  title: "Oscilloscope Math",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#0B1210";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "CRT SIGNAL · PARAMETER SWEEP", {
    bg: "#101E19", fg: "#5CF2A0", border: "#5CF2A0", font: "700 28px 'IBM Plex Mono', monospace"
  });

  // Parameter f sweeps smoothly from 1.0 Hz -> 3.0 Hz across middle beats
  const traceU = prog(t, 0.0, 1.35);
  const sweepU = easeInOutCubic(prog(t, 1.5, 4.0));
  const freq = lerp(1.0, 3.0, sweepU);

  const axRect = {
    x: safe.x + 86,
    y: safe.y + 150,
    w: safe.w - 110,
    h: 410,
  };

  drawAxes(ctx, axRect, {
    xLabel: "t (s)",
    yLabel: "V(t)",
    xTicks: ["0", "1", "2", "3"],
    yTicks: ["-1", "0", "+1"],
    axisColor: "#78B899",
    gridColor: "rgba(92, 242, 160, 0.16)",
    textColor: "#DCEEE4",
    font: "700 28px 'IBM Plex Mono', monospace",
  });

  // Swept CRT waveform plotted inside axes
  const midY = axRect.y + axRect.h * 0.5;
  const amp = axRect.h * 0.36;
  const maxIdx = Math.floor(140 * clamp(traceU));

  if (maxIdx > 2) {
    ctx.save();
    ctx.shadowColor = "rgba(92, 242, 160, 0.65)";
    ctx.shadowBlur = 14;
    ctx.strokeStyle = "#5CF2A0";
    ctx.lineWidth = 5.5;
    ctx.beginPath();
    for (let i = 0; i <= maxIdx; i++) {
      const u = i / 140;
      const px = axRect.x + u * axRect.w;
      const py = midY - Math.sin(u * Math.PI * 2 * freq) * amp;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.restore();
  }

  // Visible swept parameter bar readout below plot
  const barY = axRect.y + axRect.h + 108;
  ctx.fillStyle = "#162A22";
  ctx.fillRect(safe.x, barY, safe.w, 64);
  ctx.fillStyle = "#FFD166";
  ctx.fillRect(safe.x, barY, safe.w * clamp((freq - 0.5) / 3.0), 10);
  ctx.fillStyle = "#F4FFF9";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "center";
  ctx.fillText(`PARAMETER f = ${freq.toFixed(2)} Hz`, safe.cx, barY + 46);
}
