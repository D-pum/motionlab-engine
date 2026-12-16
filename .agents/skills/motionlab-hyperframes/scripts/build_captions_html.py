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
    }}
    .cap-group {{
      position: absolute;
      width: 100%;
      text-align: center;
      font-family: "Archivo Black", Inter, sans-serif;
      font-size: {font_size}px;
      font-weight: 900;
      line-height: 1.16;
      letter-spacing: -0.01em;
      text-transform: uppercase;
      opacity: 0;
      visibility: hidden;
      overflow: visible;
    }}
    .cap-word {{
      display: inline-block;
      margin: 0 9px;
      color: {base_color};
      -webkit-text-stroke: 10px {stroke_color};
      paint-order: stroke fill;
      text-shadow: 0 6px 14px rgba(0, 0, 0, 0.85);
    }}
  </style>
  <div id="root" data-composition-id="captions">
    <div id="cap-band" class="cap-band" data-layout-allow-safe-zone data-layout-allow-caption-zone data-layout-allow-overflow></div>
  </div>
  <script>
    (function () {{
      const CHUNKS = {chunks_json};
      const band = document.getElementById("cap-band");
      const tl = gsap.timeline({{ paused: true }});

      CHUNKS.forEach((ch, idx) => {{
        const grp = document.createElement("div");
        grp.className = "cap-group";
        grp.id = "cg-" + idx;
        const spans = ch.words.map((tok) => {{
          const sp = document.createElement("span");
          sp.className = "cap-word";
          sp.textContent = tok.w;
          grp.appendChild(sp);
          return {{ sp, s: tok.s, e: tok.e }};
        }});
        band.appendChild(grp);

        tl.set(grp, {{ visibility: "visible" }}, ch.show_s);
        tl.fromTo(grp, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.05 }}, ch.show_s);

        spans.forEach((wObj) => {{
          tl.to(wObj.sp, {{ color: "{active_color}", y: -6, duration: 0.04 }}, wObj.s);
          tl.to(wObj.sp, {{ color: "{base_color}", y: 0, duration: 0.05 }}, wObj.e);
        }});

        tl.to(grp, {{ opacity: 0, duration: 0.06 }}, Math.max(ch.show_s + 0.06, ch.show_e - 0.06));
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
    parser.add_argument("--left", type=int, default=118)
    parser.add_argument("--right", type=int, default=210)
    parser.add_argument("--top", type=int, default=1180)
    parser.add_argument("--height", type=int, default=170)
    parser.add_argument("--font-size", type=int, default=54)
    parser.add_argument("--base-color", default="#f4f1ea")
    parser.add_argument("--active-color", default="#ff6b3d")
    parser.add_argument("--stroke-color", default="#0b0c0e")
    parser.add_argument("--normalize-display", action="store_true", help="Collapse spoken acronyms (e.g. 'I-P-O' -> 'IPO')")
    parser.add_argument("--display-map", type=Path, help="Optional JSON file mapping lowercase spoken tokens to display strings")
    parser.add_argument("--dry-run", action="store_true", help="Print summary without writing file")
    args = parser.parse_args()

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

    html = TEMPLATE.format(
        left=args.left,
        right=args.right,
        top=args.top,
        height=args.height,
        font_size=args.font_size,
        base_color=args.base_color,
        active_color=args.active_color,
        stroke_color=args.stroke_color,
        chunks_json=json.dumps(chunks, ensure_ascii=False),
    )

    if args.dry_run:
        print(f"Dry run: {len(words)} words -> {len(chunks)} caption chunks -> {out_path}")
        return

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Wrote {out_path} ({len(chunks)} chunks from {len(words)} words)")


if __name__ == "__main__":
    main()
