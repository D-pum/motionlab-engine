import {
  clamp, prog, stepTime, drawBadge, getSafeRect
} from "../../../core/stylePrimitives.js";

export const meta = {
  id: "mm/pixel-mythology",
  title: "16-bit Pixel Mythology",
  duration: 4.5,
};

export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#181028";
  ctx.fillRect(0, 0, w, h);

  // Integer pixel cell size = 12px for razor-sharp 16-bit grid
  const P = 12;
  const pxRect = (gx, gy, gw, gh, color) => {
    ctx.fillStyle = color;
    ctx.fillRect(Math.round(gx) * P, Math.round(gy) * P, gw * P, gh * P);
  };

  const ts = stepTime(t, 10);
  const drawArrowU = prog(ts, 0.4, 1.5);
  const flyU = prog(ts, 1.5, 2.5);
  const wipeCols = Math.floor(prog(t, 2.4, 3.6) * 68);

  // Pixel sunset fort backdrop vs wiped celestial night backdrop
  const sxCell = Math.floor(safe.x / P);
  const syCell = Math.floor((safe.y + 84) / P);
  const swCell = Math.floor(safe.w / P);
  const shCell = Math.floor((safe.h - 100) / P);

  for (let col = 0; col < swCell; col++) {
    const isNight = col < wipeCols;
    ctx.fillStyle = isNight ? "#1E3A5F" : "#3E2154";
    ctx.fillRect((sxCell + col) * P, syCell * P, P, shCell * P);
    // Pixel ground ramparts
    ctx.fillStyle = isNight ? "#121C30" : "#2D183C";
    ctx.fillRect((sxCell + col) * P, (syCell + shCell - 12) * P, P, 12 * P);
    ctx.fillStyle = isNight ? "#F4C242" : "#FF6E40";
    ctx.fillRect((sxCell + col) * P, (syCell + shCell - 12) * P, P, P);
  }

  // Pixel archer character (discrete sprites stepping at 10fps)
  const heroX = sxCell + 10;
  const heroY = syCell + shCell - 26;
  const armPull = drawArrowU > 0 && flyU === 0 ? Math.round(drawArrowU * 2) : 0;

  // Sprite crown, head, tunic, bow
  pxRect(heroX + 1, heroY - 2, 4, 2, "#F4C242"); // golden crown
  pxRect(heroX + 1, heroY, 4, 4, "#68B4E8");     // blue epic avatar face
  pxRect(heroX, heroY + 4, 6, 6, "#E04836");     // crimson tunic
  pxRect(heroX + 1, heroY + 10, 2, 4, "#F4C242");// left leg
  pxRect(heroX + 3, heroY + 10, 2, 4, "#D49B26");// right leg
  pxRect(heroX + 6 - armPull, heroY + 4, 2, 2, "#68B4E8"); // arm draw

  // Pixel bow
  pxRect(heroX + 7, heroY + 1, 1, 8, "#F4C242");
  pxRect(heroX + 8, heroY + 2, 1, 6, "#FFF2C2");

  // Stepped golden pixel arrow flying horizontally across grid
  const arrowCellX = heroX + 8 + Math.floor(flyU * (swCell - 22));
  if (drawArrowU > 0.2) {
    pxRect(arrowCellX, heroY + 5, 6, 1, "#F4C242");
    pxRect(arrowCellX + 5, heroY + 4, 2, 3, "#FFFFFF");
  }

  // Pixel-aligned staircase wipe wave edge
  if (wipeCols > 0 && wipeCols < swCell) {
    for (let r = 0; r < shCell; r += 3) {
      pxRect(sxCell + wipeCols, syCell + r, 2, 2, "#F4C242");
    }
  }

  // Target shrine pillar on right side
  const shrineX = sxCell + swCell - 14;
  pxRect(shrineX, heroY + 2, 8, 12, wipeCols > swCell - 14 ? "#F4C242" : "#7A5299");
  pxRect(shrineX + 2, heroY - 2, 4, 4, "#FFFFFF");

  drawBadge(ctx, safe.x, safe.y, params.label || "16-BIT MYTHOLOGY · ASTRA ARROW", {
    bg: "#181028", fg: "#F4C242", border: "#68B4E8", font: "700 28px 'Space Mono', monospace"
  });
}
