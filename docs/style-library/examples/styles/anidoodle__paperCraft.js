import {
  lerp, prog, easeInOutCubic, drawPaperGrain, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "anidoodle/paperCraft",
  title: "Toy-theatre paper collage",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.fillStyle = "#1E2D3D";
  ctx.fillRect(0, 0, w, h);

  const bx = safe.x + 10;
  const by = safe.y + 84;
  const bw = safe.w - 20;
  const bh = safe.h - 104;

  ctx.save();
  ctx.beginPath();
  ctx.roundRect(bx, by, bw, bh, 16);
  ctx.clip();

  // Stage backdrop painted paper
  drawPaperGrain(ctx, w, h, { baseColor: "#EADBC0", speckColor: "rgba(90,65,40,0.06)", seed: 616 });

  const stageY = by + bh * 0.78;
  const waveShift = Math.sin(t * 3.0) * 34;

  // Back Flat 1: Distant teal folded mountains drifting gently on puppet track
  ctx.save();
  ctx.shadowColor = "rgba(0,0,0,0.28)";
  ctx.shadowBlur = 16;
  ctx.shadowOffsetY = 6;
  ctx.fillStyle = "#417B80";
  ctx.beginPath();
  ctx.moveTo(bx, stageY);
  ctx.lineTo(bx + bw * 0.25, by + 195);
  ctx.lineTo(bx + bw * 0.54, by + 335);
  ctx.lineTo(bx + bw * 0.82, by + 175);
  ctx.lineTo(bx + bw, stageY);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // Back ocean paper wave strip
  ctx.fillStyle = "#2E5B74";
  ctx.fillRect(bx, stageY - 78, bw, 90);

  const moveU = easeInOutCubic(prog(t, 0.0, 4.1));
  const actorX = lerp(bx + 85, bx + bw - 105, moveU);
  const drawBoat = (x, y, s) => {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(s, s);
    ctx.shadowColor = "rgba(0,0,0,0.34)";
    ctx.shadowBlur = 14;
    ctx.shadowOffsetY = 8;
    // Large layered crimson & cream paper ship with golden pennant
    ctx.fillStyle = "#D64035";
    ctx.beginPath();
    ctx.moveTo(-88, 0);
    ctx.lineTo(88, 0);
    ctx.lineTo(54, 48);
    ctx.lineTo(-54, 48);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "#FFF7E6";
    ctx.beginPath();
    ctx.moveTo(-6, -4);
    ctx.lineTo(-6, -152);
    ctx.lineTo(76, -24);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "#F7C948";
    ctx.beginPath();
    ctx.moveTo(-6, -152);
    ctx.lineTo(-52, -134);
    ctx.lineTo(-6, -118);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  };

  // Phase 1 (< 0.50): paper ship glides behind midground crimson pillar flat (occluded by Flat 2!)
  if (moveU < 0.50) {
    drawBoat(actorX, stageY - 82 + Math.sin(t * 4) * 10, 1.05);
  }

  // Mid Flat 2: Cutout Crimson Arch Pillar Flat that cleanly occludes the behind-lane ship
  ctx.save();
  ctx.shadowColor = "rgba(0,0,0,0.34)";
  ctx.shadowBlur = 18;
  ctx.shadowOffsetX = 8;
  ctx.shadowOffsetY = 10;
  ctx.fillStyle = "#A23B32";
  ctx.fillRect(bx + bw * 0.40, by + 135, 118, stageY - (by + 135) + 18);
  ctx.beginPath();
  ctx.arc(bx + bw * 0.40 + 59, by + 128, 92, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Mid oscillating paper wave crest
  ctx.fillStyle = "#1E4B6E";
  ctx.beginPath();
  ctx.moveTo(bx, stageY + 60);
  for (let wx = bx - 40; wx <= bx + bw + 40; wx += 80) {
    ctx.lineTo(wx + 40, stageY - 38 + Math.sin((wx + waveShift) * 0.03) * 14);
  }
  ctx.lineTo(bx + bw, stageY + 60);
  ctx.closePath();
  ctx.fill();

  // Phase 2 (>= 0.50): paper ship returns across foreground wave lane IN FRONT of Flat 2!
  if (moveU >= 0.50) {
    const frontX = lerp(bx + bw - 105, bx + 115, (moveU - 0.50) / 0.50);
    drawBoat(frontX, stageY - 12 + Math.sin(t * 4) * 10, 1.38);
  }

  // Proscenium stage foreground apron + sliding top/side velvet curtains opening at start
  const curtainShift = lerp(80, 0, prog(t, 0.0, 1.15));
  ctx.fillStyle = "#7D232A";
  ctx.fillRect(bx, by, 40 + curtainShift, bh);
  ctx.fillRect(bx + bw - 40 - curtainShift, by, 40 + curtainShift, bh);
  ctx.fillRect(bx, stageY + 26, bw, by + bh - stageY);
  ctx.restore();

  drawBadge(ctx, safe.x, safe.y, params.label || "PAPER THEATRE · STAGE OCCLUSION", {
    bg: "#1E2D3D", fg: "#FFF6E6", border: "#D64035", font: "700 28px Georgia, serif"
  });
}
