"""Strict 3-Tier Engine Router for MotionLab Shorts (Tier 1 HyperFrames Native, Tier 2A Three.js Studio, Tier 2B Blender Eevee)."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    from .hyperframes_runtime import hyperframes_cli, provision_core as provision_core_modules
    from . import style_registry
except ImportError:  # Direct script invocation
    from hyperframes_runtime import hyperframes_cli, provision_core as provision_core_modules
    import style_registry

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_DIR = REPO_ROOT / "core"
HW_CONFIG_PATH = CORE_DIR / "hwConfig.json"

VALID_TIERS = {"tier1", "tier2a", "tier2b"}


def load_hw_config() -> dict[str, Any]:
    if HW_CONFIG_PATH.is_file():
        return json.loads(HW_CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def declared_renderer(shot: dict[str, Any]) -> str:
    refinement = shot.get("visual_refinement")
    refined_renderer = refinement.get("renderer") if isinstance(refinement, dict) else None
    return str(shot.get("engine") or shot.get("renderer") or refined_renderer or "").strip().lower()


def composition_renderer(production_dir: Path, shot: dict[str, Any]) -> str:
    """Recognize an existing live Three.js composition by its spatial-audit contract."""
    source = shot.get("composition")
    if not isinstance(source, str) or not source.endswith(".html"):
        sid = str(shot.get("id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", sid):
            return ""
        source = f"compositions/{sid}.html"
    scene = (production_dir / source).resolve()
    if not scene.is_relative_to(production_dir) or not scene.is_file():
        return ""
    html = scene.read_text(encoding="utf-8-sig")
    audit_marker = re.compile(r"\b(?:MOTIONLAB_3D_AUDIT|VIZ3D_AUDIT)\b")
    if audit_marker.search(html):
        return "three"
    for script_src in re.findall(r"""<script\b[^>]*\bsrc\s*=\s*["']([^"']+)["']""", html, re.IGNORECASE):
        if "://" in script_src or script_src.startswith("//"):
            continue
        script = (scene.parent / script_src).resolve()
        if (not script.is_relative_to(production_dir) or not script.is_file()
                or script.suffix not in (".js", ".mjs") or script.name.endswith((".glb.js", ".min.js"))
                or script.stat().st_size > 1_000_000):
            continue
        if audit_marker.search(script.read_text(encoding="utf-8-sig")):
            return "three"
    return ""


def _resolve_plan_or_shot_style(
    candidate: str | None,
    *,
    strict_explicit: bool = False,
) -> tuple[dict[str, Any] | None, str | None]:
    """Resolve an explicit style ID or known slug without breaking legacy prose fields."""
    key = str(candidate or "").strip()
    if not key:
        return None, None
    try:
        return style_registry.resolve_style(key), None
    except style_registry.UnknownStyleError as exc:
        if strict_explicit or "/" in key:
            return None, str(exc)
        return None, None


def infer_tier(
    shot: dict[str, Any],
    *,
    discovered_renderer: str = "",
    style_entry: dict[str, Any] | None = None,
) -> str:
    explicit = str(shot.get("tier") or "").strip().lower()
    if explicit in VALID_TIERS:
        return explicit
    engine = declared_renderer(shot) or discovered_renderer
    if any(k in engine for k in ("eevee", "blender", "cycles")):
        return "tier2b"
    if any(k in engine for k in ("three", "webgl", "studio3d", "glb", "tier2a")):
        return "tier2a"
    if style_entry and style_entry.get("default_tier") in VALID_TIERS:
        return str(style_entry["default_tier"])
    return "tier1"


def validate_and_route(
    production_dir: Path,
    *,
    allow_cycles: bool = False,
    provision_core: bool = True,
) -> dict[str, Any]:
    prod = production_dir.resolve()
    plan_path = prod / "production-plan.json"
    if not plan_path.is_file():
        raise FileNotFoundError(f"Missing production-plan.json in {prod}")

    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    hw = load_hw_config()
    eevee_limits = hw.get("blender_eevee", {})
    max_eevee_beats = int(eevee_limits.get("max_clips_per_short", 2))
    rec_min_s, rec_max_s = eevee_limits.get("recommended_clip_s", [4.0, 8.0])

    shots = plan.get("shots") or []
    routed: list[dict[str, Any]] = []
    errors: list[str] = []
    warnings: list[str] = []

    ep_style_explicit = bool(plan.get("style_id") or plan.get("style"))
    ep_style_raw = str(plan.get("style_id") or plan.get("style") or plan.get("format") or "").strip()
    episode_style, ep_style_err = _resolve_plan_or_shot_style(
        ep_style_raw, strict_explicit=ep_style_explicit
    )
    if ep_style_err:
        errors.append(f"Episode style error: {ep_style_err}")

    resolved_recipes: dict[str, str] = {}
    if episode_style:
        resolved_recipes[episode_style["id"]] = episode_style["recipe_location"]

    tier_counts = {"tier1": 0, "tier2a": 0, "tier2b": 0}
    for idx, shot in enumerate(shots):
        sid = shot.get("id") or f"S{idx + 1:02d}"
        shot_explicit = bool(shot.get("style_id") or shot.get("style"))
        shot_raw = str(shot.get("style_id") or shot.get("style") or shot.get("treatment") or "").strip()
        shot_style, shot_err = _resolve_plan_or_shot_style(
            shot_raw, strict_explicit=shot_explicit
        )
        if shot_err:
            errors.append(f"{sid}: {shot_err}")
        effective_style = shot_style or episode_style
        if effective_style:
            resolved_recipes[effective_style["id"]] = effective_style["recipe_location"]

        engine_str = declared_renderer(shot)
        explicit_tier = str(shot.get("tier") or "").strip().lower()
        discovered = "" if engine_str or explicit_tier in VALID_TIERS else composition_renderer(prod, shot)
        tier = infer_tier(shot, discovered_renderer=discovered, style_entry=effective_style)
        tier_counts[tier] += 1
        if discovered:
            warnings.append(f"{sid}: Three.js inferred from the composition audit contract. Declare tier2a in the plan.")
        dur_s = shot.get("duration_s")
        if dur_s is None and "start_s" in shot and "end_s" in shot:
            dur_s = float(shot["end_s"]) - float(shot["start_s"])

        if "cycles" in engine_str and not allow_cycles:
            errors.append(f"{sid}: Cycles is forbidden by default; use BLENDER_EEVEE or pass --cycles explicitly.")
        if tier == "tier2b" and dur_s is not None:
            if float(dur_s) > rec_max_s + 1.0:
                warnings.append(
                    f"{sid}: Tier 2B Eevee beat is {dur_s:.1f}s (recommended {rec_min_s:.0f}-{rec_max_s:.0f}s to stay within 3D render budget)."
                )
        routed.append({
            "id": sid,
            "tier": tier,
            "duration_s": dur_s,
            "style_id": effective_style["id"] if effective_style else None,
            "style_version": effective_style["version"] if effective_style else None,
            "style_recipe": effective_style["recipe_location"] if effective_style else None,
        })

    if tier_counts["tier2b"] > max_eevee_beats:
        errors.append(
            f"Tier 2B Blender Eevee beats ({tier_counts['tier2b']}) exceed max_clips_per_short ({max_eevee_beats}). "
            "Move non-volumetric 3D beats to Tier 2A (Three.js) or Tier 1."
        )

    provisioned_files: list[str] = []
    if provision_core:
        provisioned_files = provision_core_modules(prod)
        if tier_counts["tier2a"] > 0 and HW_CONFIG_PATH.is_file():
            dst = prod / "core" / "hwConfig.json"
            if not dst.exists():
                shutil.copy2(HW_CONFIG_PATH, dst)
                provisioned_files.append(str(dst))

    chromium_cfg = hw.get("chromium", {})
    encoder_cfg = hw.get("encoder", {})
    hf_cli = hyperframes_cli(hw)
    render_flags = ["render", "--quality", "delivery"]
    if encoder_cfg.get("hyperframes_gpu", False):
        render_flags.append("--gpu")
    if chromium_cfg.get("browser_gpu", False):
        render_flags.append("--browser-gpu")
    render_flags.extend(["--workers", str(chromium_cfg.get("workers", 2))])
    render_flags.extend(["--keyframe-interval", str(encoder_cfg.get("keyframe_interval_s", 2))])
    render_flags.extend(["-o", "master.mp4"])

    return {
        "production_dir": str(prod),
        "passed": len(errors) == 0,
        "episode_style": (
            {
                "id": episode_style["id"],
                "version": episode_style["version"],
                "recipe_location": episode_style["recipe_location"],
                "default_tier": episode_style["default_tier"],
            }
            if episode_style
            else None
        ),
        "resolved_recipes": resolved_recipes,
        "tier_counts": tier_counts,
        "routed_shots": routed,
        "provisioned_core_files": provisioned_files,
        "hyperframes_render_cmd": f'node "{hf_cli}" ' + " ".join(render_flags),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Episode folder under productions/<slug>")
    parser.add_argument("--cycles", action="store_true", help="Allow Cycles override")
    parser.add_argument("--no-provision", action="store_true", help="Do not copy core/ files into episode")
    args = parser.parse_args()

    res = validate_and_route(
        args.production_dir,
        allow_cycles=args.cycles,
        provision_core=not args.no_provision,
    )
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
