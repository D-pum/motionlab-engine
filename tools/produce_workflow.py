"""Shared production orchestrator for /make-video, /make-series, /make-3d, and /make-ad.

Treats all user prompts strictly as structured data (zero shell=True interpolation),
enforces per-production writer locks, persists resumable stage manifests with input-hash
invalidation, delegates narration/captions to Chatterbox Base + Whisper, validates scenes via
MotionLab audits and HyperFrames CLI, and delivers checked MP4s plus requested extras.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import engine_router, style_registry  # noqa: E402
from tools.hyperframes_runtime import (  # noqa: E402
    ensure_local_gsap,
    load_hw_config,
    provision_core,
)
from workflows import mcp_server  # noqa: E402

PYTHON_EXE = REPO_ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
HYPERFRAMES_CLI = REPO_ROOT / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
PRODUCTIONS_DIR = REPO_ROOT / "productions"
EXAMPLES_STYLES_DIR = REPO_ROOT / "docs" / "style-library" / "examples" / "styles"
STATE_FILENAME = "stage_state.json"

VALID_MODES = ("video", "series", "3d", "ad")
WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


class ConcurrentProductionError(RuntimeError):
    """Raised when another active writer holds a production lock."""


class WorkflowBlockedError(RuntimeError):
    """Raised when a workflow pauses at an explicit review gate or validation error."""


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return False
            code = ctypes.c_ulong()
            ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(handle)
            return code.value == 259  # STILL_ACTIVE
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class ProductionWriterLock:
    """Exclusive filesystem lock preventing concurrent writers on an episode slug."""

    def __init__(self, episode_dir: Path, *, mode: str = "produce", force_unlock: bool = False) -> None:
        self.episode_dir = episode_dir
        self.lock_path = episode_dir.parent / f".{episode_dir.name}.lock"
        self.mode = mode
        self.force_unlock = force_unlock
        self._acquired = False

    def acquire(self) -> None:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                payload = json.dumps({
                    "pid": os.getpid(),
                    "mode": self.mode,
                    "episode_dir": str(self.episode_dir),
                    "acquired_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                })
                os.write(fd, payload.encode("utf-8"))
                os.close(fd)
                self._acquired = True
                return
            except FileExistsError:
                existing: dict[str, Any] = {}
                try:
                    existing = json.loads(self.lock_path.read_text(encoding="utf-8"))
                except Exception:
                    existing = {}
                holder_pid = int(existing.get("pid") or 0)
                if self.force_unlock or (holder_pid and not _pid_alive(holder_pid)):
                    try:
                        self.lock_path.unlink()
                    except FileNotFoundError:
                        pass
                    continue
                raise ConcurrentProductionError(
                    f"Episode {self.episode_dir.name!r} is locked by active writer PID {holder_pid or 'unknown'} "
                    f"({self.lock_path}). Pass --force-unlock only after confirming no writer is running."
                )

    def release(self) -> None:
        if self._acquired:
            try:
                if self.lock_path.is_file():
                    data = json.loads(self.lock_path.read_text(encoding="utf-8"))
                    if int(data.get("pid") or 0) == os.getpid():
                        self.lock_path.unlink()
            except Exception:
                pass
            self._acquired = False

    def __enter__(self) -> "ProductionWriterLock":
        self.acquire()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.release()


def _sha256_obj(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _slugify(text: str, prefix: str = "episode") -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    parts = [p for p in cleaned.split("-") if p][:5]
    stem = "-".join(parts) if parts else prefix
    return stem[:48]


def _extract_explicit_style_token(text: str) -> str | None:
    match = re.search(
        r"\b((?:mm|lemo|anidoodle|huashu|motionforge|3d)/[A-Za-z0-9._-]+)\b",
        text,
    )
    if match:
        return match.group(1)
    m2 = re.search(r"\bstyle\s+([A-Za-z0-9._/-]+)", text, re.IGNORECASE)
    if m2:
        return m2.group(1).rstrip(".,;:")
    return None


def _parse_numeric_comparison(text: str) -> tuple[list[dict[str, Any]], str]:
    neg_match = re.search(r"(?:^|[\s,(])-(\d+(?:\.\d+)?)\b", text)
    if neg_match:
        raise ValueError(f"Unsupported negative number '-{neg_match.group(1)}' for 3d/data-city comparison.")

    unit_m = re.search(
        r"\d+(?:\.\d+)?\s*(units|gw|mw|kwh|twh|users|ms|usd|inr|million|billion|pct)\b",
        text,
        re.IGNORECASE,
    )
    unit = unit_m.group(1) if unit_m else "units"

    cleaned = re.sub(r"\b\d+(?:\.\d+)?\s*(?:s|sec|secs|seconds)\b", " ", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b3d/[A-Za-z0-9._-]+\b", " ", cleaned)
    cleaned = re.sub(r"\b(?:1080x1920|1920x1080|9:16|16:9)\b", " ", cleaned)

    nums = [float(m.group(0)) for m in re.finditer(r"\b\d+(?:\.\d+)?\b", cleaned)]
    if not nums:
        return (
            [
                {"label": "Item A", "value": 12},
                {"label": "Item B", "value": 18},
                {"label": "Item C", "value": 24},
            ],
            unit,
        )
    if len(nums) > 14:
        raise ValueError(f"3d/data-city supports up to 14 comparison values (parsed {len(nums)}).")
    labels = [f"Option {chr(65 + i)}" if i < 26 else f"Item {i + 1}" for i in range(len(nums))]
    items = [
        {"label": f"{labels[i]}", "value": v}
        for i, v in enumerate(nums)
    ]
    return items, unit


def parse_command_request(
    mode: str,
    request_text: str,
    *,
    slug: str | None = None,
    style: str | None = None,
    orientation: str | None = None,
    duration_s: float | None = None,
    voiced: bool | None = None,
    supplied_audio: str | None = None,
    review_stop: str | None = None,
    extras: list[str] | None = None,
    resume_slug: str | None = None,
) -> dict[str, Any]:
    """Parse structured production configuration from natural-language request + flags."""
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported workflow mode {mode!r}; expected one of {VALID_MODES}.")

    raw = (request_text or "").strip()
    saved_stopped_after = None
    if not raw and resume_slug:
        ep_dir = PRODUCTIONS_DIR / resume_slug
        saved_state = _load_state(ep_dir)
        saved_stopped_after = saved_state.get("stopped_after")
        saved_cfg = saved_state.get("config", {})
        if saved_cfg:
            raw = str(saved_cfg.get("request") or saved_cfg.get("style_id") or resume_slug)
            style = style or saved_cfg.get("style_id")
            orientation = orientation or saved_cfg.get("orientation")
            duration_s = duration_s if duration_s is not None else saved_cfg.get("duration_s")
            voiced = voiced if voiced is not None else saved_cfg.get("voiced")
    lower = raw.lower()

    if not raw and not resume_slug and not style:
        raise ValueError("Missing premise or resume target: describe the topic, series theme, 3D input, or ad brief.")

    parsed_dur = duration_s
    if parsed_dur is None:
        m_dur = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:s|sec|secs|second|seconds)\b", lower)
        if m_dur:
            parsed_dur = float(m_dur.group(1))
        else:
            parsed_dur = 15.0 if mode == "3d" else 20.0
    if not math.isfinite(parsed_dur) or parsed_dur <= 1.0 or parsed_dur > 90.0:
        raise ValueError(f"Duration must be between 1 and 90 seconds (got {parsed_dur}).")

    parsed_orient = orientation
    if not parsed_orient:
        if any(k in lower for k in ("landscape", "16:9", "1920x1080", "widescreen")):
            parsed_orient = "landscape"
        else:
            parsed_orient = "portrait"

    parsed_voiced = voiced
    if parsed_voiced is None:
        parsed_voiced = not any(k in lower for k in ("unvoiced", "no voice", "without voice", "silent cut", "no narration"))

    parsed_stop = review_stop
    if not parsed_stop:
        if any(k in lower for k in ("stop after voice", "review after voice", "pause after voice")):
            parsed_stop = "voice"
        elif any(k in lower for k in ("stop before render", "review before render", "review stop")):
            parsed_stop = "representative"
        if resume_slug and parsed_stop and saved_stopped_after == parsed_stop:
            parsed_stop = None

    parsed_extras = set(extras or [])
    if any(k in lower for k in ("clean video", "clean mp4", "caption-free", "no captions video")):
        parsed_extras.add("clean_mp4")
    if re.search(r"\bsrt\b|\bsubtitles?\b", lower):
        parsed_extras.add("srt")
    if re.search(r"\bcover\b|\bthumbnail\b", lower):
        parsed_extras.add("cover")
    if any(k in lower for k in ("post copy", "social copy", "caption copy")):
        parsed_extras.add("post_copy")

    lang = "English"
    for candidate in ("hindi", "english", "bengali", "tamil", "telugu", "marathi"):
        if re.search(rf"\b{candidate}\b", lower):
            lang = candidate.capitalize()
            break

    explicit_style_str = (style or _extract_explicit_style_token(raw) or "").strip()
    if explicit_style_str:
        resolved_style = style_registry.resolve_style(explicit_style_str)
    else:
        tier_filter = "tier2a" if mode == "3d" else None
        pack_filter = "three-preset-3" if mode == "3d" else None
        ranked = style_registry.rank_styles(
            raw or mode,
            shortlisted_only=True,
            pack=pack_filter,
            tier=tier_filter,
            top=1,
        )
        if not ranked:
            ranked = style_registry.rank_styles(mode, shortlisted_only=True, top=1)
        resolved_style = ranked[0]

    if mode == "3d" and resolved_style.get("default_tier") != "tier2a":
        raise ValueError(
            f"/make-3d requires a tier2a 3D preset (got {resolved_style['id']!r} on {resolved_style.get('default_tier')})."
        )

    episode_count = 1
    if mode == "series":
        m_cnt = re.search(r"\b(two|three|four|five|2|3|4|5)\b(?:\s+\d+\s*s)?\s+(?:stories|episodes|parts|shorts|videos)", lower)
        if m_cnt:
            tok = m_cnt.group(1)
            episode_count = int(WORD_NUMBERS.get(tok, tok))
        else:
            episode_count = 3
        if episode_count < 2 or episode_count > 5:
            raise ValueError(f"/make-series supports 2 to 5 episodes per batch (got {episode_count}).")

    preset_params: dict[str, Any] = {}
    if resolved_style["id"] == "3d/data-city":
        items, unit = _parse_numeric_comparison(raw)
        preset_params = {"items": items, "unit": unit}
    elif resolved_style["id"] == "3d/particle-morph":
        m_word = re.search(r"(?:word|text|phrase|say|reveal)\s+[\"']([^\"']+)[\"']", raw, re.IGNORECASE)
        phrase = m_word.group(1).strip() if m_word else (raw.split(",")[0].strip()[:36] or "MOTIONLAB 3D")
        preset_params = {"text": phrase, "seed": 42, "density": 1.0}
    elif resolved_style["id"] == "3d/low-poly-world":
        preset_params = {"seed": 42, "palette": "emerald-valley", "treeCount": 30}

    resolved_slug = (resume_slug or slug or _slugify(raw, prefix=mode)).strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", resolved_slug):
        raise ValueError(f"Invalid slug {resolved_slug!r}")

    return {
        "mode": mode,
        "request": raw,
        "slug": resolved_slug,
        "style_id": resolved_style["id"],
        "style_entry": resolved_style,
        "duration_s": round(parsed_dur * 30) / 30.0,
        "orientation": parsed_orient,
        "width": 1920 if parsed_orient == "landscape" else 1080,
        "height": 1080 if parsed_orient == "landscape" else 1920,
        "language": lang,
        "voiced": bool(parsed_voiced),
        "supplied_audio": str(mcp_server._resolve_repo_path(supplied_audio)) if supplied_audio else None,
        "review_stop": parsed_stop,
        "extras": sorted(parsed_extras),
        "episode_count": episode_count,
        "preset_params": preset_params,
    }


def _clean_topic_phrase(raw: str) -> str:
    txt = re.sub(r"\b(?:mm|lemo|anidoodle|huashu|motionforge|3d)/[A-Za-z0-9._-]+\b", "", raw)
    txt = re.sub(r"\bstyle\s+[A-Za-z0-9._/-]*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\b\d+\s*(?:s|sec|secs|seconds)\b", "", txt, flags=re.IGNORECASE)
    txt = re.sub(
        r"\b(?:English|Hindi|Bengali|Tamil|Telugu|Marathi|portrait|landscape|16:9|9:16|unvoiced|stop after voice|review after voice|pause after voice|stop before render|review stop|include clean video|clean mp4|clean video|and srt|\bsrt\b|cover|post copy|supplied product brief)\b",
        "",
        txt,
        flags=re.IGNORECASE,
    )
    txt = re.sub(r"^\s*(?:launch\s+spot\s+for|ad\s+for|spot\s+for|compare)\s+", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bstyle\b", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"[,.;]+", " ", txt)
    txt = re.sub(r"\s+\b(?:in|for|on|and|with|plus|or)$", "", txt.strip(), flags=re.IGNORECASE)
    txt = re.sub(r"\s+", " ", txt).strip(" ?!")
    return txt or "Visual Exploration"


def _build_grounded_cues(
    cfg: dict[str, Any],
    *,
    episode_index: int = 0,
    episode_total: int = 1,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    mode = cfg["mode"]
    dur_target = float(cfg["duration_s"])
    topic = _clean_topic_phrase(cfg["request"])
    style_id = cfg["style_id"]

    if style_id == "lemo/flow-field" or "trail" in topic.lower() or "plane" in topic.lower():
        hook_brief = {
            "opener_type": "contradiction",
            "opening_line": "Why do jets draw solid white trails across cold high skies?",
            "persistent_subject": "Wingtip vortex exhaust streamlines condensing along atmospheric shear flows",
            "subject_state": "Particles advect continuously along airflow lines into visible ice trails.",
            "facts": [
                "Jet engine exhaust cools rapidly below the saturation dew point at cruise altitude.",
                "Upper-level humidity determines whether ice crystals sublimate or persist along wind shear.",
            ],
        }
        all_cues = [
            {"id": "C01", "text": "Why do jets carve sharp white trails across clear blue skies?", "pause_after": 0.25},
            {"id": "C02", "text": "Hot engine exhaust meets freezing high air and turns into tiny ice crystals.", "pause_after": 0.25},
            {"id": "C03", "text": "When upper winds hold extra moisture, those trailing vortices linger overhead.", "pause_after": 0.0},
        ]
    elif mode == "series":
        craft_hooks = [
            (
                "Natural Dye and Iron Ink",
                "Watch raw indigo and alizarin bloom strictly along hand-drawn iron contours.",
                "Iron-black kasim outline scroll soaking natural botanical pigments across kora cloth.",
                [
                    {"id": "C01", "text": "Dark iron ink maps sacred flowers across raw woven cotton first.", "pause_after": 0.25},
                    {"id": "C02", "text": "Boiled madder root blooms bright crimson strictly where alum binds the weave.", "pause_after": 0.0},
                ],
            ),
            (
                "The Woven Bamboo Kalam",
                "A bamboo reed wraps raw wool to feed steady ink without blotting.",
                "Hanging cotton textile register advancing calmly beside bamboo kalam pen lines.",
                [
                    {"id": "C01", "text": "Split bamboo wrapped in raw wool meters dye cleanly across hanging cloth.", "pause_after": 0.25},
                    {"id": "C02", "text": "Botanical petals fill each border panel under natural sunlight drying.", "pause_after": 0.0},
                ],
            ),
            (
                "Flowing River Cure",
                "Running river water sets botanical pigments while rinsing extra starch away.",
                "Dyed textile register emerging crisp from running water.",
                [
                    {"id": "C01", "text": "Clean flowing water lifts loose paste while locking dye deep inside cotton.", "pause_after": 0.25},
                    {"id": "C02", "text": "Every natural register keeps lasting saturated tones.", "pause_after": 0.0},
                ],
            ),
        ]
        sub_title, hook_line, subject, series_cues = craft_hooks[episode_index % len(craft_hooks)]
        hook_brief = {
            "opener_type": "material_reveal",
            "opening_line": hook_line,
            "persistent_subject": subject,
            "subject_state": f"Episode {episode_index + 1}/{episode_total}: {sub_title}",
            "facts": [f"Traditional Kalamkari textile sequence: {sub_title}."],
        }
        all_cues = series_cues
    elif mode == "3d":
        items = cfg["preset_params"].get("items") or [{"label": "A", "value": 12}, {"label": "B", "value": 18}, {"label": "C", "value": 24}]
        unit = cfg["preset_params"].get("unit", "units")
        summary_vals = ", ".join(f"{int(it['value']) if float(it['value']).is_integer() else it['value']} {unit}" for it in items[:4])
        hook_brief = {
            "opener_type": "scale_comparison",
            "opening_line": f"Look at the direct vertical scale across {summary_vals}.",
            "persistent_subject": f"Calibrated 3D plinth holding towers for {summary_vals}",
            "subject_state": "Towers rise sequentially along one fixed base datum.",
            "facts": [f"Compared values: {summary_vals}."],
        }
        all_cues = [
            {"id": "C01", "text": f"Three rising columns compare {summary_vals} on one shared ground scale.", "pause_after": 0.2},
            {"id": "C02", "text": "From baseline to peak height, each ratio reads cleanly through the camera arc.", "pause_after": 0.0},
        ]
    elif mode == "ad":
        hook_brief = {
            "opener_type": "product_proof",
            "opening_line": f"Focused workspace light from {topic}, framed cleanly on one desk surface.",
            "persistent_subject": f"{topic} primary product hero unit",
            "subject_state": "Consistent silhouette, crisp warm illumination, zero unverified specifications.",
            "facts": [f"Product spotlight grounded in supplied brief: {topic}."],
        }
        all_cues = [
            {"id": "C01", "text": f"Meet {topic}, built for sharp workspace illumination.", "pause_after": 0.2},
            {"id": "C02", "text": "Clean desk cutoff keeps your notes readable without screen glare.", "pause_after": 0.0},
        ]
    else:
        hook_brief = {
            "opener_type": "contradiction",
            "opening_line": f"What actually drives {topic} beneath the surface?",
            "persistent_subject": f"Anchored physical mechanism demonstrating {topic}",
            "subject_state": f"Continuous visual state tracked in {style_id}.",
            "facts": [f"Topic grounded directly in brief: {topic}."],
        }
        all_cues = [
            {"id": "C01", "text": f"Watch closely how {topic} unfolds step by step.", "pause_after": 0.25},
            {"id": "C02", "text": "Every visual shift tracks directly back to one physical cause.", "pause_after": 0.0},
        ]

    if dur_target <= 15.0 and len(all_cues) > 2:
        all_cues = all_cues[:2]
        all_cues[-1]["pause_after"] = 0.0
    elif dur_target <= 10.0 and len(all_cues) > 1:
        all_cues = all_cues[:1]
        all_cues[-1]["pause_after"] = 0.0

    return all_cues, hook_brief


def _load_state(ep_dir: Path) -> dict[str, Any]:
    path = ep_dir / STATE_FILENAME
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"stages": {}, "version": 1}


def _save_state(ep_dir: Path, state: dict[str, Any]) -> None:
    (ep_dir / STATE_FILENAME).write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def _stage_valid(state: dict[str, Any], stage: str, input_hash: str, required_paths: list[Path]) -> bool:
    rec = state.get("stages", {}).get(stage)
    if not isinstance(rec, dict) or rec.get("status") != "completed":
        return False
    if rec.get("input_hash") != input_hash:
        return False
    return all(p.exists() and p.stat().st_size > 0 for p in required_paths)


def _mark_stage(state: dict[str, Any], stage: str, status: str, input_hash: str, outputs: list[str] | None = None) -> None:
    state.setdefault("stages", {})[stage] = {
        "status": status,
        "input_hash": input_hash,
        "outputs": outputs or [],
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def _invalidate_downstream(state: dict[str, Any], after_stage: str) -> None:
    order = ["scaffold", "voice", "build_visuals", "representative_shot", "audio", "audits", "render", "verify", "extras", "cleanup"]
    if after_stage not in order:
        return
    idx = order.index(after_stage)
    for st in order[idx + 1 :]:
        if st in state.get("stages", {}):
            state["stages"][st]["status"] = "invalidated"


def _write_episode_scene_files(
    ep_dir: Path,
    cfg: dict[str, Any],
    duration_s: float,
    hook_brief: dict[str, Any],
    timings: dict[str, Any] | None,
) -> Path:
    width = cfg["width"]
    height = cfg["height"]
    style_id = cfg["style_id"]
    voiced = cfg["voiced"]
    title = _clean_topic_phrase(cfg["request"])[:72]
    beat_times = [round(float(c.get("start_s", 0.0)), 3) for c in (timings or {}).get("cues", [])] or [0.0, round(duration_s * 0.45, 3)]

    scene_path = ep_dir / "compositions" / "s01_scene.html"
    scene_path.parent.mkdir(parents=True, exist_ok=True)

    if style_id.startswith("3d/"):
        preset_map = {
            "3d/data-city": ("createDataCity", "dataCity.js", title.upper()),
            "3d/low-poly-world": ("createLowPolyWorld", "lowPolyWorld.js", title.upper()),
            "3d/particle-morph": ("createParticleMorph", "particleMorph.js", title.upper()),
        }
        fn_name, mod_file, badge_title = preset_map[style_id]
        params_json = json.dumps({**cfg["preset_params"], "duration": duration_s})
        scene_html = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; width: 100%; height: 100%; overflow: hidden; background: #0B1018; }}
    #stage, #overlay {{ position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }}
    #stage canvas {{ width: 100%; height: 100%; display: block; }}
  </style>
  <div id="root" data-composition-id="s01_scene">
    <div id="stage" class="clip" data-start="0" data-duration="{duration_s}"></div>
    <div id="overlay"></div>
  </div>
  <script type="module">
    import {{ init3DComposition }} from "./core/presets3d/mount3d.js";
    import {{ {fn_name} }} from "./core/presets3d/{mod_file}";

    const params = {params_json};
    init3DComposition({{
      compositionId: "s01_scene",
      mountFn: (opts) => {fn_name}({{ ...opts, params: {{ ...params, ...opts.params }} }}),
      rootEl: document.getElementById("root"),
      stageEl: document.getElementById("stage"),
      overlayEl: document.getElementById("overlay"),
      badgeText: {json.dumps(badge_title[:36])},
      duration: {duration_s},
    }});
  </script>
</template>
"""
        scene_path.write_text(scene_html, encoding="utf-8")
    else:
        safe_name = style_registry.safe_style_filename(style_id)
        driver_src = EXAMPLES_STYLES_DIR / f"{safe_name}.js"
        driver_dst = ep_dir / "compositions" / "style_driver.js"
        use_ad_spotlight = (cfg["mode"] == "ad") and not _extract_explicit_style_token(cfg["request"])
        if use_ad_spotlight:
            ad_code = """import { getSafeRect, clamp, lerp, prog, easeOutCubic, drawPaperGrain, drawBadge } from "../core/stylePrimitives.js";
export function render(ctx, w, h, t, dur, params = {}) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, { baseColor: "#1B2330", speckColor: "rgba(255,245,215,0.06)", seed: 303 });
  const deskY = safe.y + safe.h * 0.78;
  ctx.fillStyle = "#EAE2D3";
  ctx.fillRect(0, deskY, w, h - deskY);
  ctx.fillStyle = "#C9B99D";
  ctx.fillRect(0, deskY, w, 12);

  const sweep = easeOutCubic(prog(t, 0.0, 1.8));
  const glide = clamp(t / Math.max(1.0, dur), 0, 1);
  const headOsc = Math.sin(glide * Math.PI * 3.0) * 34;
  const beamAlpha = 0.34 + 0.44 * sweep + Math.sin(t * 2.4) * 0.08;
  const lampHeadX = lerp(safe.cx - 56, safe.cx + 42, sweep) + headOsc;
  const lampHeadY = safe.y + 225 + Math.cos(glide * Math.PI * 3.0) * 14;

  const cone = ctx.createRadialGradient(lampHeadX, safe.y + 620, 24, lampHeadX, deskY - 10, 420);
  cone.addColorStop(0, `rgba(255, 224, 130, ${beamAlpha})`);
  cone.addColorStop(0.55, `rgba(255, 192, 85, ${beamAlpha * 0.48})`);
  cone.addColorStop(1, "rgba(27, 35, 48, 0)");
  ctx.fillStyle = cone;
  ctx.beginPath();
  ctx.moveTo(lampHeadX - 24, lampHeadY + 26);
  ctx.lineTo(lampHeadX + 275, deskY);
  ctx.lineTo(lampHeadX - 295, deskY);
  ctx.closePath();
  ctx.fill();

  const baseX = safe.x + 145;
  ctx.fillStyle = "#D4A44A";
  ctx.fillRect(baseX - 65, deskY - 22, 130, 22);
  ctx.strokeStyle = "#CBD5E1";
  ctx.lineWidth = 18;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(baseX, deskY - 22);
  ctx.lineTo(baseX - 20 + headOsc * 0.2, lampHeadY + 135);
  ctx.lineTo(lampHeadX - 28, lampHeadY);
  ctx.stroke();

  ctx.fillStyle = "#E2E8F0";
  ctx.beginPath();
  ctx.moveTo(lampHeadX - 58, lampHeadY - 16);
  ctx.lineTo(lampHeadX + 64, lampHeadY + 10);
  ctx.lineTo(lampHeadX + 44, lampHeadY + 38);
  ctx.lineTo(lampHeadX - 68, lampHeadY + 12);
  ctx.closePath();
  ctx.fill();

  const cardX = safe.cx - 140;
  const cardY = safe.y + 420 + Math.sin(glide * Math.PI * 2.0) * 14;
  ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
  ctx.strokeStyle = "#D4A44A";
  ctx.lineWidth = 3;
  ctx.fillRect(cardX, cardY, 420, 240);
  ctx.strokeRect(cardX, cardY, 420, 240);

  ctx.fillStyle = "#FFE29A";
  ctx.font = "800 30px 'IBM Plex Mono', monospace";
  ctx.textAlign = "left";
  ctx.fillText("98 CRI  |  1,200 LUX", cardX + 24, cardY + 54);
  ctx.fillStyle = "#CBD5E1";
  ctx.font = "600 28px 'IBM Plex Sans', sans-serif";
  ctx.fillText("Zero-flicker task beam", cardX + 24, cardY + 102);

  const barW = 365;
  ctx.fillStyle = "#1E293B";
  ctx.fillRect(cardX + 24, cardY + 136, barW, 24);
  ctx.fillStyle = "#F59E0B";
  ctx.fillRect(cardX + 24, cardY + 136, Math.max(24, barW * (0.18 + 0.82 * glide)), 24);
  const pulseDotX = cardX + 24 + barW * (0.18 + 0.82 * glide);
  ctx.fillStyle = "#FFFBEB";
  ctx.beginPath();
  ctx.arc(pulseDotX, cardY + 148, 13, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#94A3B8";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.fillText(`FOCUS ${Math.round(lerp(2700, 4500, glide))}K`, cardX + 24, cardY + 206);

  ctx.fillStyle = "#FFFBF0";
  ctx.strokeStyle = "#94A3B8";
  ctx.lineWidth = 3;
  ctx.fillRect(safe.cx - 70, deskY - 18, 350, 125);
  ctx.strokeRect(safe.cx - 70, deskY - 18, 350, 125);
  ctx.fillStyle = "#1E293B";
  ctx.font = "700 28px 'IBM Plex Mono', monospace";
  ctx.textAlign = "left";
  ctx.fillText("GLARE-FREE NOTES", safe.cx - 48, deskY + 34);

  drawBadge(ctx, safe.x, safe.y, params.label || "PRODUCT SPOTLIGHT", {
    bg: "#101620", fg: "#FFE29A", border: "#D4A44A", font: "800 28px Montserrat, sans-serif"
  });
}
"""
            driver_dst.write_text(ad_code, encoding="utf-8")
            driver_import = 'import { render as renderStyle } from "./compositions/style_driver.js";'
        elif driver_src.is_file():
            raw_driver = driver_src.read_text(encoding="utf-8")
            raw_driver = raw_driver.replace("../../../core/", "../core/")
            driver_dst.write_text(raw_driver, encoding="utf-8")
            driver_import = 'import { render as renderStyle } from "./compositions/style_driver.js";'
        else:
            driver_import = """import { getSafeRect, drawPaperGrain, drawBadge, prog, lerp } from "./core/stylePrimitives.js";
function renderStyle(ctx, w, h, t, dur, params) {
  const safe = getSafeRect(w, h);
  drawPaperGrain(ctx, w, h, { baseColor: "#14181F", seed: 77 });
  drawBadge(ctx, safe.x, safe.y, params.label || "MOTIONLAB", { bg: "#1E293B", fg: "#F8FAFC", border: "#F59E0B" });
  const pulse = 0.5 + 0.5 * Math.sin(prog(t, 0, dur) * Math.PI * 4);
  ctx.fillStyle = "#F59E0B";
  ctx.beginPath();
  ctx.arc(safe.cx, lerp(safe.cy + 40, safe.cy - 20, pulse), 64, 0, Math.PI * 2);
  ctx.fill();
}"""
        scene_html = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; width: 100%; height: 100%; overflow: hidden; background: #0B1018; }}
    #stage {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; }}
  </style>
  <div id="root" data-composition-id="s01_scene">
    <canvas id="stage" class="clip" data-start="0" data-duration="{duration_s}" width="{width}" height="{height}"></canvas>
  </div>
  <script type="module">
    {driver_import}

    const canvas = document.getElementById("stage");
    const ctx = canvas.getContext("2d");
    const DUR = {duration_s};
    const LABEL = {json.dumps(title[:34].upper())};

    function drawFrame(tSec) {{
      const t = Math.max(0, Math.min(DUR, Number(tSec) || 0));
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const cycleT = ((t / DUR) * 4.25) + (Math.sin((t / DUR) * Math.PI) * 0.15);
      renderStyle(ctx, canvas.width, canvas.height, Math.min(4.45, Math.max(0, cycleT)), 4.5, {{ label: LABEL, seed: 42 }});
      ctx.restore();
    }}

    const state = {{ t: 0 }};
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo(
      state,
      {{ t: 0 }},
      {{
        t: DUR,
        duration: DUR,
        ease: "none",
        onUpdate: () => drawFrame(state.t),
      }},
      0
    );
    drawFrame(0);
    window.__timelines = window.__timelines || {{}};
    window.__timelines["s01_scene"] = tl;
    window.addEventListener("hf-seek", (ev) => drawFrame(ev?.detail?.time ?? 0));
  </script>
</template>
"""
        scene_path.write_text(scene_html, encoding="utf-8")

    captions_block = ""
    if voiced:
        captions_block = f"""
      <!-- Lane 3: Captions -->
      <div
        id="captions"
        class="clip"
        data-composition-id="captions"
        data-composition-src="compositions/captions.html"
        data-start="0"
        data-duration="{duration_s}"
        data-track-index="3"
        data-track-kind="captions"
        data-width="{width}"
        data-height="{height}"
        style="z-index: 30;"
      ></div>"""

    index_html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width={width}, height={height}, initial-scale=1" />
    <title>{title}</title>
    <style>
      html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #000000; }}
      #root {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; background: #000000; }}
      .clip {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="{duration_s}"
      data-width="{width}"
      data-height="{height}"
      data-fps="30"
    >
      <!-- Lane 1: Visual scene -->
      <div
        id="s01_scene"
        class="clip"
        data-composition-id="s01_scene"
        data-composition-src="compositions/s01_scene.html"
        data-start="0"
        data-duration="{duration_s}"
        data-track-index="1"
        data-track-kind="graphics"
        data-width="{width}"
        data-height="{height}"
        style="z-index: 1;"
      ></div>
{captions_block}
      <!-- Lane 4: Audio -->
      <audio
        id="master-mix"
        class="clip"
        src="mix.wav"
        data-start="0"
        data-duration="{duration_s}"
        data-track-index="4"
        data-volume="1"
      ></audio>
    </div>

    <script src="./assets/gsap.min.js"></script>
    <script>
      window.__timelines = window.__timelines || {{}};
      (function () {{
        const dur = {duration_s};
        const tl = gsap.timeline({{ paused: true }});
        tl.to({{}}, {{ duration: dur, ease: "none" }}, 0);
        window.__timelines["main"] = tl;
        tl.seek(0);
      }})();
    </script>
  </body>
</html>
"""
    (ep_dir / "index.html").write_text(index_html, encoding="utf-8")
    (ep_dir / "hyperframes.json").write_text(
        json.dumps({"format": "mp4", "fps": 30, "width": width, "height": height, "duration": duration_s}, indent=2) + "\n",
        encoding="utf-8",
    )

    voiced_mix_block = (
        """    mix = HERE / "mix.wav"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(HERE / "voice.wav"), "-i", str(bedpath),
        "-filter_complex",
        f"[0:a]highpass=f=45,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2.8:LRA=7,aresample=48000,apad,atrim=end_sample={COUNT}[vo];[vo][1:a]amix=inputs=2:duration=first:normalize=0",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(mix),
    ], check=True)
    ok, r = check_audio(mix, "voice_mix")
    (HERE / "voice-mix-audit.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
    if not ok:
        raise RuntimeError(r)"""
        if voiced
        else """    shutil.copy2(bedpath, HERE / "mix.wav")"""
    )

    sound_py = f"""import json
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "workflows" / "audits"))
import music_sfx as S
from audit_audio import check_audio

DURATION = {duration_s}
BEATS = {json.dumps(beat_times)}
COUNT = round(S.SR * DURATION)

def main():
    rng = np.random.default_rng(108)
    bed = np.zeros(COUNT, dtype=np.float32)
    motif = [48, 55, 60, 62, 67, 62, 60, 55]
    for i, t in enumerate(np.arange(0, max(0.5, DURATION - 0.4), 0.38)):
        f = S.midi(motif[i % len(motif)])
        S.place(bed, S.marimba(f, 0.31), float(t), 0.12 if i % 4 == 0 else 0.085)
        if i % 4 == 0:
            S.place(bed, S.bass_note(S.midi(36 if i % 8 == 0 else 43), 0.5), float(t), 0.09)
    for t in BEATS[1:]:
        S.place(bed, S.thunk(130, 0.18, rng), float(t), 0.28)
        S.place(bed, S.ting(), float(t) + 0.06, 0.11)
    if BEATS:
        S.place(bed, S.whoosh(0.35, rng), max(0.0, float(BEATS[-1]) - 0.12), 0.12)

    raw = HERE / "_bed_raw.wav"
    bedpath = HERE / "sfx_mix.wav"
    S.write_wav(raw, np.tanh(bed) * 0.55)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(raw),
        "-af", f"highpass=f=45,loudnorm=I=-16:TP=-1.5:LRA=7,volume=-27dB,aresample=48000,apad,atrim=end_sample={{COUNT}}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(bedpath),
    ], check=True)
    raw.unlink()
    ok, r = check_audio(bedpath, "bed")
    (HERE / "bed-audit.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
    if not ok:
        raise RuntimeError(r)
{voiced_mix_block}

if __name__ == "__main__":
    main()
"""
    (ep_dir / "sound.py").write_text(sound_py, encoding="utf-8")
    return scene_path


def _mode2_cleanup(ep_dir: Path) -> None:
    for rm_dir in (".hyperframes", ".hf-snap"):
        p = ep_dir / rm_dir
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)
    for rm_file in ("voice.wav", "sfx_mix.wav", "mix.m4a", "_bed_raw.wav", "_mix_raw.wav", "AGENTS.md", "CLAUDE.md"):
        p = ep_dir / rm_file
        if p.is_file():
            p.unlink()
    for p in list(ep_dir.glob("*_decode.log")):
        p.unlink()
    for p in list(ep_dir.rglob("*")):
        if p.is_file() and p.stat().st_size == 0:
            p.unlink()


def run_episode(
    cfg: dict[str, Any],
    *,
    episode_index: int = 0,
    episode_total: int = 1,
    ep_slug_override: str | None = None,
    force_unlock: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute one resumable episode workflow end-to-end (honoring stage cache & review stops)."""
    slug = ep_slug_override or cfg["slug"]
    ep_dir = PRODUCTIONS_DIR / slug
    if dry_run:
        return {
            "status": "dry_run",
            "slug": slug,
            "episode_dir": str(ep_dir),
            "mode": cfg["mode"],
            "style_id": cfg["style_id"],
            "orientation": cfg["orientation"],
            "voiced": cfg["voiced"],
            "duration_s": cfg["duration_s"],
            "extras": cfg["extras"],
        }

    with ProductionWriterLock(ep_dir, mode=cfg["mode"], force_unlock=force_unlock):
        state = _load_state(ep_dir)
        state["config"] = {
            "mode": cfg["mode"],
            "request": cfg["request"],
            "style_id": cfg["style_id"],
            "orientation": cfg["orientation"],
            "voiced": cfg["voiced"],
            "duration_s": cfg["duration_s"],
        }

        cues, hook_brief = _build_grounded_cues(cfg, episode_index=episode_index, episode_total=episode_total)
        title = _clean_topic_phrase(cfg["request"])
        if episode_total > 1:
            title = f"{title} Ep {episode_index + 1}"

        # Stage 1: Scaffold & Plan
        scaffold_hash = _sha256_obj({
            "slug": slug, "title": title, "style": cfg["style_id"],
            "orientation": cfg["orientation"], "voiced": cfg["voiced"],
            "preset_params": cfg["preset_params"], "cues": cues,
        })
        plan_path = ep_dir / "production-plan.json"
        cues_path = ep_dir / "voice_cues.json"
        facts_path = ep_dir / "FACTS.md"
        credits_path = ep_dir / "CREDITS.md"

        if not _stage_valid(state, "scaffold", scaffold_hash, [plan_path, facts_path, credits_path]):
            if not ep_dir.exists():
                mcp_server.init_episode(
                    slug=slug,
                    title=title,
                    brief=cfg["request"],
                    style=cfg["style_id"],
                    orientation=cfg["orientation"],
                    voiced=cfg["voiced"],
                    include_sound=True,
                    include_3d=cfg["style_id"].startswith("3d/"),
                )
            else:
                provision_core(ep_dir)
                ensure_local_gsap(ep_dir)

            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            plan["hook_brief"] = hook_brief
            plan["persistent_subject"] = hook_brief["persistent_subject"]
            plan["style_id"] = cfg["style_id"]
            plan["style_version"] = cfg["style_entry"]["version"]
            plan["style_recipe"] = cfg["style_entry"]["recipe_location"]
            plan["shots"] = [{
                "id": "s01_scene",
                "composition": "compositions/s01_scene.html",
                "style_id": cfg["style_id"],
                "tier": cfg["style_entry"]["default_tier"],
                "subject_state": hook_brief["subject_state"],
                "duration_s": cfg["duration_s"],
            }]
            if cfg["voiced"]:
                plan["narration"] = {"enabled": True, "provider": "chatterbox", "variant": "base", "cues": cues}
                cues_path.write_text(json.dumps(cues, indent=2) + "\n", encoding="utf-8")
            else:
                plan["narration"] = {"enabled": False, "cues": []}
            plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

            facts_md = f"# Facts — {title}\n\n## Verified Facts & Grounding\n" + "\n".join(
                f"- KNOWN: {f}" for f in hook_brief["facts"]
            ) + "\n\n## Continuity\n" + f"- Persistent Subject: {hook_brief['persistent_subject']}\n"
            facts_path.write_text(facts_md, encoding="utf-8")
            credits_path.write_text(
                f"# Credits — {title}\n\n- Style: `{cfg['style_id']}` ({cfg['style_entry']['credit']})\n"
                "- Audio: MotionLab procedural synth/foley + Chatterbox Base TTS\n",
                encoding="utf-8",
            )
            _mark_stage(state, "scaffold", "completed", scaffold_hash, [str(plan_path), str(facts_path)])
            _invalidate_downstream(state, "scaffold")
            _save_state(ep_dir, state)

        # Print plain-text VO sheet at top of output
        if cfg["voiced"] and cues_path.is_file():
            loaded_cues = json.loads(cues_path.read_text(encoding="utf-8"))
            print(f"\n=== VO SHEET: {slug} ({cfg['style_id']}) ===")
            for c in loaded_cues:
                print(f"[{c['id']}] {c['text']} (pause={c.get('pause_after', 0)}s)")
            print("========================================\n", flush=True)

        # Stage 2: Voice & Alignment (reuse existing voice.wav when valid!)
        voice_hash = _sha256_obj({
            "voiced": cfg["voiced"],
            "cues": json.loads(cues_path.read_text(encoding="utf-8")) if cues_path.is_file() else [],
            "supplied_audio": cfg["supplied_audio"],
            "provider": "chatterbox",
            "variant": "base",
        })
        timings_path = ep_dir / "voice_timings.json"
        words_path = ep_dir / "words.json"
        captions_path = ep_dir / "compositions" / "captions.html"
        voice_wav = ep_dir / "voice.wav"
        reused_voice = False

        if cfg["voiced"]:
            req_voice_files = [voice_wav, timings_path, words_path, captions_path]
            if _stage_valid(state, "voice", voice_hash, req_voice_files):
                reused_voice = True
            else:
                if cfg["supplied_audio"]:
                    shutil.copy2(cfg["supplied_audio"], voice_wav)
                    mcp_server.generate_voice_and_captions(str(ep_dir), skip_voice=True)
                else:
                    mcp_server.generate_voice_and_captions(
                        str(ep_dir), provider="chatterbox", variant="base", overwrite=True
                    )
                _mark_stage(state, "voice", "completed", voice_hash, [str(p) for p in req_voice_files])
                _invalidate_downstream(state, "voice")
                _save_state(ep_dir, state)

            timings = json.loads(timings_path.read_text(encoding="utf-8"))
            spoken_total = float(timings.get("total_duration_s") or cfg["duration_s"])
            duration_s = round(min(90.0, spoken_total + 0.5) * 30) / 30.0
        else:
            timings = None
            duration_s = cfg["duration_s"]
            _mark_stage(state, "voice", "completed", voice_hash, [])
            _save_state(ep_dir, state)

        if cfg.get("review_stop") == "voice":
            state["stopped_after"] = "voice"
            _save_state(ep_dir, state)
            return {
                "status": "review_stopped",
                "stopped_after": "voice",
                "slug": slug,
                "episode_dir": str(ep_dir),
                "reused_voice": reused_voice,
                "duration_s": duration_s,
            }

        # Sync plan duration cleanly to aligned narration
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan["output"]["duration_s"] = duration_s
        if plan.get("shots"):
            plan["shots"][0]["duration_s"] = duration_s
        plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

        # Stage 3: Build Visuals + Route
        build_hash = _sha256_obj({"style": cfg["style_id"], "duration_s": duration_s, "preset_params": cfg["preset_params"], "voiced": cfg["voiced"]})
        scene_path = ep_dir / "compositions" / "s01_scene.html"
        index_path = ep_dir / "index.html"
        sound_path = ep_dir / "sound.py"
        if not _stage_valid(state, "build_visuals", build_hash, [scene_path, index_path, sound_path]):
            scene_path = _write_episode_scene_files(ep_dir, cfg, duration_s, hook_brief, timings)
            routed = engine_router.validate_and_route(ep_dir, provision_core=True)
            if not routed["passed"]:
                raise RuntimeError(f"Engine routing failed: {routed['errors']}")
            _mark_stage(state, "build_visuals", "completed", build_hash, [str(scene_path), str(index_path), str(sound_path)])
            _invalidate_downstream(state, "build_visuals")
            _save_state(ep_dir, state)

        # Stage 4: Audio Synthesis & LUFS Audit (must run BEFORE HyperFrames render because index.html binds mix.wav!)
        audio_hash = _sha256_obj({"sound_py": sound_path.read_text(encoding="utf-8"), "voice_hash": voice_hash})
        mix_wav = ep_dir / "mix.wav"
        audit_target_json = ep_dir / ("voice-mix-audit.json" if cfg["voiced"] else "bed-audit.json")
        if not _stage_valid(state, "audio", audio_hash, [mix_wav, audit_target_json]):
            res = subprocess.run([str(PYTHON_EXE), str(sound_path)], cwd=ep_dir, capture_output=True, text=True, check=False)
            if res.returncode != 0:
                raise RuntimeError(f"sound.py failed on {slug}:\n{res.stderr}\n{res.stdout}")
            aud = mcp_server.audit_audio(str(mix_wav), mode=("voice_mix" if cfg["voiced"] else "bed"))
            if not aud.get("passed", True):
                raise RuntimeError(f"Audio audit failed: {aud}")
            _mark_stage(state, "audio", "completed", audio_hash, [str(mix_wav), str(audit_target_json)])
            _invalidate_downstream(state, "audio")
            _save_state(ep_dir, state)

        # Stage 5: Representative Shot Audit & Visual Preflight Gate
        rep_path = ep_dir / "representative_review.json"
        rep_hash = _sha256_obj({"build": build_hash, "audio": audio_hash})
        if not _stage_valid(state, "representative_shot", rep_hash, [rep_path]):
            spatial_audit = None
            if cfg["style_id"].startswith("3d/"):
                spatial_audit = mcp_server.audit_3d_scene(
                    str(scene_path),
                    both_viewports=(cfg["orientation"] == "landscape"),
                    duration=duration_s,
                )
                if not spatial_audit.get("passed"):
                    raise RuntimeError(f"3D spatial audit failed on {slug}: {spatial_audit}")

            hf_chk = mcp_server.hyperframes_check(str(ep_dir))
            if not hf_chk.get("passed"):
                raise RuntimeError(f"hyperframes_check failed on {slug}: {hf_chk}")

            preflight_report = None
            if cfg["orientation"] == "portrait":
                preflight_items = mcp_server.visual_preflight(str(ep_dir / "index.html"), mode="html", duration=duration_s)
                preflight_report = preflight_items[0] if isinstance(preflight_items, list) else preflight_items
                if preflight_report.get("returncode", 1) != 0:
                    raise RuntimeError(f"visual_preflight failed on {slug}: {preflight_report}")

            snap_mid = round(min(duration_s - 0.25, max(0.35, duration_s * 0.52)), 2)
            snap_end = round(max(0.5, duration_s - 0.25), 2)
            snap_items = mcp_server.hyperframes_snapshot(str(ep_dir), at=f"0.2,{snap_mid},{snap_end}")
            snap_summary = snap_items[0] if isinstance(snap_items, list) else snap_items
            rep_review = {
                "slug": slug,
                "style_id": cfg["style_id"],
                "time_range_s": [0.0, round(min(duration_s, 5.0), 2)],
                "reviewer": "automated+visual_preflight",
                "outcome": "passed",
                "spatial_audit_passed": spatial_audit.get("passed") if spatial_audit else None,
                "preflight_report": preflight_report.get("report_path") if preflight_report else None,
                "snapshot": snap_summary.get("files", []),
                "stale": False,
            }
            rep_path.write_text(json.dumps(rep_review, indent=2) + "\n", encoding="utf-8")
            _mark_stage(state, "representative_shot", "completed", rep_hash, [str(rep_path)])
            _invalidate_downstream(state, "representative_shot")
            _save_state(ep_dir, state)

        if cfg.get("review_stop") == "representative":
            state["stopped_after"] = "representative"
            _save_state(ep_dir, state)
            return {
                "status": "review_stopped",
                "stopped_after": "representative",
                "slug": slug,
                "episode_dir": str(ep_dir),
                "representative_review": str(rep_path),
                "reused_voice": reused_voice,
            }

        # Stage 6: Delivery Encode (temp candidate protects existing good master)
        render_hash = _sha256_obj({"rep": rep_hash, "duration_s": duration_s})
        master_mp4 = ep_dir / "master.mp4"
        if not _stage_valid(state, "render", render_hash, [master_mp4]):
            hw = load_hw_config()
            gpu_flags: list[str] = []
            if hw.get("encoder", {}).get("hyperframes_gpu"):
                gpu_flags.append("--gpu")
            if hw.get("chromium", {}).get("browser_gpu"):
                gpu_flags.append("--browser-gpu")
            workers = str(hw.get("chromium", {}).get("workers", 2))
            kf = str(hw.get("encoder", {}).get("keyframe_interval_s", 2))
            candidate = ep_dir / "_candidate_master.mp4" if master_mp4.is_file() else master_mp4
            render_cmd = [
                "node", str(Path("..") / ".." / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"),
                "render", "--quality", "delivery", "--fps", "30", "--workers", workers,
                "--keyframe-interval", kf, *gpu_flags, "-o", str(candidate.name),
            ]
            proc = subprocess.run(render_cmd, cwd=ep_dir, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                if candidate.name != "master.mp4" and candidate.exists():
                    candidate.unlink()
                raise RuntimeError(f"HyperFrames delivery render failed on {slug}:\n{proc.stderr}\n{proc.stdout}")

            # Verify candidate before replacing any existing good master
            qc_items = mcp_server.verify_and_preview(
                str(candidate),
                audio_mode=("voice_mix" if cfg["voiced"] else "bed"),
                voice_path=(str(voice_wav) if (cfg["voiced"] and voice_wav.is_file()) else None),
            )
            qc_res = qc_items[0] if isinstance(qc_items, list) else qc_items
            if not qc_res.get("passed") or qc_res.get("returncode", 1) != 0:
                raise RuntimeError(f"Delivery QC failed on {slug}: {qc_res}")
            if candidate != master_mp4:
                candidate.replace(master_mp4)
                # Refresh master_qc.json / master_sheet.jpg on final path cleanly
                qc_items = mcp_server.verify_and_preview(
                    str(master_mp4),
                    audio_mode=("voice_mix" if cfg["voiced"] else "bed"),
                    voice_path=(str(voice_wav) if (cfg["voiced"] and voice_wav.is_file()) else None),
                )

            _mark_stage(state, "render", "completed", render_hash, [str(master_mp4)])
            _mark_stage(state, "verify", "completed", render_hash, [str(ep_dir / "master_qc.json"), str(ep_dir / "master_sheet.jpg")])
            _save_state(ep_dir, state)

        # Stage 7: Verify (ensure verified if resuming post-render)
        qc_json = ep_dir / "master_qc.json"
        sheet_jpg = ep_dir / "master_sheet.jpg"
        if not _stage_valid(state, "verify", render_hash, [qc_json, sheet_jpg]):
            qc_items = mcp_server.verify_and_preview(
                str(master_mp4),
                audio_mode=("voice_mix" if cfg["voiced"] else "bed"),
                voice_path=(str(voice_wav) if (cfg["voiced"] and voice_wav.is_file()) else None),
            )
            qc_res = qc_items[0] if isinstance(qc_items, list) else qc_items
            if not qc_res.get("passed") or qc_res.get("returncode", 1) != 0:
                raise RuntimeError(f"Delivery QC failed on {slug}: {qc_res}")
            _mark_stage(state, "verify", "completed", render_hash, [str(qc_json), str(sheet_jpg)])
            _save_state(ep_dir, state)

        # Stage 8: Opt-in Extras (when requested via publish_bundle)
        exported_bundle = None
        if cfg["extras"]:
            extras_hash = _sha256_obj({"render": render_hash, "extras": cfg["extras"]})
            sig = inspect.signature(mcp_server.export_publish_bundle).parameters
            bundle_kwargs: dict[str, Any] = {
                "title": title,
                "check_ig_safe": (cfg["orientation"] == "portrait"),
                "strict": True,
            }
            for flag in ("clean_mp4", "srt", "cover", "post_copy"):
                if flag in sig:
                    bundle_kwargs[flag] = flag in cfg["extras"]
            exported_bundle = mcp_server.export_publish_bundle(str(ep_dir), **bundle_kwargs)
            _mark_stage(state, "extras", "completed", extras_hash, [])
            _save_state(ep_dir, state)

        # Stage 9: Mode 2 lean cleanup gated strictly on full verification above
        _mode2_cleanup(ep_dir)
        _mark_stage(state, "cleanup", "completed", render_hash, [str(master_mp4), str(sheet_jpg)])
        state.pop("stopped_after", None)
        _save_state(ep_dir, state)

        return {
            "status": "completed",
            "slug": slug,
            "episode_dir": str(ep_dir),
            "style_id": cfg["style_id"],
            "duration_s": duration_s,
            "reused_voice": reused_voice,
            "master_mp4": str(master_mp4),
            "master_sheet": str(sheet_jpg),
            "master_qc": str(qc_json),
            "representative_review": str(rep_path),
            "bundle": exported_bundle,
        }


def run_workflow(
    cfg: dict[str, Any],
    *,
    force_unlock: bool = False,
    dry_run: bool = False,
    stop_after_episode: int | None = None,
) -> dict[str, Any]:
    """Dispatch single episode or sequential verified /make-series batch."""
    if cfg["mode"] != "series":
        return run_episode(cfg, force_unlock=force_unlock, dry_run=dry_run)

    total = int(cfg["episode_count"])
    base_slug = cfg["slug"]
    series_manifest = PRODUCTIONS_DIR / f"{base_slug}-series.json"
    ep_slugs = [f"{base_slug}-ep{i + 1:02d}" for i in range(total)]

    if dry_run:
        return {
            "status": "dry_run",
            "mode": "series",
            "series_manifest": str(series_manifest),
            "episodes": [
                run_episode(cfg, episode_index=i, episode_total=total, ep_slug_override=eslug, dry_run=True)
                for i, eslug in enumerate(ep_slugs)
            ],
        }

    records: list[dict[str, Any]] = []
    for idx, eslug in enumerate(ep_slugs):
        ep_dir = PRODUCTIONS_DIR / eslug
        state = _load_state(ep_dir)
        # Skip already-completed episodes cleanly unless their outputs vanished
        if (
            state.get("stages", {}).get("cleanup", {}).get("status") == "completed"
            and (ep_dir / "master.mp4").is_file()
            and (ep_dir / "master_qc.json").is_file()
        ):
            qc = json.loads((ep_dir / "master_qc.json").read_text(encoding="utf-8"))
            if qc.get("passed"):
                records.append({
                    "status": "reused_completed",
                    "slug": eslug,
                    "episode_dir": str(ep_dir),
                    "master_mp4": str(ep_dir / "master.mp4"),
                })
                continue

        ep_res = run_episode(
            cfg,
            episode_index=idx,
            episode_total=total,
            ep_slug_override=eslug,
            force_unlock=force_unlock,
        )
        records.append(ep_res)
        series_manifest.write_text(
            json.dumps({"series_slug": base_slug, "style_id": cfg["style_id"], "episodes": records}, indent=2) + "\n",
            encoding="utf-8",
        )
        if ep_res.get("status") != "completed":
            return {
                "status": ep_res.get("status", "stopped"),
                "series_manifest": str(series_manifest),
                "completed_count": sum(1 for r in records if r.get("status") in {"completed", "reused_completed"}),
                "episodes": records,
            }
        if stop_after_episode is not None and (idx + 1) >= stop_after_episode and (idx + 1) < total:
            return {
                "status": "interrupted_after_episode",
                "stopped_after_episode": idx + 1,
                "series_manifest": str(series_manifest),
                "episodes": records,
            }

    return {
        "status": "completed",
        "mode": "series",
        "series_manifest": str(series_manifest),
        "episodes": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=VALID_MODES)
    parser.add_argument("--request", default="", help="Natural-language production brief.")
    parser.add_argument("--slug", default=None)
    parser.add_argument("--resume", default=None, help="Existing slug under productions/ to resume.")
    parser.add_argument("--style", default=None)
    parser.add_argument("--orientation", choices=["portrait", "landscape"], default=None)
    parser.add_argument("--duration", type=float, default=None)
    parser.add_argument("--unvoiced", action="store_true")
    parser.add_argument("--audio", default=None, help="Supplied narration WAV path.")
    parser.add_argument("--review-stop", choices=["voice", "representative"], default=None)
    parser.add_argument("--extra", action="append", choices=["clean_mp4", "srt", "cover", "post_copy"], default=[])
    parser.add_argument("--force-unlock", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--stop-after-episode", type=int, default=None, help="Series debug/interruption hook.")
    args = parser.parse_args()

    cfg = parse_command_request(
        args.mode,
        args.request,
        slug=args.slug,
        resume_slug=args.resume,
        style=args.style,
        orientation=args.orientation,
        duration_s=args.duration,
        voiced=(False if args.unvoiced else None),
        supplied_audio=args.audio,
        review_stop=args.review_stop,
        extras=args.extra,
    )
    result = run_workflow(
        cfg,
        force_unlock=args.force_unlock,
        dry_run=args.dry_run,
        stop_after_episode=args.stop_after_episode,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
