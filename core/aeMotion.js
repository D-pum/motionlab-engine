/**
 * Seekable AE-style motion for HyperFrames. All clocks are in seconds and all
 * screen distances are in composition pixels. No ticker, shaders or dependencies.
 */
export const CAMERA_DEPTH = Object.freeze({ background: 0.55, hero: 1, type: 1.2 });

const clamp = (value, min = 0, max = 1) => Math.max(min, Math.min(max, value));
const TAU = Math.PI * 2;
let domFilterCount = 0;

// Invert the time coordinate of the two 85% influence handles. This gives the
// same steep S-curve as the AE-style cubic-bezier(.85, 0, .15, 1).
export function whipInOut(progress) {
  const p = clamp(progress);
  if (p === 0 || p === 1) return p;
  let low = 0;
  let high = 1;
  for (let i = 0; i < 20; i++) {
    const t = (low + high) / 2;
    const inverted = 1 - t;
    const x = 3 * inverted * inverted * t * 0.85 + 3 * inverted * t * t * 0.15 + t ** 3;
    if (x < p) low = t;
    else high = t;
  }
  const t = (low + high) / 2;
  return t * t * (3 - 2 * t);
}

const EXPONENT = 10;
const EXP_RANGE = 2 ** EXPONENT - 1;
export const whipIn = p => (2 ** (EXPONENT * clamp(p)) - 1) / EXP_RANGE;
export const whipOut = p => 1 - whipIn(1 - clamp(p));

/** Normalized snap easing: 0 -> 1.03 -> 1. Suitable for GSAP ease functions. */
export function snapLock(progress) {
  const p = clamp(progress);
  const peakAt = 0.62;
  return p <= peakAt
    ? 1.03 * whipOut(p / peakAt)
    : 1 + 0.03 * (1 - whipOut((p - peakAt) / (1 - peakAt)));
}

export function registerAEEases(gsap) {
  gsap.registerEase("ae.whip", whipInOut);
  gsap.registerEase("ae.in", whipIn);
  gsap.registerEase("ae.out", whipOut);
  gsap.registerEase("ae.snap", snapLock);
}

const eventTime = event => typeof event === "number" ? event : event?.t;
const eventStrength = event => typeof event === "number" ? 1 : clamp(event?.strength ?? 1);

/**
 * A peak on the hit frame, one frame of anticipation and five of settle.
 * Overlapping hits use the strongest kick so scale never exceeds 1.035.
 */
export function cutPunch(t, cutTimestamps = [], { fps = 30 } = {}) {
  let weight = 0;
  for (const event of cutTimestamps) {
    const frames = (t - eventTime(event)) * fps;
    if (frames < -1 || frames >= 5 || !Number.isFinite(frames)) continue;
    const impulse = frames < 0 ? whipIn(frames + 1) : 1 - whipOut(frames / 5);
    weight = Math.max(weight, impulse * eventStrength(event));
  }
  return 1 + 0.035 * weight;
}

const tokensOf = text => String(text).toLowerCase().replace(/’/g, "'").match(/[\p{L}\p{N}]+(?:'[\p{L}\p{N}]+)?/gu) ?? [];

/** Find exact words or phrases in MotionLab's {w, s, e} word-timing array. */
export function wordHits(words, phrases, { strength = 0.75 } = {}) {
  const targets = (typeof phrases === "string" ? [phrases] : phrases).map(tokensOf);
  const wordsWithTime = words.flatMap(word => tokensOf(word.w).map(token => ({ token, t: word.s })));
  const hits = new Set();
  for (let i = 0; i < wordsWithTime.length; i++) {
    if (!Number.isFinite(wordsWithTime[i].t)) continue;
    if (targets.some(target => target.length && target.every((token, j) => wordsWithTime[i + j]?.token === token))) {
      hits.add(wordsWithTime[i].t);
    }
  }
  return [...hits].sort((a, b) => a - b).map(t => ({ t, strength: clamp(strength) }));
}

function depthOf(depth) {
  if (typeof depth === "string") return Object.hasOwn(CAMERA_DEPTH, depth) ? CAMERA_DEPTH[depth] : 1;
  return Number.isFinite(depth) ? depth : 1;
}

/** Project a global camera sample onto a single 2D depth plane. */
export function cameraLayer(state, depth = 1) {
  const z = depthOf(depth);
  return {
    x: state.x * z,
    y: state.y * z,
    rotation: state.rotation * z,
    scale: Math.max(0.2, 1 + (state.scale - 1) * z),
  };
}

function coverScale(transform, width, height) {
  const cos = Math.cos(transform.rotation);
  const sin = Math.sin(transform.rotation);
  const x = Math.abs(cos * transform.x + sin * transform.y);
  const y = Math.abs(-sin * transform.x + cos * transform.y);
  return Math.max(
    (Math.abs(cos) * width + Math.abs(sin) * height + 2 * x) / width,
    (Math.abs(sin) * width + Math.abs(cos) * height + 2 * y) / height,
  );
}

function prepareLayer(state, depth, cover, width, height) {
  const transform = cameraLayer(state, depth);
  if (cover) transform.scale = Math.max(transform.scale, coverScale(transform, width, height));
  return transform;
}

/**
 * Create one virtual camera per production. Each scene gets a fresh 1.5–3%
 * push, while global handheld sway and authored whip momentum carry across cuts.
 * A transition is {t, duration, x, y, zoom, kind}; zoom is a log-scale travel.
 */
export function createVirtualCamera({
  duration,
  width = 1920,
  height = 1080,
  fps = 30,
  push = 0.025,
  handheld = 1,
  cutTimestamps = [],
  emphasis = [],
  transitions = [],
  motionBlur = true,
  flashes = true,
} = {}) {
  if (!(Number.isFinite(duration) && duration > 0 && width > 0 && height > 0 && fps > 0)) {
    throw new RangeError("A virtual camera requires a positive duration, frame size and fps.");
  }
  const amount = clamp(push, 0.015, 0.03);
  const sway = clamp(handheld);
  const moves = transitions.map(move => ({
    t: move.t,
    duration: Math.max(2 / fps, move.duration ?? 0.32),
    x: move.x ?? (move.kind === "radial" ? 0 : width * 0.14),
    y: move.y ?? 0,
    zoom: move.zoom ?? (move.kind === "directional" ? 0 : 0.22),
  })).filter(move => Number.isFinite(move.t));
  const cutEvents = [...cutTimestamps, ...moves.map(move => move.t)];
  const cuts = [...new Set(cutEvents.map(eventTime).filter(t => Number.isFinite(t) && t > 0 && t < duration))].sort((a, b) => a - b);
  const starts = [0, ...cuts, duration];
  const hits = [...cutEvents, ...emphasis];
  let snapshot;
  let channel;
  const domFilters = new WeakMap();

  function sample(time) {
    const t = clamp(time, 0, duration);
    let shot = 0;
    while (shot + 1 < starts.length - 1 && t >= starts[shot + 1]) shot++;
    const shotLength = starts[shot + 1] - starts[shot];
    const progress = clamp((t - starts[shot]) / shotLength);
    const baseScale = 1 + amount * progress;

    // Low-frequency, incommensurate waves keep the frame alive throughout holds.
    const xPhase = TAU * 0.29 * t;
    const yPhase = TAU * 0.37 * t + 0.8;
    const rollPhase = TAU * 0.23 * t + 1.2;
    let x = width * sway * (0.0017 * Math.sin(xPhase) + 0.0009 * Math.sin(yPhase));
    let y = height * sway * (0.0021 * Math.cos(yPhase) + 0.0008 * Math.sin(rollPhase));
    const rotation = sway * 0.0014 * Math.sin(rollPhase);
    let vx = width * sway * TAU * (0.0017 * 0.29 * Math.cos(xPhase) + 0.0009 * 0.37 * Math.cos(yPhase));
    let vy = height * sway * TAU * (-0.0021 * 0.37 * Math.sin(yPhase) + 0.0008 * 0.23 * Math.cos(rollPhase));
    let zoom = 0;
    let zoomVelocity = amount / shotLength / baseScale;
    let flash = 0;

    for (const move of moves) {
      const dt = t - move.t;
      const u = dt / move.duration + 0.5;
      if (u > 0 && u < 1) {
        // Same screen velocity just before and after the edit. The offset
        // switches sides at the cut, where the incoming shot takes over.
        const travel = whipInOut(u) - (dt >= 0 ? 1 : 0);
        const epsilon = 0.002;
        const speed = (whipInOut(u + epsilon) - whipInOut(u - epsilon)) / (2 * epsilon * move.duration);
        x += move.x * travel;
        y += move.y * travel;
        zoom += move.zoom * travel;
        vx += move.x * speed;
        vy += move.y * speed;
        zoomVelocity += move.zoom * speed;
      }
      if (flashes && dt >= -1e-9 && dt < 2 / fps - 1e-9) {
        flash = Math.max(flash, dt < 1 / fps - 1e-9 ? 1 : 0.46);
      }
    }

    const punch = cutPunch(t, hits, { fps });
    const epsilon = 0.25 / fps;
    zoomVelocity += (cutPunch(t + epsilon, hits, { fps }) - cutPunch(t - epsilon, hits, { fps })) / (2 * epsilon * punch);
    // 180-degree shutter, bounded to avoid costly/smeared full-frame effects.
    const blurX = motionBlur ? clamp(vx / (2 * fps), -18, 18) : 0;
    const blurY = motionBlur ? clamp(vy / (2 * fps), -18, 18) : 0;
    const radialBlur = motionBlur ? clamp(zoomVelocity / (2 * fps), -0.024, 0.024) : 0;
    return {
      time: t, shot, progress, x, y, rotation, scale: baseScale * punch * Math.exp(zoom),
      punch, velocity: { x: vx, y: vy, zoom: zoomVelocity },
      blur: { x: blurX, y: blurY, zoom: radialBlur },
      flash: { exposure: flash * 0.18, chromaticPx: flash ? Math.max(1, Math.round(flash * 4)) : 0 },
    };
  }

  function drawLayer(ctx, layer, state, index) {
    const source = layer.source;
    const depth = depthOf(layer.depth);
    const cover = layer.cover ?? index === 0;
    const transform = prepareLayer(state, depth, cover, width, height);
    const blur = state.blur;
    const blurred = Math.hypot(blur.x, blur.y) + Math.abs(blur.zoom) * Math.min(width, height) / 2 > 0.85;
    const opacity = clamp(layer.opacity ?? 1);

    function draw(tap, alpha) {
      const x = transform.x + tap * blur.x * depth;
      const y = transform.y + tap * blur.y * depth;
      const rotation = transform.rotation;
      const scale = transform.scale * Math.exp(tap * blur.zoom * depth);
      const fitted = cover ? Math.max(scale, coverScale({ x, y, rotation }, width, height)) : scale;
      ctx.save();
      ctx.globalAlpha = opacity * alpha;
      ctx.translate(width / 2 + x, height / 2 + y);
      ctx.rotate(rotation);
      ctx.scale(fitted, fitted);
      ctx.drawImage(source, -width / 2, -height / 2, width, height);
      ctx.restore();
    }

    draw(0, 1);
    // Only moving frames receive two additional native drawImage samples.
    if (blurred) {
      draw(-1, 0.22);
      draw(1, 0.22);
    }
  }

  function applyFlash(ctx, flash) {
    if (!flash.exposure) return;
    const canvas = ctx.canvas;
    const create = () => canvas.ownerDocument?.createElement("canvas") ?? new OffscreenCanvas(canvas.width, canvas.height);
    snapshot ??= create();
    channel ??= create();
    for (const buffer of [snapshot, channel]) {
      if (buffer.width !== canvas.width) buffer.width = canvas.width;
      if (buffer.height !== canvas.height) buffer.height = canvas.height;
    }
    const copy = snapshot.getContext("2d");
    const tint = channel.getContext("2d");
    copy.clearRect(0, 0, canvas.width, canvas.height);
    copy.drawImage(canvas, 0, 0);
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    // Actual channel separation, for the two flash frames only. No readback or shaders.
    ctx.globalCompositeOperation = "lighter";
    for (const [color, offset] of [["#ff0000", -flash.chromaticPx], ["#00ff00", 0], ["#0000ff", flash.chromaticPx]]) {
      tint.globalCompositeOperation = "source-over";
      tint.drawImage(snapshot, 0, 0);
      tint.globalCompositeOperation = "multiply";
      tint.fillStyle = color;
      tint.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(channel, offset * canvas.width / width, 0);
    }
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = "rgba(255,255,255," + flash.exposure + ")";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.restore();
  }

  /** Composite full-frame Canvas, image or video layers into the output canvas. */
  function paint(ctx, layers, time) {
    const state = sample(time);
    ctx.save();
    ctx.setTransform(ctx.canvas.width / width, 0, 0, ctx.canvas.height / height, 0, 0);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, width, height);
    for (const [index, layer] of layers.entries()) drawLayer(ctx, layer, state, index);
    ctx.restore();
    applyFlash(ctx, state.flash);
    return state;
  }

  function filtersFor(root) {
    if (domFilters.has(root)) return domFilters.get(root);
    const doc = root.ownerDocument;
    const svg = doc.createElementNS("http://www.w3.org/2000/svg", "svg");
    const id = "motionlab-ae-" + (++domFilterCount);
    svg.setAttribute("width", "0");
    svg.setAttribute("height", "0");
    svg.setAttribute("aria-hidden", "true");
    svg.style.cssText = "position:absolute;pointer-events:none;overflow:hidden";
    const red = "1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0";
    const green = "0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0";
    const blue = "0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0";
    svg.innerHTML = '<defs><filter id="' + id + '-blur" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">' +
      '<feGaussianBlur stdDeviation="0 0"/></filter>' +
      '<filter id="' + id + '-flash" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB">' +
      '<feGaussianBlur stdDeviation="0 0" result="soft"/>' +
      '<feColorMatrix in="soft" values="' + red + '" result="red"/><feOffset in="red" dx="0" result="redShift"/>' +
      '<feColorMatrix in="soft" values="' + green + '" result="green"/>' +
      '<feColorMatrix in="soft" values="' + blue + '" result="blue"/><feOffset in="blue" dx="0" result="blueShift"/>' +
      '<feBlend in="redShift" in2="green" mode="screen" result="rg"/><feBlend in="rg" in2="blueShift" mode="screen"/>' +
      '</filter></defs>';
    root.appendChild(svg);
    const filters = {
      id, blur: svg.querySelectorAll("feGaussianBlur"),
      offsets: svg.querySelectorAll("feOffset"),
    };
    domFilters.set(root, filters);
    return filters;
  }

  /** Apply the same global camera to camera-only DOM wrappers. */
  function applyDOM(root, time) {
    const state = sample(time);
    for (const element of root.querySelectorAll("[data-ae-depth]")) {
      const name = element.dataset.aeDepth;
      const depth = Object.hasOwn(CAMERA_DEPTH, name) ? name : Number(name || 1);
      const transform = prepareLayer(state, depth, element.hasAttribute("data-ae-cover"), width, height);
      element.style.transformOrigin = "center";
      element.style.transform = "translate3d(" + transform.x + "px," + transform.y + "px,0) rotate(" + transform.rotation + "rad) scale(" + transform.scale + ")";
    }
    // Axis-weighted native Gaussian blur and actual channel offsets for DOM.
    // paint() samples the source along the zoom ray for spatial radial blur.
    const radial = Math.abs(state.blur.zoom) * Math.min(width, height) * 0.1;
    const x = Math.min(8, Math.abs(state.blur.x) * 0.4 + radial);
    const y = Math.min(8, Math.abs(state.blur.y) * 0.4 + radial);
    if (Math.hypot(x, y) > 0.85 || state.flash.exposure) {
      const filters = filtersFor(root);
      for (const blur of filters.blur) blur.setAttribute("stdDeviation", x + " " + y);
      const flashing = Boolean(state.flash.exposure);
      root.style.filter = 'url("#' + filters.id + (flashing ? '-flash") brightness(' + (1 + state.flash.exposure) + ')' : '-blur")');
      if (flashing) {
        filters.offsets[0].setAttribute("dx", -state.flash.chromaticPx);
        filters.offsets[1].setAttribute("dx", state.flash.chromaticPx);
      }
    } else {
      root.style.filter = "none";
    }
    return state;
  }

  return { duration, sample, paint, applyDOM };
}

/** Bind a scene to the global clock even when HyperFrames suppresses GSAP callbacks. */
export function bindCameraTimeline(tl, camera, apply, {
  startTime = 0,
  timeOffset = 0,
  duration = camera.duration - timeOffset,
} = {}) {
  let time = 0;
  const clock = {
    get time() { return time; },
    set time(value) {
      time = value;
      apply(camera.sample(timeOffset + value), timeOffset + value);
    },
  };
  apply(camera.sample(timeOffset), timeOffset);
  tl.fromTo(clock, { time: 0 }, { time: duration, duration, ease: "none", immediateRender: false }, startTime);
}
