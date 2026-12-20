import { createDataCity } from "../../../core/presets3d/dataCity.js";

export const meta = {
  id: "3d/data-city",
  title: "3D Data City",
  duration: 5.0,
};

export function mount({ THREE, container, overlayContainer, width = 1080, height = 1920, duration = 5.0, params = {} }) {
  return createDataCity({
    THREE,
    container,
    overlayContainer,
    width,
    height,
    duration,
    params: {
      unit: "GW",
      items: [
        { label: "Solar", value: 12 },
        { label: "Wind", value: 18 },
        { label: "Grid+", value: 24 },
        { label: "Hydro", value: 15 },
      ],
      ...params,
    },
  });
}
