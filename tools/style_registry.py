"""Authoritative MotionLab style registry, discovery, alias resolution, and deterministic browser builder."""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
STYLE_LIBRARY_DIR = REPO_ROOT / "docs" / "style-library"
REGISTRY_PATH = STYLE_LIBRARY_DIR / "styles-data.json"
BROWSER_HTML_PATH = STYLE_LIBRARY_DIR / "index.html"

APPROVED_40_IDS: tuple[str, ...] = (
    # Indian storytelling (14)
    "mm/folk-scroll",
    "mm/cutout-puppet",
    "mm/temple-diorama",
    "mm/painterly-storybook",
    "mm/cinematic-cel",
    "mm/chibi-cartoon",
    "mm/pixel-mythology",
    "mm/madhubani",
    "mm/warli",
    "mm/kalamkari",
    "mm/tanjore-gilded",
    "mm/tholu-shadow",
    "mm/clay-devotional",
    "mm/desi-comic",
    # Explainer and documentary references (23)
    "lemo/assembly-line-diagram",
    "lemo/colored-pencil",
    "lemo/dark-documentary",
    "lemo/flat-space-explainer",
    "lemo/flow-field",
    "lemo/hardcore-info",
    "lemo/oscilloscope-math",
    "lemo/pip-simulation",
    "lemo/precise-mechanism",
    "lemo/security-xray",
    "lemo/thermal-camera",
    "anidoodle/charcoalErasure",
    "anidoodle/embroidery",
    "anidoodle/paperCraft",
    "anidoodle/scrapbook",
    "huashu/t1_3b1b",
    "huashu/t3_finance_chart",
    "huashu/y2_vox",
    "motionforge/nature-field-notes",
    "motionforge/history-map-campaign",
    "motionforge/timeline-chronicle",
    "motionforge/science-lab",
    "motionforge/receipt-roll",
    # Three.js presets (3)
    "3d/particle-morph",
    "3d/data-city",
    "3d/low-poly-world",
)

APPROVED_40_SET = frozenset(APPROVED_40_IDS)

LEGACY_BOARDS: dict[str, list[str]] = {
    "Graphic & Type": [
        "graphic-and-type.jpg",
        "Art Deco, ASCII/CRT, Blueprint, Pictogram, 60s Spy Titles, Stained Glass, Swiss Motion",
    ],
    "Evidence Films": [
        "evidence-films.jpg",
        "Archive Light Table, Briefing Board, Data Physicalization, LiDAR, Microscope, Satellite, Teardown, White Model",
    ],
    "Edit & Documentary": [
        "edit-and-documentary.jpg",
        "Caption News, City Symphony, Countdown, Kino Montage, News Package, 1920s Newsreel, Telestrator, Visual Investigation",
    ],
    "Hand-drawn & Painting": [
        "hand-drawn-and-painting.jpg",
        "Chalkboard, Crayon Book, Impasto, Ink Wash, One-line, Urban Sketch, Watercolor, Whiteboard",
    ],
    "Information & Keynote": [
        "information-and-keynote.jpg",
        "Circuit Board, Dark Keynote, Dataviz, Hologram HUD, Iso Infographic, Iso Picture Book, Living Screencast, Transit Map",
    ],
    "Materials & 3D": [
        "materials-and-3d.jpg",
        "Brick Toy, Desktop Flythrough, Glass Product, Low-poly Island, Memphis Diorama, Paper Pop-up, Tilt-Shift",
    ],
    "Print & Printmaking": [
        "print-and-printmaking.jpg",
        "Engraving, Halftone Dossier, Printed Long Take, Risograph, Silkscreen Poster, Woodcut",
    ],
    "Cartoon & Anime": [
        "cartoon-and-anime.jpg",
        "80s Cel Anime, Mid-century Cartoon, 1930s Rubber Hose, Sci-Fi Sitcom Toon",
    ],
    "Games": [
        "games.jpg",
        "Game Show Flat, HD-2D, Microgame Frenzy, 16-bit Pixel RPG",
    ],
    "East Asian Traditions": [
        "east-asian-traditions.jpg",
        "Paper-cut Lightbox, Red Paper-cut, Shadow Puppetry, Ukiyo-e",
    ],
    "Cinema & Eras": [
        "cinema-and-eras.jpg",
        "Liminal Found Footage (Backrooms), 1920s Silent Film",
    ],
}

TOPIC_SYNONYMS: dict[str, tuple[str, ...]] = {
    "indian": ("indian", "mythology", "folk", "heritage", "devotional", "festival", "storytelling"),
    "myth": ("mythology", "folk", "epic", "legend", "devotional", "ramayana", "mahabharata"),
    "mythology": ("mythology", "folk", "epic", "devotional", "indian"),
    "craft": ("textile", "kalamkari", "madhubani", "warli", "embroidery", "folk", "puppet"),
    "crafts": ("textile", "kalamkari", "madhubani", "warli", "embroidery", "folk", "puppet"),
    "3d": ("3d", "threejs", "tier2a", "spatial"),
    "finance": ("finance", "chart", "economy", "cost", "receipt", "data", "comparison"),
    "money": ("finance", "cost", "receipt", "price", "budget"),
    "math": ("math", "geometry", "oscilloscope", "3blue1brown", "signal", "equation"),
    "physics": ("physics", "science", "flow", "oscilloscope", "scale", "mechanism"),
    "science": ("science", "lab", "biology", "chemistry", "physics", "nature", "pencil"),
    "history": ("history", "map", "archive", "scrapbook", "timeline", "campaign"),
    "news": ("news", "vox", "documentary", "clipping", "chart"),
    "mechanism": ("mechanism", "assembly", "cutaway", "gear", "factory", "conveyor", "xray"),
    "wind": ("flow", "vector", "aerodynamics", "trail", "advection"),
    "trails": ("flow", "vector", "wind", "contrail", "advection"),
    "planes": ("flow", "wind", "aerodynamics", "flight", "airfoil"),
}

TRUSTED_RECIPE_PREFIXES = (
    "docs/style-library/recipes/",
    "vendor/lemo-opuscar/styles/",
)


class UnknownStyleError(ValueError):
    """Raised when an explicit style ID or alias cannot be resolved safely."""

    def __init__(self, query: str, suggestions: list[str] | None = None) -> None:
        self.query = query
        self.suggestions = suggestions or []
        self.close_matches = self.suggestions
        hint = f" Close matches: {', '.join(self.suggestions)}" if self.suggestions else ""
        super().__init__(f"Unknown style identifier {query!r}.{hint}")


def safe_style_filename(style_id: str) -> str:
    """Convert a style ID like 'anidoodle/charcoalErasure' into a safe case-preserving filename stem."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", style_id):
        raise ValueError(f"Invalid style ID syntax: {style_id!r}")
    return style_id.replace("/", "__")


def resolve_trusted_path(rel_path: str) -> Path:
    """Resolve a repository-relative path strictly inside REPO_ROOT."""
    if not rel_path or Path(rel_path).is_absolute() or "://" in rel_path:
        raise ValueError(f"Untrusted style asset path: {rel_path!r}")
    candidate = (REPO_ROOT / rel_path).resolve()
    if not candidate.is_relative_to(REPO_ROOT.resolve()):
        raise ValueError(f"Style asset path escapes repository root: {rel_path!r}")
    return candidate


def load_registry(registry_path: Path = REGISTRY_PATH) -> list[dict[str, Any]]:
    """Load the authoritative style registry JSON."""
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected list in {registry_path}")
    return data


def _build_lookup(entries: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    by_id: dict[str, dict[str, Any]] = {}
    by_alias: dict[str, dict[str, Any]] = {}
    for entry in entries:
        sid = entry.get("id")
        if not sid:
            raise ValueError(f"Registry entry missing 'id': {entry!r}")
        if sid in by_id:
            raise ValueError(f"Duplicate style ID in registry: {sid!r}")
        by_id[sid] = entry
        slug = entry.get("slug")
        if slug and slug not in by_alias:
            by_alias[slug] = entry
        for alias in entry.get("aliases") or []:
            if alias and alias not in by_alias:
                by_alias[alias] = entry
    return by_id, by_alias


def resolve_style(
    identifier: str,
    *,
    entries: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Resolve an exact case-sensitive ID or registered alias to a verified registry entry."""
    key = (identifier or "").strip()
    if not key:
        raise UnknownStyleError(identifier, list(APPROVED_40_IDS[:5]))

    catalog = entries if entries is not None else load_registry()
    by_id, by_alias = _build_lookup(catalog)

    entry = by_id.get(key) or by_alias.get(key)
    if entry is None and "/" not in key:
        # Allow unambiguous lowercase bare slug aliases (legacy plans only),
        # while never relaxing case sensitivity on explicit `<source>/<name>` IDs.
        lower_matches = [
            e for alias, e in by_alias.items()
            if alias.lower() == key.lower() and "/" not in alias
        ]
        if len(lower_matches) == 1:
            entry = lower_matches[0]

    if entry is None:
        candidates = list(by_id.keys()) + list(by_alias.keys())
        close = difflib.get_close_matches(key, candidates, n=5, cutoff=0.35)
        if not close:
            # Also try matching lowercased candidates to guide exact-case typos.
            lower_map = {c.lower(): c for c in candidates}
            close_low = difflib.get_close_matches(key.lower(), list(lower_map.keys()), n=5, cutoff=0.35)
            close = [lower_map[c] for c in close_low]
        raise UnknownStyleError(key, close)

    recipe_rel = str(entry.get("recipe_location") or "")
    if not any(recipe_rel.startswith(prefix) for prefix in TRUSTED_RECIPE_PREFIXES):
        raise ValueError(f"Style {entry['id']!r} points outside trusted recipe directories: {recipe_rel!r}")
    resolve_trusted_path(recipe_rel)
    return entry


def rank_styles(
    topic: str,
    *,
    shortlisted_only: bool = False,
    category: str | None = None,
    pack: str | None = None,
    tier: str | None = None,
    top: int = 5,
    entries: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Rank styles for a topic query and attach a concise selection reason."""
    catalog = entries if entries is not None else load_registry()
    raw_tokens = re.findall(r"[a-z0-9]+", (topic or "").lower())
    raw_set = set(raw_tokens)
    expanded: list[str] = list(raw_tokens)
    for tok in raw_tokens:
        expanded.extend(TOPIC_SYNONYMS.get(tok, ()))
    unique_tokens = list(dict.fromkeys(expanded))

    scored: list[tuple[float, dict[str, Any], list[str]]] = []
    for entry in catalog:
        if shortlisted_only and not entry.get("shortlisted_40"):
            continue
        if category and category.lower() not in str(entry.get("category", "")).lower():
            continue
        if pack and entry.get("pack") != pack:
            continue
        if tier and str(entry.get("default_tier", "")).lower() != tier.lower():
            continue

        id_text = str(entry.get("id", "")).lower()
        name_text = str(entry.get("display_name") or entry.get("en") or "").lower()
        tags_text = " ".join(str(x).lower() for x in (entry.get("topic_tags") or []))
        uses_text = " ".join(str(x).lower() for x in (entry.get("best_uses") or entry.get("uses") or []))
        body_text = " ".join(
            str(entry.get(k, "")).lower()
            for k in ("category", "line", "summary", "materials", "motion", "native_moves")
        )

        score = 0.0
        matched: list[str] = []
        for tok in unique_tokens:
            mult = 1.6 if tok in raw_set else 0.45
            pts = 0.0
            if tok in id_text:
                pts += 4.0
            if tok in name_text:
                pts += 3.5
            if tok in tags_text:
                pts += 3.0
            if tok in uses_text:
                pts += 2.2
            if tok in body_text:
                pts += 1.0
            if pts > 0:
                score += pts * mult
                if tok not in matched:
                    matched.append(tok)

        if not unique_tokens:
            score = 1.0 if entry.get("shortlisted_40") else 0.5
        elif entry.get("shortlisted_40") and score > 0:
            score += 0.4

        if score > 0:
            scored.append((score, entry, matched))

    scored.sort(key=lambda item: (-item[0], not bool(item[1].get("shortlisted_40")), item[1]["id"]))
    results: list[dict[str, Any]] = []
    for score, entry, matched in scored[: max(1, top)]:
        uses_preview = ", ".join((entry.get("best_uses") or entry.get("uses") or [])[:3])
        if matched:
            reason = f"Matches {', '.join(matched[:4])}; built for {uses_preview or entry.get('category')} ({entry.get('default_tier')})."
        else:
            reason = f"Curated {entry.get('pack')} style for {uses_preview or entry.get('category')} ({entry.get('default_tier')})."
        results.append({
            **entry,
            "rank_score": round(score, 2),
            "rank_reason": reason,
        })
    return results


def validate_registry(
    *,
    entries: list[dict[str, Any]] | None = None,
    check_previews: bool = False,
    check_examples: bool = False,
) -> dict[str, Any]:
    """Validate ID uniqueness, exact 40-style manifest, legacy compatibility, and asset paths."""
    catalog = entries if entries is not None else load_registry()
    errors: list[str] = []
    warnings: list[str] = []

    seen_ids: set[str] = set()
    shortlisted_ids: list[str] = []
    legacy_count = 0

    required_fields = (
        "id", "slug", "display_name", "source", "version", "topic_tags",
        "best_uses", "evidence_type", "default_tier", "palette", "typography",
        "framing", "motion_rules", "sound_cues", "rejection_criteria",
        "recipe_location", "preview_path", "credit",
    )

    for idx, entry in enumerate(catalog):
        sid = entry.get("id")
        if not isinstance(sid, str) or not sid:
            errors.append(f"Entry {idx} missing string id")
            continue
        if sid in seen_ids:
            errors.append(f"Duplicate id: {sid}")
        seen_ids.add(sid)

        for field in required_fields:
            if field not in entry or entry[field] in (None, ""):
                errors.append(f"{sid}: missing required field {field!r}")

        if entry.get("shortlisted_40"):
            shortlisted_ids.append(sid)
        else:
            legacy_count += 1

        try:
            recipe = resolve_trusted_path(str(entry.get("recipe_location", "")))
            if not recipe.is_file():
                errors.append(f"{sid}: recipe file missing at {entry.get('recipe_location')}")
        except Exception as exc:
            errors.append(f"{sid}: invalid recipe_location ({exc})")

        preview_rel = str(entry.get("preview_path", ""))
        try:
            preview = resolve_trusted_path(preview_rel)
            if check_previews and not preview.is_file():
                errors.append(f"{sid}: preview missing at {preview_rel}")
        except Exception as exc:
            errors.append(f"{sid}: invalid preview_path ({exc})")

        if entry.get("shortlisted_40") and check_examples:
            ex_rel = str(entry.get("example_path", ""))
            try:
                ex_file = resolve_trusted_path(ex_rel)
                if not ex_file.is_file():
                    errors.append(f"{sid}: example file missing at {ex_rel}")
            except Exception as exc:
                errors.append(f"{sid}: invalid example_path ({exc})")

    missing_40 = [sid for sid in APPROVED_40_IDS if sid not in seen_ids]
    extra_40 = [sid for sid in shortlisted_ids if sid not in APPROVED_40_SET]
    if missing_40:
        errors.append(f"Missing approved shortlisted IDs: {missing_40}")
    if extra_40:
        errors.append(f"Unexpected shortlisted IDs outside approved 40: {extra_40}")
    if len(shortlisted_ids) != 40:
        errors.append(f"Expected 40 shortlisted entries, found {len(shortlisted_ids)}")

    return {
        "passed": len(errors) == 0,
        "total_entries": len(catalog),
        "shortlisted_40_count": len(shortlisted_ids),
        "legacy_count": legacy_count,
        "errors": errors,
        "warnings": warnings,
    }


def _browser_styles_payload(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build deterministic browser payload preserving all legacy + new metadata fields."""
    payload: list[dict[str, Any]] = []
    for e in entries:
        item = dict(e)
        # Ensure preview URL is relative to docs/style-library/
        prev = str(e.get("preview_path") or "")
        if prev.startswith("docs/style-library/"):
            item["browser_preview"] = prev[len("docs/style-library/"):]
        else:
            item["browser_preview"] = prev
        payload.append(item)
    return payload


def build_browser_html(entries: list[dict[str, Any]] | None = None) -> str:
    """Deterministically generate docs/style-library/index.html from styles-data.json."""
    catalog = entries if entries is not None else load_registry()
    payload_json = json.dumps(_browser_styles_payload(catalog), ensure_ascii=False)
    boards_json = json.dumps(LEGACY_BOARDS, ensure_ascii=False)
    approved_json = json.dumps(list(APPROVED_40_IDS), ensure_ascii=False)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>MotionLab · Visual Style DNA Library ({len(catalog)} Styles · 40 Approved Pack)</title>
<style>
  :root {{
    --bg: #0b0c0e;
    --panel: #131519;
    --panel2: #1a1d23;
    --line: #2a2e36;
    --ink: #eceae4;
    --muted: #9298a2;
    --accent: #ff5b36;
    --accent-soft: rgba(255, 91, 54, 0.14);
    --gold: #dda82e;
    --teal: #3fb8a8;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg);
    color: var(--ink);
    font-family: Inter, system-ui, -apple-system, sans-serif;
    line-height: 1.45;
    padding-bottom: 110px;
  }}
  header {{
    position: sticky;
    top: 0;
    z-index: 40;
    background: rgba(11, 12, 14, 0.95);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--line);
    padding: 16px 28px;
  }}
  .top-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    align-items: center;
    justify-content: space-between;
    max-width: 1480px;
    margin: 0 auto 12px;
  }}
  h1 {{ font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }}
  h1 span {{ color: var(--accent); }}
  .subtitle {{ font-size: 13px; color: var(--muted); }}
  .search-wrap {{ display: flex; gap: 10px; align-items: center; flex: 1; max-width: 520px; }}
  input[type="search"] {{
    width: 100%;
    background: var(--panel);
    border: 1px solid var(--line);
    color: var(--ink);
    padding: 9px 13px;
    font-size: 14px;
    border-radius: 6px;
    outline: none;
  }}
  input[type="search"]:focus {{ border-color: var(--accent); }}
  .pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    max-width: 1480px;
    margin: 0 auto 8px;
  }}
  .pill {{
    background: var(--panel);
    border: 1px solid var(--line);
    color: var(--muted);
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }}
  .pill:hover {{ color: var(--ink); border-color: #464c59; }}
  .pill.active {{ background: var(--accent-soft); border-color: var(--accent); color: var(--ink); }}
  .pill.pack-pill.active {{ background: rgba(221, 168, 46, 0.16); border-color: var(--gold); color: #ffe7a3; }}
  main {{ max-width: 1480px; margin: 24px auto; padding: 0 28px; }}
  .cat-section {{ margin-bottom: 46px; }}
  .cat-header {{
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 14px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--line);
  }}
  .cat-title {{ font-size: 20px; font-weight: 800; }}
  .cat-count {{ font-family: ui-monospace, SFMono-Regular, monospace; font-size: 12px; color: var(--accent); }}
  .board-wrap {{
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 10px;
    overflow: hidden;
    margin-bottom: 18px;
    cursor: zoom-in;
  }}
  .board-wrap img {{ width: 100%; max-height: 500px; object-fit: cover; display: block; background: #0d0f12; }}
  .board-caption {{
    padding: 8px 14px;
    font-size: 12px;
    color: var(--muted);
    border-top: 1px solid var(--line);
    display: flex;
    justify-content: space-between;
    gap: 12px;
    font-family: ui-monospace, SFMono-Regular, monospace;
  }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 14px; }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 15px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .card:hover {{ border-color: #495060; }}
  .card.picked {{ border-color: var(--accent); background: #18161a; }}
  .preview-frame {{
    position: relative;
    width: 100%;
    height: 290px;
    border-radius: 8px;
    overflow: hidden;
    background: #0d0f12;
    border: 1px solid var(--line);
    cursor: zoom-in;
  }}
  .preview-frame img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .preview-badge {{
    position: absolute;
    left: 8px;
    bottom: 8px;
    background: rgba(11, 12, 14, 0.86);
    border: 1px solid rgba(255,255,255,0.14);
    padding: 2px 7px;
    border-radius: 4px;
    font-family: ui-monospace, monospace;
    font-size: 10px;
    color: #e6e4de;
  }}
  .tier-badge {{
    position: absolute;
    right: 8px;
    bottom: 8px;
    background: rgba(63, 184, 168, 0.18);
    border: 1px solid rgba(63, 184, 168, 0.55);
    padding: 2px 7px;
    border-radius: 4px;
    font-family: ui-monospace, monospace;
    font-size: 10px;
    color: #9df3e8;
  }}
  .card-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
  .slug-badge {{
    font-family: ui-monospace, SFMono-Regular, monospace;
    font-size: 11px;
    color: #ffd3a8;
    background: var(--panel2);
    padding: 2px 7px;
    border-radius: 4px;
    border: 1px solid var(--line);
    white-space: nowrap;
  }}
  .card-title {{ font-size: 16px; font-weight: 700; }}
  .card-cn {{ font-size: 12px; color: var(--muted); font-weight: 500; margin-left: 6px; }}
  .card-line {{ font-size: 13px; color: #c7cbd2; }}
  .swatches {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .swatch {{
    width: 22px; height: 22px; border-radius: 4px;
    border: 1px solid rgba(255,255,255,0.18); cursor: pointer;
  }}
  .uses {{ display: flex; flex-wrap: wrap; gap: 5px; }}
  .use-tag {{ font-size: 11px; color: var(--muted); background: var(--panel2); padding: 2px 7px; border-radius: 4px; }}
  .dna-mini {{
    font-size: 12px; color: var(--muted); border-top: 1px solid var(--line);
    padding-top: 9px; display: grid; gap: 4px;
  }}
  .dna-mini strong {{ color: #d6d9df; font-weight: 600; }}
  .card-actions {{ margin-top: auto; display: flex; flex-wrap: wrap; gap: 6px; padding-top: 4px; }}
  button {{
    cursor: pointer; border: 1px solid var(--line); background: var(--panel2);
    color: var(--ink); padding: 6px 10px; border-radius: 6px; font-size: 12px; font-weight: 600;
  }}
  button:hover {{ border-color: #5b6374; }}
  button.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  button.picked-btn {{ background: var(--accent-soft); border-color: var(--accent); color: #ffb8a8; }}
  .tray {{
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 50;
    background: rgba(16, 18, 22, 0.96); border-top: 1px solid var(--line);
    padding: 12px 28px; display: flex; flex-wrap: wrap; align-items: center;
    justify-content: space-between; gap: 12px; backdrop-filter: blur(10px);
  }}
  .tray-picks {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 13px; }}
  .pick-chip {{
    background: var(--accent-soft); border: 1px solid var(--accent);
    color: var(--ink); padding: 3px 9px; border-radius: 999px; font-size: 12px; cursor: pointer;
  }}
  dialog {{
    margin: auto; max-width: 860px; width: calc(100% - 32px);
    background: var(--panel); color: var(--ink); border: 1px solid var(--line);
    border-radius: 12px; padding: 22px;
  }}
  dialog::backdrop {{ background: rgba(0, 0, 0, 0.78); }}
  .modal-head {{
    display: flex; justify-content: space-between; align-items: flex-start;
    gap: 12px; margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid var(--line);
  }}
  .dna-sec {{ margin-bottom: 12px; }}
  .dna-sec h4 {{
    font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em;
    color: var(--accent); margin-bottom: 4px; font-family: ui-monospace, monospace;
  }}
  .dna-sec p, .dna-sec li {{ font-size: 13px; color: #d5d8de; }}
  .dna-sec ul {{ margin-left: 18px; }}
  .lightbox {{ max-width: 1320px; padding: 12px; background: #0b0c0e; }}
  .lightbox img {{ width: 100%; height: auto; max-height: 82vh; object-fit: contain; display: block; border-radius: 6px; }}
  .cmd-box {{
    font-family: ui-monospace, monospace; font-size: 12px; background: #0d0f14;
    border: 1px solid var(--line); padding: 8px 10px; border-radius: 6px; color: #ffe7a3;
    word-break: break-all;
  }}
</style>
</head>
<body>
<header>
  <div class="top-row">
    <div>
      <h1>MotionLab · <span>Style DNA Library &amp; 40-Style Gallery</span></h1>
      <div class="subtitle">{len(catalog)} total styles (40 integrated shortlisted pack + 66 Lemo-Opuscar library) · offline search, verified previews &amp; copyable requests</div>
    </div>
    <div class="search-wrap">
      <input id="search" type="search" placeholder="Search ID, topic, palette #hex, motion move, tier, or use (e.g. mm/kalamkari, 3d, radar, receipt)..." />
    </div>
  </div>
  <div id="pack-pills" class="pills"></div>
  <div id="pills" class="pills"></div>
</header>

<main id="main"></main>

<div class="tray">
  <div class="tray-picks" id="tray-picks">
    <span style="color:var(--muted)">No styles shortlisted yet — click <strong>+ Shortlist</strong> or <strong>Copy Request</strong> on any style.</span>
  </div>
  <div style="display:flex;gap:8px;">
    <button id="clear-picks">Clear</button>
    <button id="copy-picks" class="primary">Copy Shortlist Summary</button>
  </div>
</div>

<dialog id="dna-modal">
  <div class="modal-head">
    <div>
      <div id="m-slug" class="slug-badge" style="display:inline-block;margin-bottom:6px;"></div>
      <h2 id="m-title"></h2>
    </div>
    <button id="m-close">Close</button>
  </div>
  <div id="m-body"></div>
</dialog>

<dialog id="img-modal" class="lightbox">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <span id="img-title" style="font-size:13px;font-family:ui-monospace,monospace;color:var(--muted);"></span>
    <button id="img-close">Close</button>
  </div>
  <img id="img-full" src="" alt="Preview" />
</dialog>

<script>
const STYLES = {payload_json};
const BOARDS = {boards_json};
const APPROVED_40 = new Set({approved_json});

const PACK_FILTERS = [
  {{ key: "approved40", label: "Approved 40 Pack" }},
  {{ key: "indian-14", label: "Indian Storytelling" }},
  {{ key: "explainer-reference-23", label: "Explainer & Documentary" }},
  {{ key: "three-preset-3", label: "3D Presets" }},
  {{ key: "all", label: "All Styles" }},
];

const categories = ["All", ...new Set([...Object.keys(BOARDS), ...STYLES.map(s => s.category || "Other")])];
let activePack = "approved40";
let activeCat = "All";
let query = "";
const picks = new Set();

const packPillsEl = document.getElementById("pack-pills");
const pillsEl = document.getElementById("pills");
const mainEl = document.getElementById("main");
const searchEl = document.getElementById("search");
const modal = document.getElementById("dna-modal");
const imgModal = document.getElementById("img-modal");

function makeProductionRequest(s) {{
  const topic = (s.best_uses && s.best_uses[0]) || (s.uses && s.uses[0]) || "short visual explainer";
  if (s.default_tier === "tier2a" && String(s.id).startsWith("3d/")) {{
    return `/make-3d ${{topic}}, style ${{s.id}}, 15s`;
  }}
  return `/make-video ${{topic}}, 45s, English, style ${{s.id}}`;
}}

function renderPackPills() {{
  packPillsEl.innerHTML = "";
  PACK_FILTERS.forEach(pf => {{
    const count = pf.key === "all"
      ? STYLES.length
      : pf.key === "approved40"
        ? STYLES.filter(s => s.shortlisted_40).length
        : STYLES.filter(s => s.pack === pf.key).length;
    const b = document.createElement("button");
    b.className = "pill pack-pill" + (activePack === pf.key ? " active" : "");
    b.textContent = `${{pf.label}} (${{count}})`;
    b.onclick = () => {{ activePack = pf.key; activeCat = "All"; renderPackPills(); renderPills(); renderMain(); }};
    packPillsEl.appendChild(b);
  }});
}}

function renderPills() {{
  pillsEl.innerHTML = "";
  if (activePack !== "all") return;
  categories.forEach(cat => {{
    const count = cat === "All" ? STYLES.length : STYLES.filter(s => (s.category || "Other") === cat).length;
    if (!count) return;
    const b = document.createElement("button");
    b.className = "pill" + (activeCat === cat ? " active" : "");
    b.textContent = `${{cat}} (${{count}})`;
    b.onclick = () => {{ activeCat = cat; renderPills(); renderMain(); }};
    pillsEl.appendChild(b);
  }});
}}

function matches(s) {{
  if (activePack === "approved40" && !s.shortlisted_40) return false;
  if (activePack !== "all" && activePack !== "approved40" && s.pack !== activePack) return false;
  if (activePack === "all" && activeCat !== "All" && s.category !== activeCat) return false;
  if (!query) return true;
  const hay = [
    s.id, s.slug, s.display_name, s.en, s.cn, s.category, s.pack, s.source,
    s.evidence_type, s.default_tier, s.line, s.summary,
    ...(s.topic_tags || []), ...(s.best_uses || s.uses || []), ...(s.hexes || []),
    typeof s.motion_rules === "string" ? s.motion_rules : JSON.stringify(s.motion_rules || {{}}),
    typeof s.sound_cues === "string" ? s.sound_cues : JSON.stringify(s.sound_cues || {{}}),
  ].join(" ").toLowerCase();
  return hay.includes(query);
}}

function renderTray() {{
  const host = document.getElementById("tray-picks");
  if (!picks.size) {{
    host.innerHTML = `<span style="color:var(--muted)">No styles shortlisted yet — click <strong>+ Shortlist</strong> or <strong>Copy Request</strong> on any style.</span>`;
    return;
  }}
  host.innerHTML = `<span style="color:var(--muted);margin-right:4px;">Shortlist (${{picks.size}}):</span>`;
  picks.forEach(sid => {{
    const chip = document.createElement("span");
    chip.className = "pick-chip";
    chip.textContent = `${{sid}} ×`;
    chip.onclick = () => {{ picks.delete(sid); renderTray(); renderMain(); }};
    host.appendChild(chip);
  }});
}}

function formatMaybeObj(val) {{
  if (!val) return "";
  if (typeof val === "string") return val;
  return Object.entries(val).map(([k, v]) => `<strong>${{k}}:</strong> ${{Array.isArray(v) ? v.join(", ") : v}}`).join(" · ");
}}

function openDna(s) {{
  document.getElementById("m-slug").textContent = `${{s.id}} · ${{s.default_tier}} · ${{s.verification_status || s.evidence_type}}`;
  document.getElementById("m-title").textContent = `${{s.display_name || s.en}}${{s.cn ? " · " + s.cn : ""}}`;
  const body = document.getElementById("m-body");
  const hexes = (s.palette && s.palette.hexes) || s.hexes || [];
  const sw = hexes.length
    ? `<div class="swatches" style="margin-bottom:12px;">${{hexes.map(h => `<div class="swatch" style="background:${{h}}" title="${{h}}"></div><span style="font-family:monospace;font-size:11px;color:#9aa0aa;margin-right:6px;">${{h}}</span>`).join("")}}</div>`
    : "";
  const rej = Array.isArray(s.rejection_criteria) && s.rejection_criteria.length
    ? `<ul>${{s.rejection_criteria.map(r => `<li>${{r}}</li>`).join("")}}</ul>`
    : "";
  const secs = [
    ["Summary & Origin", [s.summary, s.origin_notes].filter(Boolean).join(" — ")],
    ["Typography", formatMaybeObj(s.typography_spec || s.typography)],
    ["Framing & Safe Zones", formatMaybeObj(s.framing)],
    ["Motion Rules", formatMaybeObj(s.motion_rules || s.motion)],
    ["Sound Cues", formatMaybeObj(s.sound_cues)],
    ["Materials & Engine", s.materials || s.engine],
    ["Rejection Criteria", rej],
  ].filter(([, v]) => v);
  const reqCmd = makeProductionRequest(s);
  body.innerHTML = sw
    + `<div class="dna-sec"><h4>Copyable Production Request</h4><div class="cmd-box">${{reqCmd}}</div></div>`
    + secs.map(([k, v]) => `<div class="dna-sec"><h4>${{k}}</h4><div>${{v}}</div></div>`).join("")
    + `<div style="font-size:12px;color:var(--muted);margin-top:12px;">Recipe: <code>${{s.recipe_location}}</code>${{s.example_path ? ` · Example: <code>${{s.example_path}}</code>` : ""}} · Credit: ${{s.credit}}</div>`;
  modal.showModal();
}}

function renderCard(s) {{
  const card = document.createElement("article");
  card.className = "card" + (picks.has(s.id) ? " picked" : "");
  const hexes = (s.palette && s.palette.hexes) || s.hexes || [];
  const swHtml = hexes.length
    ? hexes.slice(0, 7).map(h => `<div class="swatch" style="background:${{h}}" title="Copy ${{h}}" onclick="navigator.clipboard?.writeText('${{h}}')"></div>`).join("")
    : `<span style="font-size:11px;color:var(--muted);font-family:monospace;">Material-driven palette</span>`;
  const uses = s.best_uses || s.uses || [];
  const usesHtml = uses.slice(0, 4).map(u => `<span class="use-tag">${{u}}</span>`).join("");
  const previewSrc = s.browser_preview || "";
  const evLabel = s.verification_status === "verified_example"
    ? `Verified · ${{s.evidence_type}}`
    : (s.evidence_type === "upstream_recipe" ? "Upstream Lemo" : s.evidence_type);
  const reqCmd = makeProductionRequest(s);

  card.innerHTML = `
    <div class="preview-frame" title="Enlarge preview">
      <img src="${{previewSrc}}" alt="${{s.display_name || s.en}} preview" loading="lazy" />
      <span class="preview-badge">${{evLabel}}</span>
      <span class="tier-badge">${{s.default_tier}}</span>
    </div>
    <div class="card-top">
      <div>
        <div class="card-title">${{s.display_name || s.en}}<span class="card-cn">${{s.cn || ""}}</span></div>
      </div>
      <span class="slug-badge">${{s.id}}</span>
    </div>
    <div class="card-line">${{s.line || s.summary || ""}}</div>
    <div class="swatches">${{swHtml}}</div>
    <div class="uses">${{usesHtml}}</div>
    <div class="dna-mini">
      ${{s.motion_rules && s.motion_rules.required_action ? `<div><strong>Required action:</strong> ${{s.motion_rules.required_action}}</div>` : ""}}
      <div><strong>Recipe:</strong> <code>${{s.recipe_location}}</code></div>
    </div>
    <div class="card-actions">
      <button class="inspect-btn">DNA &amp; Recipe</button>
      <button class="copy-id-btn">Copy ID</button>
      <button class="copy-req-btn">Copy Request</button>
      <button class="pick-btn ${{picks.has(s.id) ? "picked-btn" : ""}}">${{picks.has(s.id) ? "✓" : "+"}}</button>
    </div>
  `;

  card.querySelector(".preview-frame").onclick = () => {{
    document.getElementById("img-title").textContent = `${{s.id}} — ${{s.display_name || s.en}} (${{evLabel}})`;
    document.getElementById("img-full").src = previewSrc;
    imgModal.showModal();
  }};
  card.querySelector(".inspect-btn").onclick = () => openDna(s);
  card.querySelector(".copy-id-btn").onclick = async (ev) => {{
    try {{ await navigator.clipboard.writeText(s.id); }} catch {{}}
    ev.target.textContent = "Copied ID!";
    setTimeout(() => {{ ev.target.textContent = "Copy ID"; }}, 1200);
  }};
  card.querySelector(".copy-req-btn").onclick = async (ev) => {{
    try {{ await navigator.clipboard.writeText(reqCmd); }} catch {{}}
    ev.target.textContent = "Copied!";
    setTimeout(() => {{ ev.target.textContent = "Copy Request"; }}, 1200);
  }};
  card.querySelector(".pick-btn").onclick = () => {{
    if (picks.has(s.id)) picks.delete(s.id); else picks.add(s.id);
    renderTray();
    renderMain();
  }};
  return card;
}}

function renderMain() {{
  mainEl.innerHTML = "";
  const filtered = STYLES.filter(matches);
  if (!filtered.length) {{
    mainEl.innerHTML = `<p style="color:var(--muted);padding:32px 0;">No styles match "${{query}}".</p>`;
    return;
  }}

  if (activePack !== "all") {{
    const sec = document.createElement("section");
    sec.className = "cat-section";
    const head = document.createElement("div");
    head.className = "cat-header";
    const title = PACK_FILTERS.find(p => p.key === activePack)?.label || "Styles";
    head.innerHTML = `<div class="cat-title">${{title}}</div><div class="cat-count">${{filtered.length}} styles</div>`;
    sec.appendChild(head);
    const grid = document.createElement("div");
    grid.className = "grid";
    filtered.forEach(s => grid.appendChild(renderCard(s)));
    sec.appendChild(grid);
    mainEl.appendChild(sec);
    return;
  }}

  const groups = new Map();
  filtered.forEach(s => {{
    const g = s.category || "Other";
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push(s);
  }});

  groups.forEach((items, cat) => {{
    const sec = document.createElement("section");
    sec.className = "cat-section";
    const head = document.createElement("div");
    head.className = "cat-header";
    head.innerHTML = `<div class="cat-title">${{cat}}</div><div class="cat-count">${{items.length}} styles</div>`;
    sec.appendChild(head);

    if (BOARDS[cat]) {{
      const [boardFile, boardDesc] = BOARDS[cat];
      const board = document.createElement("div");
      board.className = "board-wrap";
      board.innerHTML = `<img src="boards/${{boardFile}}" alt="${{cat}} Nano Banana moodboard" loading="lazy" /><div class="board-caption"><span>NANO BANANA BOARD · ${{boardDesc}}</span><span>Click to enlarge</span></div>`;
      board.onclick = () => {{
        document.getElementById("img-title").textContent = `${{cat}} — Nano Banana Visual Board`;
        document.getElementById("img-full").src = `boards/${{boardFile}}`;
        imgModal.showModal();
      }};
      sec.appendChild(board);
    }}

    const grid = document.createElement("div");
    grid.className = "grid";
    items.forEach(s => grid.appendChild(renderCard(s)));
    sec.appendChild(grid);
    mainEl.appendChild(sec);
  }});
}}

searchEl.oninput = (e) => {{ query = e.target.value.trim().toLowerCase(); renderMain(); }};
document.getElementById("m-close").onclick = () => modal.close();
document.getElementById("img-close").onclick = () => imgModal.close();
modal.onclick = (e) => {{ if (e.target === modal) modal.close(); }};
imgModal.onclick = (e) => {{ if (e.target === imgModal) imgModal.close(); }};
document.getElementById("clear-picks").onclick = () => {{ picks.clear(); renderTray(); renderMain(); }};
document.getElementById("copy-picks").onclick = async () => {{
  const list = [...picks].join(", ");
  const msg = list ? `Shortlisted MotionLab styles: ${{list}}` : "No styles shortlisted yet.";
  try {{ await navigator.clipboard.writeText(msg); }} catch {{}}
  document.getElementById("copy-picks").textContent = list ? "Copied!" : "Pick styles first";
  setTimeout(() => {{ document.getElementById("copy-picks").textContent = "Copy Shortlist Summary"; }}, 1400);
}};

renderPackPills();
renderPills();
renderMain();
renderTray();
</script>
</body>
</html>
"""


def write_browser_html(entries: list[dict[str, Any]] | None = None, out_path: Path = BROWSER_HTML_PATH) -> Path:
    html_text = build_browser_html(entries)
    out_path.write_text(html_text, encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_build = sub.add_parser("build", help="Validate registry and deterministically rebuild index.html")
    p_build.add_argument("--check-previews", action="store_true")
    p_build.add_argument("--check-examples", action="store_true")

    p_val = sub.add_parser("validate", help="Validate the 106-style registry and 40 approved IDs")
    p_val.add_argument("--check-previews", action="store_true")
    p_val.add_argument("--check-examples", action="store_true")

    p_list = sub.add_parser("list", help="List registered styles with optional shortlist/pack/tier filters")
    p_list.add_argument("--shortlisted", action="store_true")
    p_list.add_argument("--pack")
    p_list.add_argument("--tier")

    p_res = sub.add_parser("resolve", aliases=["show"], help="Resolve an ID or legacy slug")
    p_res.add_argument("identifier")

    p_rank = sub.add_parser("rank", help="Rank styles for a topic")
    p_rank.add_argument("topic", nargs="?", default=None)
    p_rank.add_argument("--topic", dest="topic_flag", default=None)
    p_rank.add_argument("--shortlisted", action="store_true")
    p_rank.add_argument("--pack")
    p_rank.add_argument("--tier")
    p_rank.add_argument("--top", type=int, default=5)

    args = parser.parse_args(argv)
    if args.cmd == "build":
        entries = load_registry()
        res = validate_registry(entries=entries, check_previews=args.check_previews, check_examples=args.check_examples)
        if not res["passed"]:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)
        out = write_browser_html(entries)
        print(json.dumps({**res, "browser_html": str(out)}, indent=2))
        return

    if args.cmd == "validate":
        res = validate_registry(check_previews=args.check_previews, check_examples=args.check_examples)
        print(json.dumps(res, indent=2))
        if not res["passed"]:
            sys.exit(1)
        return

    if args.cmd == "list":
        items = load_registry()
        if args.shortlisted:
            items = [e for e in items if e.get("id") in APPROVED_40_SET]
        if args.pack:
            items = [e for e in items if e.get("source_pack") == args.pack or e.get("pack") == args.pack]
        if args.tier:
            items = [e for e in items if e.get("default_tier") == args.tier]
        print(json.dumps({"count": len(items), "styles": items}, indent=2, ensure_ascii=False))
        return

    if args.cmd in ("resolve", "show"):
        try:
            entry = resolve_style(args.identifier)
        except UnknownStyleError as exc:
            print(json.dumps({"resolved": False, "error": str(exc), "suggestions": exc.suggestions}, indent=2), file=sys.stderr)
            sys.exit(1)
        print(json.dumps({"resolved": True, "style": entry}, indent=2, ensure_ascii=False))
        return

    if args.cmd == "rank":
        topic = args.topic_flag or args.topic
        if not topic:
            parser.error("rank requires a positional topic or --topic '<text>'")
        hits = rank_styles(
            topic,
            shortlisted_only=args.shortlisted,
            pack=args.pack,
            tier=args.tier,
            top=args.top,
        )
        print(json.dumps(hits, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
