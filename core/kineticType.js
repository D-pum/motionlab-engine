export function maskSlideUp(tl, el, startTime, {
  duration = 0.28,
  yPercent = 110,
  ease = "expo.out",
} = {}) {
  const mask = el.ownerDocument.createElement("div");
  const display = el.ownerDocument.defaultView.getComputedStyle(el).display;
  mask.style.display = display.startsWith("inline") ? "inline-block" : "block";
  mask.style.overflow = "hidden";
  el.before(mask);
  mask.append(el);
  tl.fromTo(el, { yPercent }, { yPercent: 0, duration, ease }, startTime);
}

export function highlighterSweep(tl, el, startTime, {
  color = "#ff5a1f",
  duration = 0.24,
  skewDeg = -4,
} = {}) {
  if (el.ownerDocument.defaultView.getComputedStyle(el).position === "static") {
    el.style.position = "relative";
  }
  el.style.isolation = "isolate";
  const marker = el.ownerDocument.createElement("span");
  marker.setAttribute("aria-hidden", "true");
  Object.assign(marker.style, {
    position: "absolute",
    inset: "0.2em -0.08em 0.08em",
    zIndex: "-1",
    pointerEvents: "none",
    backgroundColor: color,
    transformOrigin: "left center",
  });
  el.prepend(marker);
  tl.fromTo(marker, { scaleX: 0, skewX: skewDeg }, {
    scaleX: 1,
    skewX: skewDeg,
    duration,
    ease: "power3.out",
  }, startTime);
}

export function odometerNumber(tl, el, from, to, startTime, {
  duration = 0.7,
  prefix = "",
  suffix = "",
  decimals = 0,
  formatCommas = true,
  ease = "power2.out",
} = {}) {
  const proxy = { val: from };
  let value = from;
  function render() {
    const fixed = proxy.val.toFixed(decimals);
    const [whole, fraction] = fixed.split(".");
    const grouped = formatCommas ? whole.replace(/\B(?=(\d{3})+$)/g, ",") : whole;
    const text = prefix + grouped + (fraction === undefined ? "" : "." + fraction) + suffix;
    if (el.textContent !== text) el.textContent = text;
  }
  // GSAP can suppress onUpdate during a seek. Updating on assignment covers those seeks too.
  Object.defineProperty(proxy, "val", {
    get: () => value,
    set(next) {
      value = next;
      render();
    },
  });
  render();
  tl.fromTo(proxy, { val: from }, {
    val: to,
    duration,
    ease,
    onUpdate: render,
    immediateRender: false,
  }, startTime);
}

export function stampSlam(tl, el, startTime, {
  duration = 0.18,
  startScale = 1.65,
  angle = -3.5,
} = {}) {
  tl.fromTo(el, { scale: startScale, opacity: 0, rotation: angle }, {
    scale: 1,
    opacity: 1,
    rotation: 0,
    duration,
    ease: "expo.out",
  }, startTime);
}
