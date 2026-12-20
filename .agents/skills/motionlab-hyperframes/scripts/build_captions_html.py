"""Generate HyperFrames Stickman word-level captions.html from words.json.

Groups words.json tokens into 1-3 word phrases (matching visual-investigation /
MotionLab Shorts lower-third rhythm) and writes a self-contained HyperFrames
<template> sub-composition with paused GSAP timeline on window.__timelines["captions"].

Usage:
  .venv/Scripts/python.exe .agents/skills/motionlab-hyperframes/scripts/build_captions_html.py productions/<slug>
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

DISPLAY_MAP = {
    "n-b-f-c": "NBFC",
    "r-b-i": "RBI",
    "i-p-o": "IPO",
    "u-b-s": "UBS",
    "u-s-a": "USA",
    "u-s": "US",
    "u-k": "UK",
    "e-u": "EU",
    "a-i": "AI",
    "a-p-r": "APR",
    "c-f-p-b": "CFPB",
    "s-e-b-i": "SEBI",
    "e-m-i": "EMI",
    "u-p-i": "UPI",
    "g-s-t": "GST",
    "k-y-c": "KYC",
    "t-d-s": "TDS",
    "h-d-f-c": "HDFC",
    "i-c-i-c-i": "ICICI",
    "g-d-p": "GDP",
    "s-e-c": "SEC",
    "f-d-a": "FDA",
}

# Offline bundled HyperFrames font families (embedded in hyperframes runtime).
PRESETS = {
    "dossier-editorial": """
    .cap-group {
      font-family: "EB Garamond", Georgia, serif;
      font-weight: 400;
    }
    .cap-phrase {
      display: inline-block;
      box-sizing: border-box;
      max-width: 100%;
      background: rgba(11,12,14,0.78);
      padding: 6px 14px;
      border-radius: 4px;
    }
    .cap-numeric { font-family: "IBM Plex Mono", "Courier New", monospace; }
""",
    "tactical-mono": """
    .cap-group {
      font-family: "Outfit", "Inter", sans-serif;
      font-weight: 700;
      text-transform: uppercase;
    }
    .cap-word {
      padding: 2px 10px;
      border-radius: 3px;
    }
    .cap-numeric { font-family: "JetBrains Mono", "Courier New", monospace; }
""",
    "swiss-clean": """
    .cap-group {
      font-family: "Oswald", "Inter", sans-serif;
      font-weight: 700;
      text-transform: uppercase;
    }
    .cap-mask {
      position: absolute;
      width: 100%;
      overflow: hidden;
    }
    .cap-word { text-shadow: 0 3px 8px rgba(0, 0, 0, 0.48); }
""",
    "kinetic-punch": """
    .cap-group {
      font-family: "Archivo Black", "Inter", sans-serif;
      font-weight: 400;
      text-transform: uppercase;
    }
    .cap-word {
      -webkit-text-stroke: 10px var(--stroke-color);
      paint-order: stroke fill;
      text-shadow: 0 6px 14px rgba(0, 0, 0, 0.85);
    }
""",
}

FONT_FORMATS = {
    ".woff2": "woff2",
    ".woff": "woff",
    ".ttf": "truetype",
    ".otf": "opentype",
}


def _prepare_local_font(prod: Path, font_family: str | None, font_file: Path | None) -> str:
    """Return CSS for explicit --font-family and/or local --font-file (@font-face)."""
    blocks: list[str] = []
    resolved_family = font_family.strip() if font_family and font_family.strip() else None

    if font_file is not None:
        src_path = font_file.resolve()
        if not src_path.is_file():
            raise FileNotFoundError(f"Caption font file not found: {src_path}")
        suffix = src_path.suffix.lower()
        if suffix not in FONT_FORMATS:
            raise ValueError(f"Unsupported local font extension {suffix}; expected one of {sorted(FONT_FORMATS)}")
        try:
            rel_path = src_path.relative_to(prod)
        except ValueError:
            fonts_dir = prod / "assets" / "fonts"
            fonts_dir.mkdir(parents=True, exist_ok=True)
            dest = fonts_dir / src_path.name
            if not dest.exists():
                shutil.copy2(src_path, dest)
            rel_path = dest.relative_to(prod)
        family = resolved_family or src_path.stem
        resolved_family = family
        family_lit = json.dumps(family)
        url_lit = "./" + rel_path.as_posix().lstrip("./")
        blocks.append(
            f"""
    @font-face {{
      font-family: {family_lit};
      src: url("{url_lit}") format("{FONT_FORMATS[suffix]}");
      font-weight: normal;
      font-style: normal;
      font-display: swap;
    }}"""
        )

    if resolved_family:
        blocks.append(
            f"""
    .cap-group {{
      font-family: {json.dumps(resolved_family)}, "Inter", sans-serif;
    }}"""
        )
    return "\n".join(blocks)

TEMPLATE = """<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      pointer-events: none;
      overflow: visible;
    }}
    .cap-band {{
      position: absolute;
      left: {left}px;
      right: {right}px;
      top: {top}px;
      height: {height}px;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      --base-color: {base_color};
      --active-color: {active_color};
      --stroke-color: {stroke_color};
    }}
    .cap-group {{
      width: 100%;
      text-align: center;
      font-size: {font_size}px;
      line-height: 1.16;
      letter-spacing: -0.01em;
      opacity: 0;
      visibility: hidden;
      overflow: visible;
    }}
    .cap-band > .cap-group {{ position: absolute; }}
    .cap-word {{
      display: inline-block;
      margin: 0 9px;
      color: var(--base-color);
    }}
{preset_css}
  </style>
  <div id="root" data-composition-id="captions">
    <div id="cap-band" class="cap-band" data-layout-allow-safe-zone data-layout-allow-caption-zone data-layout-allow-overflow></div>
  </div>
  <script>
    (function () {{
      const CHUNKS = {chunks_json};
      const preset = "{preset}";
      const band = document.getElementById("cap-band");
      const tl = gsap.timeline({{ paused: true }});
      const colors = getComputedStyle(band);
      const base = colors.getPropertyValue("--base-color").trim();
      const active = colors.getPropertyValue("--active-color").trim();
      const isDossier = preset === "dossier-editorial";
      const isTactical = preset === "tactical-mono";
      const isSwiss = preset === "swiss-clean";
      const isKinetic = preset === "kinetic-punch";

      CHUNKS.forEach((ch, idx) => {{
        const grp = document.createElement("div");
        grp.className = "cap-group";
        grp.id = "cg-" + idx;
        const phrase = isDossier ? document.createElement("span") : grp;
        if (isDossier) {{
          phrase.className = "cap-phrase";
          grp.appendChild(phrase);
        }}
        const spans = ch.words.map((tok) => {{
          const sp = document.createElement("span");
          sp.className = "cap-word";
          const isNumeric = /[0-9]/.test(tok.w);
          if ((isDossier || isTactical) && isNumeric) sp.classList.add("cap-numeric");
          sp.textContent = tok.w;
          phrase.appendChild(sp);
          return {{ sp, s: tok.s, e: tok.e, isNumeric }};
        }});
        if (isSwiss) {{
          const mask = document.createElement("div");
          mask.className = "cap-mask";
          mask.appendChild(grp);
          band.appendChild(mask);
        }} else {{
          band.appendChild(grp);
        }}

        tl.set(grp, {{ visibility: "visible" }}, ch.show_s);
        if (isKinetic) {{
          tl.fromTo(grp, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.05 }}, ch.show_s);
        }} else {{
          tl.set(grp, {{ opacity: 1 }}, ch.show_s);
        }}
        if (isDossier) {{
          tl.fromTo(phrase, {{ clipPath: "inset(0 100% 0 0)" }},
            {{ clipPath: "inset(0 0% 0 0)", duration: 0.12, ease: "power3.out" }}, ch.show_s);
        }}
        if (isSwiss) {{
          tl.fromTo(spans.map(({{ sp }}) => sp), {{ yPercent: 100 }},
            {{ yPercent: 0, duration: 0.14, ease: "expo.out" }}, ch.show_s);
        }}

        spans.forEach(({{ sp, s, e, isNumeric }}) => {{
          if (isKinetic) {{
            tl.to(sp, {{ color: active, y: -6, duration: 0.04 }}, s);
            tl.to(sp, {{ color: base, y: 0, duration: 0.05 }}, e);
          }} else if (isTactical) {{
            tl.fromTo(sp, {{ backgroundColor: "transparent", color: base }},
              {{ backgroundColor: active, color: "#0b0c0e", duration: 0.04, ease: "steps(1)", immediateRender: false }}, s);
            tl.set(sp, {{ backgroundColor: "transparent", color: base }}, e);
          }} else if (isDossier) {{
            tl.set(sp, {{ backgroundColor: active, color: "#0b0c0e", fontStyle: isNumeric ? "normal" : "italic" }}, s);
            tl.set(sp, {{ backgroundColor: "transparent", color: base, fontStyle: "normal" }}, e);
          }} else {{
            tl.set(sp, {{ color: active }}, s);
            tl.set(sp, {{ color: base }}, e);
          }}
        }});

        if (isKinetic) {{
          tl.to(grp, {{ opacity: 0, duration: 0.06 }}, Math.max(ch.show_s + 0.06, ch.show_e - 0.06));
        }}
        tl.set(grp, {{ opacity: 0, visibility: "hidden" }}, ch.show_e);
      }});

      window.__timelines = window.__timelines || {{}};
      window.__timelines["captions"] = tl;
    }})();
  </script>
</template>
"""


def _should_break(cur: list[dict], nxt: dict, max_words: int, max_chars: int) -> bool:
    if not cur:
        return False
    prev = cur[-1]
    if nxt["s"] - prev["e"] > 0.14:
        return True
    if prev["w"].endswith((".", "!", "?", ",", ";", ":")):
        return True
    if len(cur) >= max_words:
        return True
    projected = sum(len(t["w"]) for t in cur) + len(nxt["w"]) + len(cur)
    return projected > max_chars


def build_chunks(words: list[dict], max_words: int = 3, max_chars: int = 20) -> list[dict]:
    groups: list[list[dict]] = []
    cur: list[dict] = []
    for tok in words:
        clean = {"w": str(tok["w"]), "s": round(float(tok["s"]), 3), "e": round(float(tok["e"]), 3)}
        if _should_break(cur, clean, max_words=max_words, max_chars=max_chars):
            groups.append(cur)
            cur = []
        cur.append(clean)
    if cur:
        groups.append(cur)

    chunks: list[dict] = []
    for i, grp in enumerate(groups):
        s = grp[0]["s"]
        e = grp[-1]["e"]
        next_s = groups[i + 1][0]["s"] if i + 1 < len(groups) else None
        show_s = round(max(0.0, s - 0.03), 3)
        if next_s is not None:
            gap = next_s - e
            show_e = round(e + 0.09, 3) if gap > 0.18 else round(min(e, next_s - 0.02), 3)
        else:
            show_e = round(e + 0.09, 3)
        chunks.append({"words": grp, "s": s, "e": e, "show_s": show_s, "show_e": show_e})
    return chunks


def normalize_spoken_display(words: list[dict], extra_map: dict[str, str] | None = None) -> list[dict]:
    """Collapse spoken hyphenated acronyms (or custom --display-map entries) into display tokens."""
    mapping = {**DISPLAY_MAP, **(extra_map or {})}
    out = []
    for tok in words:
        w = str(tok["w"])
        low = re.sub(r"[^a-z0-9-]", "", w.lower())
        punct = w[len(w.rstrip(".,;:!?")) :]
        if low in mapping:
            out.append({"w": mapping[low] + punct, "s": tok["s"], "e": tok["e"]})
        else:
            out.append(tok)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Production folder containing words.json")
    parser.add_argument("--words-json", type=Path, help="Override path to words.json")
    parser.add_argument("--out", type=Path, help="Override output path (default: <prod>/compositions/captions.html)")
    parser.add_argument("--preset", choices=PRESETS, default="kinetic-punch", help="Caption typography and motion preset")
    parser.add_argument("--font-family", help="Explicit CSS font family override for captions (bundled or local @font-face)")
    parser.add_argument("--font-file", type=Path, help="Local .woff2/.woff/.ttf/.otf file to mount under assets/fonts/ via @font-face")
    parser.add_argument("--left", type=int, default=118)
    parser.add_argument("--right", type=int, default=210)
    parser.add_argument("--top", type=int, default=1180)
    parser.add_argument("--height", type=int, default=170)
    parser.add_argument("--font-size", type=int, default=54)
    parser.add_argument("--base-color", default="#f4f1ea")
    parser.add_argument("--active-color", help="Override the preset's active word color")
    parser.add_argument("--stroke-color", default="#0b0c0e")
    parser.add_argument("--normalize-display", action="store_true", help="Collapse spoken acronyms (e.g. 'I-P-O' -> 'IPO')")
    parser.add_argument("--display-map", type=Path, help="Optional JSON file mapping lowercase spoken tokens to display strings")
    parser.add_argument("--dry-run", action="store_true", help="Print summary without writing file")
    args = parser.parse_args()
    if (
        args.left < 118 or args.right < 210 or args.left + args.right >= 1080
        or args.top < 1180 or args.height <= 0 or args.top + args.height > 1350
    ):
        parser.error("Caption bounds must fit inside left 118, right 210, top 1180, height 170 on a 1080px canvas")

    prod = args.production_dir.resolve()
    words_path = args.words_json or (prod / "words.json")
    out_path = args.out or (prod / "compositions" / "captions.html")

    words = json.loads(words_path.read_text(encoding="utf-8"))
    if args.normalize_display or args.display_map:
        extra_map = (
            {k.lower(): str(v) for k, v in json.loads(args.display_map.read_text(encoding="utf-8")).items()}
            if args.display_map
            else None
        )
        words = normalize_spoken_display(words, extra_map=extra_map)
    chunks = build_chunks(words)
    font_override_css = _prepare_local_font(prod, args.font_family, args.font_file)
    preset_css = PRESETS[args.preset] + font_override_css

    html = TEMPLATE.format(
        left=args.left,
        right=args.right,
        top=args.top,
        height=args.height,
        font_size=args.font_size,
        base_color=args.base_color,
        active_color=args.active_color or ("#ff5a1f" if args.preset == "dossier-editorial" else "#ff6b3d"),
        stroke_color=args.stroke_color,
        preset=args.preset,
        preset_css=preset_css,
        chunks_json=json.dumps(chunks, ensure_ascii=False).replace("<", r"\u003c"),
    )

    if args.dry_run:
        print(f"Dry run: {len(words)} words -> {len(chunks)} caption chunks -> {out_path}")
        return

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Wrote {out_path} ({len(chunks)} chunks from {len(words)} words)")


if __name__ == "__main__":
    main()
