/**
 * 4 Locked Anti-Slop 9:16 Editorial Layout Builders for TheAloofPterodactyl.
 * Data-driven components targeting 1080x1920 vertical frames with unobstructed
 * caption band (y = 1170..1360px) and TikTok/Reels safe margins.
 */

export const PALETTE = Object.freeze({
  charcoal: "#0B0B0C",
  slate: "#14181E",
  cream: "#F2E8D5",
  crimson: "#D93829",
  brass: "#C89D4C",
  teal: "#2B5B6C",
});

function createNode(doc, tag, className, text) {
  const el = doc.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}

function appendSpecimenHeader(doc, parent, { specimenId, metaText }) {
  const bar = createNode(doc, "header", "ml-specimen-bar");
  const idEl = createNode(doc, "span", "ml-specimen-id", specimenId);
  const metaEl = createNode(doc, "span", "ml-specimen-meta", metaText);
  bar.append(idEl, metaEl);
  parent.append(bar);
  return { bar, idEl, metaEl };
}

/**
 * 1. Dossier Layout: Asymmetric specimen header, Archive Cream document card
 * with 1px vector crop marks, highlight-wipe evidence text, and off-center pull-stat.
 */
export function layoutDossier(container, data = {}) {
  const doc = container.ownerDocument;
  const root = createNode(doc, "section", "ml-layout ml-layout--dossier");
  const safe = createNode(doc, "div", "ml-safe-frame");
  root.append(safe);

  const headerRefs = appendSpecimenHeader(doc, safe, {
    specimenId: data.specimenId ?? "HUMAN TRAP #014",
    metaText: data.metaText ?? "DOSSIER // REC. 1998",
  });

  const card = createNode(doc, "article", "ml-dossier-card");
  for (const pos of ["tl", "tr", "bl", "br"]) {
    card.append(createNode(doc, "span", `ml-crop-mark ml-crop-mark--${pos}`));
  }

  const kicker = createNode(doc, "div", "ml-dossier-kicker", data.kicker ?? "EXHIBIT A // BEHAVIORAL ASYMMETRY");
  const title = createNode(doc, "h1", "ml-dossier-title", data.title ?? "The fee is designed to disappear inside the checkout total.");

  const body = createNode(doc, "p", "ml-dossier-body");
  const prefix = doc.createTextNode((data.bodyPrefix ?? "Users anchor on the ") + " ");
  const highlightSpan = createNode(doc, "span", "ml-dossier-highlight", data.highlightText ?? "base sticker price");
  const suffix = doc.createTextNode(" " + (data.bodySuffix ?? "long before hidden surcharges surface at confirmation."));
  body.append(prefix, highlightSpan, suffix);

  card.append(kicker, title, body);
  safe.append(card);

  const statBox = createNode(doc, "aside", "ml-dossier-stat");
  const statValue = createNode(doc, "div", "ml-dossier-stat-value", data.statValue ?? "+38.4%");
  const statLabel = createNode(doc, "div", "ml-dossier-stat-label", data.statLabel ?? "CART COMPLETION UNDER DRIP PRICING");
  statBox.append(statValue, statLabel);
  safe.append(statBox);
  container.append(root);

  return {
    el: root,
    refs: {
      safe,
      header: headerRefs.bar,
      specimenId: headerRefs.idEl,
      card,
      kicker,
      title,
      body,
      highlightSpan,
      statBox,
      statValue,
      statLabel,
    },
    destroy() { root.remove(); },
  };
}

/**
 * 2. Split Ledger Layout: Stark 1px hairline grid contrasting Claim vs. Reality
 * with rolling tabular monospace numbers.
 */
export function layoutSplitLedger(container, data = {}) {
  const doc = container.ownerDocument;
  const root = createNode(doc, "section", "ml-layout ml-layout--ledger");
  const safe = createNode(doc, "div", "ml-safe-frame");
  root.append(safe);

  const headerRefs = appendSpecimenHeader(doc, safe, {
    specimenId: data.specimenId ?? "AUDIT LEDGER // 02",
    metaText: data.metaText ?? "CLAIM VS. REALITY",
  });

  const grid = createNode(doc, "div", "ml-ledger-grid");
  const cols = createNode(doc, "div", "ml-ledger-cols");
  cols.append(
    createNode(doc, "div", "ml-ledger-col-head ml-ledger-col-head--claim", data.leftHeader ?? "STATED CLAIM"),
    createNode(doc, "div", "ml-ledger-col-head ml-ledger-col-head--reality", data.rightHeader ?? "ACTUAL LEDGER")
  );
  grid.append(cols);

  const rowsData = data.rows ?? [
    { claimNum: "$49.00", claimNote: "Advertised base pass", realNum: "$74.80", realNote: "Mandatory service + facility fee" },
    { claimNum: "0.0%", claimNote: "Quoted cancel penalty", realNum: "28.5%", realNote: "Forfeited non-refundable credit" },
    { claimNum: "12 MIN", claimNote: "Promised wait queue", realNum: "94 MIN", realNote: "Dynamic surge lockout window" },
  ];

  const rows = [];
  const claimNums = [];
  const realNums = [];
  for (const r of rowsData) {
    const rowEl = createNode(doc, "div", "ml-ledger-row");
    const leftCell = createNode(doc, "div", "ml-ledger-cell ml-ledger-cell--claim");
    const cNum = createNode(doc, "div", "ml-ledger-num ml-ledger-num--claim", r.claimNum);
    const cNote = createNode(doc, "div", "ml-ledger-note", r.claimNote);
    leftCell.append(cNum, cNote);

    const rightCell = createNode(doc, "div", "ml-ledger-cell ml-ledger-cell--reality");
    const rNum = createNode(doc, "div", "ml-ledger-num ml-ledger-num--reality", r.realNum);
    const rNote = createNode(doc, "div", "ml-ledger-note", r.realNote);
    rightCell.append(rNum, rNote);

    rowEl.append(leftCell, rightCell);
    grid.append(rowEl);
    rows.push(rowEl);
    claimNums.push(cNum);
    realNums.push(rNum);
  }
  safe.append(grid);

  const verdictBar = createNode(doc, "div", "ml-ledger-verdict");
  const verdictTag = createNode(doc, "span", "ml-type-mono", data.verdictTag ?? "NET VARIANCE");
  verdictTag.style.fontSize = "28px";
  verdictTag.style.color = PALETTE.brass;
  const verdictValue = createNode(doc, "span", "ml-type-display", data.verdictValue ?? "+52.6% EXTRACTION");
  verdictValue.style.fontSize = "34px";
  verdictValue.style.color = PALETTE.crimson;
  verdictBar.append(verdictTag, verdictValue);
  safe.append(verdictBar);
  container.append(root);

  return {
    el: root,
    refs: {
      safe,
      header: headerRefs.bar,
      grid,
      rows,
      claimNums,
      realNums,
      verdictBar,
      verdictValue,
    },
    destroy() { root.remove(); },
  };
}

/**
 * 3. Blueprint Layout: Full-bleed 1080x1920 3D viewport underneath floating SVG
 * callout leader lines, corner telemetry ticks, and tactical HUD badges.
 */
export function layoutBlueprint(container, data = {}) {
  const doc = container.ownerDocument;
  const root = createNode(doc, "section", "ml-layout ml-layout--blueprint");

  // Full-bleed 3D viewport canvas host
  const viewportSlot = createNode(doc, "div", "ml-blueprint-viewport");
  viewportSlot.setAttribute("data-slot", "viewport-3d");
  root.append(viewportSlot);

  const safe = createNode(doc, "div", "ml-safe-frame ml-blueprint-overlay-frame");
  root.append(safe);

  const headerRefs = appendSpecimenHeader(doc, safe, {
    specimenId: data.specimenId ?? "SCHEMATIC // 03",
    metaText: data.metaText ?? "SPATIAL TEARDOWN",
  });

  const stage = createNode(doc, "div", "ml-blueprint-stage");
  safe.append(stage);

  const svgNS = "http://www.w3.org/2000/svg";
  const svg = doc.createElementNS(svgNS, "svg");
  svg.setAttribute("class", "ml-blueprint-svg");
  svg.setAttribute("viewBox", "0 0 1080 1920");

  // Floating SVG callout leader lines pointing from focal 3D center to right-side badges
  const pathSpecs = data.leaderPaths ?? [
    "M 455 560 L 545 430 L 610 430",
    "M 510 695 L 560 695 L 610 695",
    "M 455 860 L 545 935 L 610 935",
  ];
  const leaderPaths = [];
  for (const d of pathSpecs) {
    const p = doc.createElementNS(svgNS, "path");
    p.setAttribute("d", d);
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", PALETTE.brass);
    p.setAttribute("stroke-width", "2.5");
    svg.appendChild(p);
    leaderPaths.push(p);
  }

  // Subtle floating tactical reticle centered over the 3D focal region
  const reticle = doc.createElementNS(svgNS, "path");
  reticle.setAttribute("d", "M 450 660 L 450 730 M 415 695 L 485 695");
  reticle.setAttribute("fill", "none");
  reticle.setAttribute("stroke", PALETTE.teal);
  reticle.setAttribute("stroke-width", "2");
  svg.appendChild(reticle);

  const calloutsSpec = data.callouts ?? [
    { tag: "NODE A //", val: "ANCHOR LOCK", top: 382 },
    { tag: "NODE B //", val: "TORQUE AXIS", top: 645 },
    { tag: "NODE C //", val: "MARGIN BIAS", top: 885 },
  ];
  const calloutEls = [];
  for (const c of calloutsSpec) {
    const box = createNode(doc, "div", "ml-blueprint-callout");
    box.style.top = `${c.top}px`;
    box.append(
      createNode(doc, "div", "ml-blueprint-callout-tag", c.tag),
      createNode(doc, "div", "ml-blueprint-callout-val", c.val)
    );
    root.append(box);
    calloutEls.push(box);
  }

  const telemetry = createNode(doc, "div", "ml-blueprint-telemetry");
  telemetry.append(
    createNode(doc, "span", "", data.coords ?? "37.77°N // 122.42°W"),
    createNode(doc, "span", "", data.scaleText ?? "SCALE 1:1.0M")
  );

  root.append(svg, telemetry);
  container.append(root);

  return {
    el: root,
    refs: {
      safe,
      header: headerRefs.bar,
      specimenId: headerRefs.idEl,
      metaText: headerRefs.metaEl,
      stage,
      viewportSlot,
      svg,
      leaderPaths,
      reticle,
      calloutEls,
      telemetry,
    },
    destroy() { root.remove(); },
  };
}

/**
 * 4. Kinetic Punch Layout: Off-center oversized display figure locked inside a 1px
 * vector bounding box, scramble-to-resolve subtitle, and crimson verdict stamp slot.
 */
export function layoutKineticPunch(container, data = {}) {
  const doc = container.ownerDocument;
  const root = createNode(doc, "section", "ml-layout ml-layout--punch");
  const safe = createNode(doc, "div", "ml-safe-frame");
  root.append(safe);

  const headerRefs = appendSpecimenHeader(doc, safe, {
    specimenId: data.specimenId ?? "VERDICT // 04",
    metaText: data.metaText ?? "FINAL DETERMINATION",
  });

  const heroWrap = createNode(doc, "div", "ml-punch-hero-wrap");
  const figure = createNode(doc, "div", "ml-punch-figure", data.figure ?? "91.4%");
  const unit = createNode(doc, "div", "ml-punch-unit", data.unit ?? "LOCKED INTO AUTO-RENEW");
  heroWrap.append(figure, unit);
  safe.append(heroWrap);

  const subtitle = createNode(doc, "div", "ml-punch-subtitle", data.subtitle ?? "CANCELLATION FRICTION EXCEEDS SIGNUP BY 14X");
  safe.append(subtitle);

  const stamp = createNode(doc, "div", "ml-punch-stamp", data.stampText ?? "APPROVED TRAP");
  safe.append(stamp);
  container.append(root);

  return {
    el: root,
    refs: {
      safe,
      header: headerRefs.bar,
      bboxTarget: heroWrap,
      figure,
      unit,
      scrambleEl: subtitle,
      stampEl: stamp,
    },
    destroy() { root.remove(); },
  };
}
