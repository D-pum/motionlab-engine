import * as mmFolkScroll from "./mm__folk-scroll.js";
import * as mmCutoutPuppet from "./mm__cutout-puppet.js";
import * as mmTempleDiorama from "./mm__temple-diorama.js";
import * as mmPainterlyStorybook from "./mm__painterly-storybook.js";
import * as mmCinematicCel from "./mm__cinematic-cel.js";
import * as mmChibiCartoon from "./mm__chibi-cartoon.js";
import * as mmPixelMythology from "./mm__pixel-mythology.js";
import * as mmMadhubani from "./mm__madhubani.js";
import * as mmWarli from "./mm__warli.js";
import * as mmKalamkari from "./mm__kalamkari.js";
import * as mmTanjoreGilded from "./mm__tanjore-gilded.js";
import * as mmTholuShadow from "./mm__tholu-shadow.js";
import * as mmClayDevotional from "./mm__clay-devotional.js";
import * as mmDesiComic from "./mm__desi-comic.js";

import * as lemoAssemblyLine from "./lemo__assembly-line-diagram.js";
import * as lemoColoredPencil from "./lemo__colored-pencil.js";
import * as lemoDarkDoc from "./lemo__dark-documentary.js";
import * as lemoFlatSpace from "./lemo__flat-space-explainer.js";
import * as lemoFlowField from "./lemo__flow-field.js";
import * as lemoHardcoreInfo from "./lemo__hardcore-info.js";
import * as lemoOscilloscope from "./lemo__oscilloscope-math.js";
import * as lemoPipSim from "./lemo__pip-simulation.js";
import * as lemoPreciseMech from "./lemo__precise-mechanism.js";
import * as lemoSecurityXray from "./lemo__security-xray.js";
import * as lemoThermalCam from "./lemo__thermal-camera.js";

import * as aniCharcoal from "./anidoodle__charcoalErasure.js";
import * as aniEmbroidery from "./anidoodle__embroidery.js";
import * as aniPaperCraft from "./anidoodle__paperCraft.js";
import * as aniScrapbook from "./anidoodle__scrapbook.js";

import * as hua3b1b from "./huashu__t1_3b1b.js";
import * as huaFinance from "./huashu__t3_finance_chart.js";
import * as huaVox from "./huashu__y2_vox.js";

import * as mfNature from "./motionforge__nature-field-notes.js";
import * as mfHistoryMap from "./motionforge__history-map-campaign.js";
import * as mfTimeline from "./motionforge__timeline-chronicle.js";
import * as mfScienceLab from "./motionforge__science-lab.js";
import * as mfReceipt from "./motionforge__receipt-roll.js";

const MODULES = [
  mmFolkScroll, mmCutoutPuppet, mmTempleDiorama, mmPainterlyStorybook,
  mmCinematicCel, mmChibiCartoon, mmPixelMythology, mmMadhubani,
  mmWarli, mmKalamkari, mmTanjoreGilded, mmTholuShadow,
  mmClayDevotional, mmDesiComic,
  lemoAssemblyLine, lemoColoredPencil, lemoDarkDoc, lemoFlatSpace,
  lemoFlowField, lemoHardcoreInfo, lemoOscilloscope, lemoPipSim,
  lemoPreciseMech, lemoSecurityXray, lemoThermalCam,
  aniCharcoal, aniEmbroidery, aniPaperCraft, aniScrapbook,
  hua3b1b, huaFinance, huaVox,
  mfNature, mfHistoryMap, mfTimeline, mfScienceLab, mfReceipt,
];

export const STYLE_EXAMPLES = Object.create(null);

for (const mod of MODULES) {
  const id = mod.meta.id;
  STYLE_EXAMPLES[id] = mod;
  STYLE_EXAMPLES[id.replace("/", "__")] = mod;
}

export function getStyleExample(idOrSafe) {
  const key = String(idOrSafe || "mm/folk-scroll").trim();
  return STYLE_EXAMPLES[key] || STYLE_EXAMPLES[key.replace("__", "/")] || mmFolkScroll;
}
