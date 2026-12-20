"""Closed-loop 3-frame (540x960) visual preflight for Three.js/HyperFrames and Blender Eevee beats."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDITS_DIR = REPO_ROOT / "workflows" / "audits"
SAND3D_PYTHON = REPO_ROOT / "tools" / "sand3d" / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
BLENDER_EEVEE_PY = REPO_ROOT / "tools" / "blender_eevee.py"

for p in (AUDITS_DIR,):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

# Reference 1080x1920 safe zones (half-res 540x960 multiplies by 0.5)
CAPTION_BAND_Y = (1155, 1375)
SAFE_LEFT_PX = 132
SAFE_RIGHT_MARGIN_PX = 265  # x <= 1080 - 265 = 815
SAFE_TOP_PX = 298


def _decode_rgb_540x960(img_path: Path) -> np.ndarray:
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(img_path),
            "-vf",
            "scale=540:960:flags=area",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdin=subprocess.DEVNULL,
    )
    arr = np.frombuffer(raw, dtype=np.uint8).reshape((960, 540, 3))
    return arr


def analyze_frame_pixels(img_path: Path, label: str) -> dict[str, Any]:
    rgb = _decode_rgb_540x960(img_path).astype(np.float32)
    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]

    mean_luma = float(np.mean(luma))
    p1, p5, p50, p95, p99 = [float(x) for x in np.percentile(luma, [1, 5, 50, 95, 99])]
    dyn_range = p95 - p5
    wide_range = p99 - p1
    rms_contrast = float(np.std(luma))
    dark_frac = float(np.mean(luma < 5.0))
    white_frac = float(np.mean(luma > 250.0))

    # Hero safe zone at 540x960: x in [66, 408], y in [149, 585]
    hero = luma[149:585, 66:408]
    gx = np.abs(np.diff(hero, axis=1))
    gy = np.abs(np.diff(hero, axis=0))
    hero_edge_energy = float(0.5 * (np.mean(gx) + np.mean(gy)))
    hero_std = float(np.std(hero))

    # Caption band at 540x960: y in [585, 680], x in [59, 435]
    cap_band = luma[585:680, 59:435]
    cap_mean = float(np.mean(cap_band))
    cap_std = float(np.std(cap_band))
    cap_bright_frac = float(np.mean(cap_band > 210.0))

    failures: list[str] = []
    warnings: list[str] = []

    if mean_luma < 3.0 or dark_frac > 0.965:
        failures.append(f"{label}: Black/unlit frame (mean_luma={mean_luma:.1f}, dark_frac={dark_frac:.2%})")
    if white_frac > 0.92:
        failures.append(f"{label}: Clipped white frame (white_frac={white_frac:.2%})")
    if (dyn_range < 14.0 and wide_range < 45.0) or rms_contrast < 7.0:
        failures.append(
            f"{label}: Low phone-scale contrast/silhouette readability (dyn_range={dyn_range:.1f}, p99-p1={wide_range:.1f}, std={rms_contrast:.1f})"
        )
    if hero_edge_energy < 0.45:
        failures.append(f"{label}: Center hero zone has no readable silhouette/edges (edge_energy={hero_edge_energy:.2f})")
    elif hero_edge_energy < 0.7 and hero_std < 8.0:
        warnings.append(f"{label}: Center hero zone looks flat (edge_energy={hero_edge_energy:.2f})")
    if cap_bright_frac > 0.35 and cap_std > 45.0:
        warnings.append(
            f"{label}: High bright clutter in caption band y=1170..1360 (bright={cap_bright_frac:.1%}, std={cap_std:.1f})"
        )

    return {
        "label": label,
        "file": str(img_path),
        "mean_luma": round(mean_luma, 2),
        "p5_p50_p95": [round(p5, 1), round(p50, 1), round(p95, 1)],
        "dynamic_range": round(dyn_range, 2),
        "rms_contrast": round(rms_contrast, 2),
        "hero_edge_energy": round(hero_edge_energy, 2),
        "caption_band_mean_luma": round(cap_mean, 2),
        "caption_band_std": round(cap_std, 2),
        "dark_frac": round(dark_frac, 4),
        "white_frac": round(white_frac, 4),
        "failures": failures,
        "warnings": warnings,
    }


def make_contact_strip(frames: list[Path], out_strip: Path) -> Path | None:
    if len(frames) != 3:
        return None
    out_strip.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(frames[0]),
            "-i",
            str(frames[1]),
            "-i",
            str(frames[2]),
            "-filter_complex",
            "hstack=inputs=3",
            "-q:v",
            "3",
            str(out_strip),
        ],
        check=True,
        stdin=subprocess.DEVNULL,
    )
    return out_strip


def preflight_html(
    html_path: Path,
    *,
    duration: float,
    times: list[float],
    out_dir: Path,
    software: bool = False,
) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright
    from _browser import launch_browser, observe_contexts
    from _stage_server import serve_workspace

    html_path = html_path.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    labels = ["start", "pivot", "climax"]

    t0 = time.perf_counter()
    dom_cap_violations: list[dict[str, Any]] = []
    dom_margin_violations: list[dict[str, Any]] = []
    console_errors: list[str] = []
    frame_paths: list[Path] = []

    cached_browser = Path.home() / "AppData/Local/ms-playwright"
    if cached_browser.is_dir():
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(cached_browser))

    with serve_workspace(REPO_ROOT, html_path) as target_url:
        with sync_playwright() as pw:
            browser = launch_browser(pw, software=software)
            context = browser.new_context(
                viewport={"width": 1080, "height": 1920},
                device_scale_factor=0.5,
            )
            page = context.new_page()
            observe_contexts(page)
            page.route("**/favicon.ico", lambda route: route.fulfill(status=204, body=""))
            page.on("pageerror", lambda err: console_errors.append(f"pageerror: {err}"))
            page.on(
                "console",
                lambda msg: console_errors.append(f"console.{msg.type}: {msg.text}")
                if msg.type == "error" and "favicon.ico" not in msg.text
                else None,
            )

            page.goto(target_url, wait_until="load", timeout=30000)
            page.evaluate(
                r"""async () => {
                  const hosts = Array.from(document.querySelectorAll("[data-composition-src]"));
                  if (hosts.length > 0) {
                    const baseDir = location.href.replace(/[^/]*$/, "");
                    for (const host of hosts) {
                      const src = host.getAttribute("data-composition-src");
                      if (!src) continue;
                      const resp = await fetch(src);
                      if (!resp.ok) continue;
                      const html = await resp.text();
                      const doc = new DOMParser().parseFromString(html, "text/html");
                      const tpl = doc.querySelector("template");
                      if (!tpl) continue;
                      const frag = document.importNode(tpl.content, true);
                      const scripts = Array.from(frag.querySelectorAll("script"));
                      for (const sc of scripts) sc.remove();
                      // Scope sub-composition #root so parent #root background does not paint over lower z-index tracks
                      const subRoot = frag.querySelector("#root");
                      const scopeId = "subroot_" + (host.id || Math.random().toString(36).slice(2));
                      if (subRoot) subRoot.id = scopeId;
                      for (const st of frag.querySelectorAll("style")) {
                        st.textContent = st.textContent.replace(/#root\b/g, "#" + scopeId);
                      }
                      host.appendChild(frag);
                      for (const sc of scripts) {
                        if (sc.src) {
                          const s = document.createElement("script");
                          if (sc.type) s.type = sc.type;
                          s.src = sc.src;
                          document.body.appendChild(s);
                        } else if (sc.type === "module") {
                          const rewritten = sc.textContent.replace(/from\s+(["'])\.\//g, `from $1${baseDir}`);
                          const blob = new Blob([rewritten], { type: "text/javascript" });
                          const url = URL.createObjectURL(blob);
                          try {
                            await import(url);
                          } catch (err) {
                            console.error("module import error:", err);
                          }
                          URL.revokeObjectURL(url);
                        } else {
                          const s = document.createElement("script");
                          s.textContent = sc.textContent;
                          document.body.appendChild(s);
                        }
                      }
                      for (const v of host.querySelectorAll("video")) {
                        v.preload = "auto";
                        v.load();
                        if (v.readyState < 2) {
                          await new Promise((res) => {
                            v.addEventListener("loadeddata", res, { once: true });
                            setTimeout(res, 2000);
                          });
                        }
                      }
                    }
                  } else {
                    const tpl = document.querySelector("template");
                    if (tpl && !document.querySelector('[data-composition-id="main"]')) {
                      if (location.pathname.includes("/compositions/") && !document.querySelector("base")) {
                        const base = document.createElement("base");
                        base.href = "../";
                        document.head.prepend(base);
                      }
                      const host = document.createElement("div");
                      host.style.cssText = "position:relative;width:1080px;height:1920px;overflow:hidden;";
                      host.appendChild(document.importNode(tpl.content, true));
                      document.body.style.margin = "0";
                      document.body.appendChild(host);
                    }
                  }
                  if (window.__hf && window.__hf.buildReady) {
                    const ps = Object.values(window.__hf.buildReady).filter(Boolean);
                    if (ps.length) await Promise.allSettled(ps);
                  }
                }"""
            )
            page.evaluate(
                """async () => {
                  const audit = window.MOTIONLAB_3D_AUDIT || window.VIZ3D_AUDIT || null;
                  if (audit && audit.ready === false) {
                    const start = Date.now();
                    while (audit.ready === false && Date.now() - start < 8000) {
                      await new Promise((r) => setTimeout(r, 50));
                    }
                  }
                  if (document.fonts && document.fonts.ready) {
                    await Promise.race([document.fonts.ready, new Promise((r) => setTimeout(r, 1500))]);
                  }
                }"""
            )

            for idx, (lbl, t_val) in enumerate(zip(labels, times)):
                dom_report = page.evaluate(
                    """async ([t, capBand, margins]) => {
                      // Show/hide hosted sub-composition hosts and seek nested videos
                      const hosts = document.querySelectorAll("[data-composition-src][data-start][data-duration]");
                      for (const host of hosts) {
                        const s = parseFloat(host.getAttribute("data-start") || "0");
                        const d = parseFloat(host.getAttribute("data-duration") || "0");
                        const active = t >= s && t < s + d;
                        host.style.display = active ? "block" : "none";
                        if (active) {
                          const cid = host.getAttribute("data-composition-id");
                          const tl = window.__timelines && cid ? window.__timelines[cid] : null;
                          if (tl && typeof tl.seek === "function") tl.seek(Math.max(0, t - s));
                          for (const v of host.querySelectorAll("video")) {
                            const vs = parseFloat(v.getAttribute("data-start") || "0");
                            const targetVt = Math.max(0, t - s - vs);
                            if (v.readyState >= 1) {
                              v.currentTime = targetVt;
                              await new Promise((res) => {
                                const done = () => res();
                                v.addEventListener("seeked", done, { once: true });
                                setTimeout(done, 250);
                              });
                            }
                          }
                        }
                      }

                      const audit = window.MOTIONLAB_3D_AUDIT || window.VIZ3D_AUDIT || null;
                      if (hosts.length === 0 && audit && typeof audit.seek === "function") {
                        await audit.seek(t);
                      } else {
                        const pending = [];
                        window.dispatchEvent(new CustomEvent("hf-seek", { detail: { time: t, waitUntil: (p) => pending.push(p) } }));
                        if (window.__timelines && hosts.length === 0) {
                          for (const tl of Object.values(window.__timelines)) {
                            if (tl && typeof tl.seek === "function") tl.seek(t);
                          }
                        }
                        if (pending.length) await Promise.allSettled(pending);
                      }
                      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));

                      const capViolations = [];
                      const marginViolations = [];
                      const [capY0, capY1] = capBand;
                      const minLeft = margins.left;
                      const maxRight = 1080 - margins.right;
                      const minTop = margins.top;

                      const nodes = document.querySelectorAll("div, span, p, h1, h2, h3, h4, img, svg");
                      for (const el of nodes) {
                        if (el.closest("[data-layout-ignore]") || el.hasAttribute("data-layout-ignore")) continue;
                        if (el.closest('[data-composition-id="captions"]')) continue;
                        if (el.id === "root" || el.hasAttribute("data-composition-id")) continue;
                        const st = getComputedStyle(el);
                        if (st.display === "none" || st.visibility === "hidden" || parseFloat(st.opacity) < 0.08) continue;
                        const r = el.getBoundingClientRect();
                        if (r.width <= 1 || r.height <= 1) continue;
                        if (r.width >= 920 && r.height >= 1350) continue;

                        const hasText = Array.from(el.childNodes).some(
                          (n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim().length > 0
                        );
                        const tag = el.tagName.toUpperCase();
                        const isMedia = tag === "IMG" || tag === "SVG" || tag === "CANVAS";
                        if (!hasText && !isMedia) continue;

                        const label = (el.id ? "#" + el.id : el.tagName.toLowerCase()) +
                          (hasText ? `("${el.textContent.trim().slice(0, 24)}")` : "");

                        if (r.bottom > capY0 && r.top < capY1) {
                          capViolations.push({ time: t, element: label, top: Math.round(r.top), bottom: Math.round(r.bottom) });
                        }
                        if (hasText && (r.left < minLeft - 2 || r.right > maxRight + 2 || r.top < minTop - 2)) {
                          marginViolations.push({
                            time: t,
                            element: label,
                            left: Math.round(r.left),
                            right: Math.round(r.right),
                            top: Math.round(r.top),
                          });
                        }
                      }
                      return { capViolations, marginViolations };
                    }""",
                    [t_val, list(CAPTION_BAND_Y), {"left": SAFE_LEFT_PX, "right": SAFE_RIGHT_MARGIN_PX, "top": SAFE_TOP_PX}],
                )
                dom_cap_violations.extend(dom_report["capViolations"])
                dom_margin_violations.extend(dom_report["marginViolations"])

                out_png = out_dir / f"preflight_{idx:02d}_{lbl}.png"
                page.screenshot(path=str(out_png), timeout=15000)
                frame_paths.append(out_png)

            context.close()
            browser.close()

    elapsed_s = round(time.perf_counter() - t0, 3)
    return _finalize_preflight(
        mode="html",
        target=str(html_path),
        times=times,
        frame_paths=frame_paths,
        out_dir=out_dir,
        elapsed_s=elapsed_s,
        extra_failures=[
            *[f"Caption safe-band obstruction: {v}" for v in dom_cap_violations],
            *[f"Multi-platform margin violation: {v}" for v in dom_margin_violations],
            *console_errors,
        ],
    )


def preflight_blender(
    scene_script: Path | None,
    *,
    duration: float,
    out_dir: Path,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    py_exe = SAND3D_PYTHON if SAND3D_PYTHON.is_file() else Path(sys.executable)
    meta_json = out_dir / "_blender_preflight_meta.json"
    cmd = [
        str(py_exe),
        str(BLENDER_EEVEE_PY),
        "--preflight",
        "--duration",
        str(duration),
        "--preflight-dir",
        str(out_dir),
        "--json-out",
        str(meta_json),
    ]
    if scene_script is not None:
        cmd.extend(["--scene-script", str(scene_script.resolve())])

    t0 = time.perf_counter()
    subprocess.run(cmd, capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
    elapsed_s = round(time.perf_counter() - t0, 3)

    meta = json.loads(meta_json.read_text(encoding="utf-8"))
    frame_paths = [Path(p) for p in meta["frames"]]
    times = [0.0, round(duration * 0.5, 2), round(max(0.1, duration - 0.05), 2)]

    return _finalize_preflight(
        mode="blender_eevee",
        target=str(scene_script or "default_studio_rig"),
        times=times,
        frame_paths=frame_paths,
        out_dir=out_dir,
        elapsed_s=elapsed_s,
        extra_failures=[],
    )


def _finalize_preflight(
    *,
    mode: str,
    target: str,
    times: list[float],
    frame_paths: list[Path],
    out_dir: Path,
    elapsed_s: float,
    extra_failures: list[str],
) -> dict[str, Any]:
    labels = ["start", "pivot", "climax"]
    frame_stats = [analyze_frame_pixels(p, lbl) for p, lbl in zip(frame_paths, labels)]
    strip_path = make_contact_strip(frame_paths, out_dir / "preflight_strip.jpg")

    failures = list(extra_failures)
    warnings: list[str] = []
    for fs in frame_stats:
        failures.extend(fs["failures"])
        warnings.extend(fs["warnings"])

    if elapsed_s > 5.0:
        warnings.append(f"Preflight took {elapsed_s:.2f}s (> 5.0s target ceiling)")

    return {
        "mode": mode,
        "target": target,
        "resolution": [540, 960],
        "times_s": times,
        "elapsed_s": elapsed_s,
        "within_5s_budget": elapsed_s <= 5.0,
        "passed": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
        "strip_path": str(strip_path) if strip_path else None,
        "frames": frame_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--html", type=Path, help="HyperFrames HTML composition or index.html to preflight")
    group.add_argument("--blender-script", type=Path, help="Blender Eevee scene script to preflight")
    parser.add_argument("--duration", type=float, default=5.0, help="Beat duration in seconds (default 5.0)")
    parser.add_argument("--times", type=str, help="Comma-separated 3 timestamps (start,pivot,climax)")
    parser.add_argument("--out-dir", type=Path, help="Output directory; defaults to a unique review folder")
    parser.add_argument("--software", action="store_true", help="Force software WebGL for HTML preflight")
    parser.add_argument("--json-out", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    if args.out_dir is None:
        parent = REPO_ROOT / "tools" / "temp" / "preflight"
        parent.mkdir(parents=True, exist_ok=True)
        target = args.html or args.blender_script
        args.out_dir = Path(tempfile.mkdtemp(prefix=f"{target.stem}-", dir=parent))
    if args.json_out is None:
        args.json_out = args.out_dir / "preflight.json"

    if args.times:
        times = [float(x.strip()) for x in args.times.split(",")]
        if len(times) != 3:
            parser.error("--times must contain exactly 3 timestamps")
    else:
        times = [0.15, round(args.duration * 0.5, 2), round(max(0.2, args.duration - 0.15), 2)]

    if args.html:
        report = preflight_html(
            args.html,
            duration=args.duration,
            times=times,
            out_dir=args.out_dir,
            software=args.software,
        )
    else:
        report = preflight_blender(
            args.blender_script,
            duration=args.duration,
            out_dir=args.out_dir,
        )

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    if not report["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
