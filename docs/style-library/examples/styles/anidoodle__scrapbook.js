import {
  clamp, lerp, prog, easeOutCubic, easeOutBack, drawTextileWeave, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "anidoodle/scrapbook",
  title: "Archival scrapbook",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawTextileWeave(ctx, w, h, {
    baseColor: "#CBB89D",
    warpColor: "rgba(65, 45, 25, 0.08)",
    weftColor: "rgba(255, 250, 235, 0.14)",
    spacing: 9,
  });

  drawBadge(ctx, safe.x, safe.y, params.label || "ARCHIVAL LOG · FILE 1924", {
    bg: "#2A211B", fg: "#F5EAD4", border: "#9C3B2B", font: "700 28px Georgia, serif"
  });

  // Sequence 1 (0.15..1.25s): Sepia expedition photograph w/ tape corners
  const uPhoto = easeOutCubic(prog(t, 0.15, 1.15));
  if (uPhoto > 0) {
    ctx.save();
    ctx.translate(safe.cx - 24, safe.y + 290);
    ctx.rotate(lerp(-0.18, -0.05, uPhoto));
    ctx.globalAlpha = uPhoto;
    ctx.shadowColor = "rgba(0,0,0,0.3)";
    ctx.shadowBlur = 16;
    ctx.shadowOffsetY = 8;
    ctx.fillStyle = "#F7F1E2";
    ctx.fillRect(-195, -165, 390, 325);
    ctx.shadowColor = "transparent";

    // Sepia archival photo image inside matte frame
    ctx.fillStyle = "#6E5A46";
    ctx.fillRect(-170, -140, 340, 225);
    ctx.fillStyle = "#A99278";
    ctx.beginPath();
    ctx.arc(0, -40, 56, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#483B2E";
    ctx.fillRect(-170, 30, 340, 55);

    ctx.fillStyle = "#2A211B";
    ctx.font = "700 28px 'IBM Plex Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText("FIG A. BOMBAY HARBOR", 0, 128);

    // Masking tape strips
    ctx.fillStyle = "rgba(232, 212, 162, 0.85)";
    ctx.fillRect(-195, -180, 90, 28);
    ctx.fillRect(105, -180, 90, 28);
    ctx.restore();
  }

  // Sequence 2 (1.3..2.4s): Handwritten signed archival letter + citation tag
  const uLetter = easeOutCubic(prog(t, 1.3, 2.35));
  if (uLetter > 0) {
    ctx.save();
    ctx.translate(safe.cx + 36, safe.y + 625);
    ctx.rotate(lerp(0.14, 0.04, uLetter));
    ctx.globalAlpha = uLetter;
    ctx.shadowColor = "rgba(0,0,0,0.25)";
    ctx.shadowBlur = 12;
    ctx.shadowOffsetY = 6;
    ctx.fillStyle = "#FAF5E8";
    ctx.fillRect(-210, -110, 420, 230);
    ctx.shadowColor = "transparent";

    ctx.strokeStyle = "rgba(70, 110, 160, 0.25)";
    ctx.lineWidth = 2;
    for (let y = -70; y <= 85; y += 38) {
      ctx.beginPath(); ctx.moveTo(-190, y); ctx.lineTo(190, y); ctx.stroke();
    }
    ctx.fillStyle = "#2A211B";
    ctx.font = "700 28px 'EB Garamond', Georgia, serif";
    ctx.textAlign = "left";
    ctx.fillText("Provenance: State Archive #48B", -185, -38);
    ctx.fillText("Recorded 14 Oct 1924 · Folio 9", -185, 6);
    ctx.restore();
  }

  // Sequence 3 (2.5..3.5s): Verified date ink stamp slamming crisply onto folio
  const uStamp = easeOutBack(prog(t, 2.55, 3.35));
  if (uStamp > 0.05) {
    ctx.save();
    ctx.translate(safe.cx - 80, safe.y + 490);
    ctx.rotate(-0.16);
    ctx.scale(lerp(1.5, 1.0, clamp(uStamp)), lerp(1.5, 1.0, clamp(uStamp)));
    ctx.strokeStyle = "#9C3B2B";
    ctx.lineWidth = 6;
    ctx.strokeRect(-145, -42, 290, 84);
    ctx.fillStyle = "rgba(156, 59, 43, 0.12)";
    ctx.fillRect(-145, -42, 290, 84);
    ctx.fillStyle = "#9C3B2B";
    ctx.font = "800 32px 'IBM Plex Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText("14 OCT 1924", 0, 11);
    ctx.restore();
  }
}
