import { createLowPolyWorld } from "../../../core/presets3d/lowPolyWorld.js";

export const meta = {
  id: "3d/low-poly-world",
  title: "Low-Poly 3D World",
  duration: 5.0,
};

export function mount({ THREE, container, width = 1080, height = 1920, duration = 5.0, params = {} }) {
  return createLowPolyWorld({
    THREE,
    container,
    width,
    height,
    duration,
    params: {
      seed: 42,
      palette: "emerald-valley",
      treeCount: 30,
      ...params,
    },
  });
}
