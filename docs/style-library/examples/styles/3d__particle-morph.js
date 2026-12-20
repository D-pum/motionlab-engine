import { createParticleMorph } from "../../../core/presets3d/particleMorph.js";

export const meta = {
  id: "3d/particle-morph",
  title: "Particle Morph 3D",
  duration: 5.0,
};

export function mount({ THREE, container, width = 1080, height = 1920, duration = 5.0, params = {} }) {
  return createParticleMorph({
    THREE,
    container,
    width,
    height,
    duration,
    params: {
      // > 10 characters deliberately verifies dynamic glyph measurement without original truncation
      text: "MOTIONLAB 3D",
      seed: 42,
      density: 1.0,
      scatterStart: 0.2,
      resolveAt: 2.5,
      ...params,
    },
  });
}
