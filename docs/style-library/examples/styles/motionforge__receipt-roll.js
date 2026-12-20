import {
  lerp, prog, easeOutCubic, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "motionforge/receipt-roll",
  title: "Receipt Roll",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#1F242B";
  ctx.fillRect(0, 0, w, h);

  drawBadge(ctx, safe.x, safe.y, params.label || "LEDGER · ITEMIZED RECEIPT", {
    bg: "#12151A", fg: "#FAF7EE", border: "#1E8E5A", font: "700 28px 'IBM Plex Mono', monospace"
  });

  // Printer roller housing slot near bottom of safe frame
  const rx = safe.x + 26;
  const rw = safe.w - 52;
  const slotY = safe.y + safe.h - 24;

  const printU = easeOutCubic(prog(t, 0.1, 3.6));
  const tapeH = lerp(120, 690, printU);
  const tapeY = slotY - tapeH;

  ctx.save();
  ctx.beginPath();
  ctx.rect(rx - 10, safe.y + 84, rw + 20, slotY - (safe.y + 84));
  ctx.clip();

  // Jagged perforated top edge + thermal cream receipt tape
  ctx.fillStyle = "#FAF7EE";
  ctx.beginPath();
  ctx.moveTo(rx, tapeY + 14);
  for (let px = rx; px < rx + rw; px += 22) {
    ctx.lineTo(px + 11, tapeY);
    ctx.lineTo(px + 22, tapeY + 14);
  }
  ctx.lineTo(rx + rw, slotY);
  ctx.lineTo(rx, slotY);
  ctx.closePath();
  ctx.fill();

  // Receipt ink items (guaranteed reconciled sum: 42.00 + 18.50 + 14.50 = 75.00)
  const lines = [
    ["COMPUTE CORE", "$42.00", 75],
    ["LOCAL STORAGE", "$18.50", 145],
    ["ARCHIVE SYNC", "$14.50", 215],
  ];

  ctx.fillStyle = "#191919";
  ctx.font = "700 30px 'IBM Plex Mono', monospace";
  ctx.textAlign = "center";
  ctx.fillText("MOTIONLAB LEDGER #09", rx + rw * 0.5, tapeY + 58);

  lines.forEach(([label, price, dy], idx) => {
    const lineY = tapeY + 75 + dy;
    if (lineY > slotY - 12) return;
    ctx.textAlign = "left";
    ctx.fillText(label, rx + 28, lineY);
    ctx.textAlign = "right";
    ctx.fillText(price, rx + rw - 28, lineY);
  });

  // Dashed rule & verified reconciled total line
  const totY = tapeY + 415;
  if (totY < slotY - 20) {
    ctx.strokeStyle = "#191919";
    ctx.setLineDash([8, 8]);
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(rx + 24, totY - 44);
    ctx.lineTo(rx + rw - 24, totY - 44);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "#D1F7E3";
    ctx.fillRect(rx + 18, totY - 24, rw - 36, 72);
    ctx.fillStyle = "#116640";
    ctx.font = "800 32px 'IBM Plex Mono', monospace";
    ctx.textAlign = "left";
    ctx.fillText("TOTAL DUE", rx + 30, totY + 22);
    ctx.textAlign = "right";
    ctx.fillText("$75.00 [OK]", rx + rw - 30, totY + 22);
  }
  ctx.restore();

  // Dark metallic receipt dispenser slot bar at bottom
  ctx.fillStyle = "#0F1216";
  ctx.fillRect(rx - 18, slotY - 6, rw + 36, 26);
  ctx.strokeStyle = "#48556A";
  ctx.lineWidth = 3;
  ctx.strokeRect(rx - 18, slotY - 6, rw + 36, 26);
}
