import * as THREE from "../vendor/three/build/three.module.js";

export function init3DComposition({
  compositionId,
  mountFn,
  rootEl,
  stageEl,
  overlayEl,
  badgeText = "",
  duration = 5.0,
  params = {},
}) {
  const hostEl = rootEl?.parentElement;
  const hostW = Number(hostEl?.getAttribute?.("data-width")) || hostEl?.clientWidth || 0;
  const hostH = Number(hostEl?.getAttribute?.("data-height")) || hostEl?.clientHeight || 0;
  const rootRect = rootEl?.getBoundingClientRect?.() || { width: 0, height: 0 };
  const width = Math.round(hostW || rootRect.width || window.innerWidth || 1080);
  const height = Math.round(hostH || rootRect.height || window.innerHeight || 1920);

  if (badgeText && overlayEl) {
    const padX = width > height ? Math.round(width * 0.06) : 138;
    const padTop = width > height ? Math.round(height * 0.08) : 308;
    const maxW = width > height ? Math.round(width * 0.6) : (805 - padX);
    const badge = document.createElement("div");
    badge.style.cssText = [
      "position:absolute",
      `left:${padX}px`,
      `top:${padTop}px`,
      `max-width:${maxW}px`,
      "padding:8px 14px",
      "background:rgba(12,18,28,0.88)",
      "border:2px solid #38BDF8",
      "color:#F8FAFC",
      "font:700 28px 'IBM Plex Mono', monospace",
      "white-space:nowrap",
      "overflow:hidden",
      "text-overflow:ellipsis",
      "border-radius:6px",
      "pointer-events:none",
    ].join(";");
    badge.textContent = badgeText;
    overlayEl.appendChild(badge);
  }

  const instance = mountFn({
    THREE,
    container: stageEl,
    overlayContainer: overlayEl,
    width,
    height,
    duration,
    params,
  });

  const refreshAudit = (tSec) => {
    const st = instance.getAuditState(tSec);
    window.MOTIONLAB_3D_AUDIT = {
      ...st,
      canvas: instance.renderer.domElement,
      ready: true,
      seek: (s) => {
        instance.seek(s);
        const cur = instance.getAuditState(s);
        Object.assign(window.MOTIONLAB_3D_AUDIT, cur);
      },
      dispose: instance.dispose,
    };
  };

  refreshAudit(0);

  if (window.gsap) {
    const state = { t: 0 };
    const tl = window.gsap.timeline({ paused: true });
    tl.fromTo(
      state,
      { t: 0 },
      {
        t: duration,
        duration,
        ease: "none",
        onUpdate: () => {
          instance.seek(state.t);
          refreshAudit(state.t);
        },
      },
      0
    );
    window.__timelines = window.__timelines || {};
    window.__timelines[compositionId] = tl;
  }

  window.addEventListener("hf-seek", (ev) => {
    const tSec = Number(ev?.detail?.time ?? 0);
    instance.seek(tSec);
    refreshAudit(tSec);
  });

  return instance;
}
