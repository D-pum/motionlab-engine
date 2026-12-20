import {
  clamp, lerp, prog, easeOutCubic, drawBadge, drawArrow, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "lemo/assembly-line-diagram",
  title: "Assembly-Line Diagram",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#F4EFE4";
  ctx.fillRect(0, 0, w, h);

  // Subtle industrial grid
  ctx.strokeStyle = "rgba(30, 40, 58, 0.08)";
  ctx.lineWidth = 1;
  for (let gx = safe.x; gx <= safe.x + safe.w; gx += 40) {
    ctx.beginPath(); ctx.moveTo(gx, safe.y); ctx.lineTo(gx, safe.y + safe.h); ctx.stroke();
  }
  for (let gy = safe.y; gy <= safe.y + safe.h; gy += 40) {
    ctx.beginPath(); ctx.moveTo(safe.x, gy); ctx.lineTo(safe.x + safe.w, gy); ctx.stroke();
  }

  drawBadge(ctx, safe.x, safe.y, params.label || "SYSTEM FLOW · QUEUE BOTTLENECK", {
    bg: "#1E283A", fg: "#F4EFE4", border: "#E2553E", font: "700 28px Oswald, sans-serif"
  });

  const beltY = safe.cy + 85;
  const x0 = safe.x + 28;
  const xEnd = safe.x + safe.w - 28;
  const stXs = [x0 + 115, safe.cx, xEnd - 125];
  const bottleneckFrac = prog(t, 1.9, 4.1);

  // Conveyor rail + animated belt rollers
  ctx.fillStyle = "#1E283A";
  ctx.beginPath();
  ctx.roundRect(x0, beltY, xEnd - x0, 34, 14);
  ctx.fill();

  const rollerShift = (t * 95) % 48;
  ctx.fillStyle = "#D6CEC0";
  for (let rx = x0 + 24 + rollerShift; rx < xEnd - 18; rx += 48) {
    ctx.beginPath();
    ctx.arc(rx, beltY + 17, 7, 0, Math.PI * 2);
    ctx.fill();
  }

  // Three connected processing stations
  const labels = ["01 INTAKE", "02 SORT", "03 QUEUE"];
  stXs.forEach((sx, i) => {
    const isBottleneck = i === 2;
    const hBox = 148;
    const wBox = isBottleneck ? 216 : 186;
    ctx.fillStyle = isBottleneck && bottleneckFrac > 0.2 ? "#FCE3DF" : "#FFFFFF";
    ctx.strokeStyle = isBottleneck && bottleneckFrac > 0.2 ? "#E2553E" : "#1E283A";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.roundRect(sx - wBox * 0.5, beltY - hBox - 65, wBox, hBox, 12);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = isBottleneck && bottleneckFrac > 0.2 ? "#B92B19" : "#1E283A";
    ctx.font = "700 28px Oswald, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(labels[i], sx, beltY - hBox - 16);

    // Connector drops onto belt
    drawArrow(ctx, sx, beltY - 62, sx, beltY - 12, {
      color: isBottleneck ? "#E2553E" : "#3A7D7C", width: 4, headSize: 12
    });
  });

  // Hero crimson crate tracked across stations, plus backed-up upstream queue crates at bottleneck!
  const heroTravel = easeOutCubic(prog(t, 0.2, 2.5));
  const heroX = lerp(x0 + 42, stXs[2] - 26, heroTravel);
  const drawCrate = (cx, isHero, stamp = false) => {
    const cy = beltY - 48;
    ctx.fillStyle = isHero ? "#E2553E" : "#3A7D7C";
    ctx.strokeStyle = "#1E283A";
    ctx.lineWidth = 3.5;
    ctx.fillRect(cx - 24, cy, 48, 46);
    ctx.strokeRect(cx - 24, cy, 48, 46);
    if (isHero) {
      ctx.fillStyle = "#F4EFE4";
      ctx.font = "700 28px 'IBM Plex Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText("#1", cx, cy + 32);
    }
    if (stamp) {
      ctx.fillStyle = "#E2A93B";
      ctx.fillRect(cx - 12, cy - 10, 24, 10);
    }
  };

  drawCrate(heroX, true, heroTravel > 0.45);

  // Stacked upstream crates piling up behind Station 03
  const queueSlots = [
    prog(t, 2.15, 2.85),
    prog(t, 2.55, 3.25),
    prog(t, 2.95, 3.65),
  ];
  queueSlots.forEach((qu, idx) => {
    if (qu <= 0) return;
    const stopX = stXs[2] - 84 - idx * 58;
    const cx = lerp(x0 + 36, stopX, easeOutCubic(qu));
    drawCrate(cx, false, true);
  });

  // Bottleneck pressure gauge readout
  const queued = 1 + queueSlots.filter((q) => q > 0.85).length;
  const gx = stXs[2];
  const gy = safe.y + 135;
  ctx.fillStyle = "#1E283A";
  ctx.beginPath();
  ctx.roundRect(gx - 132, gy, 264, 62, 10);
  ctx.fill();
  ctx.fillStyle = queued > 1 ? "#FF8A75" : "#8DE4DF";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "center";
  ctx.fillText(`QUEUE: ${queued} / MIN`, gx, gy + 41);
}
