---
name: motionlab-research-media
description: >-
  Conduct primary-source research, extract verified statistics, timelines, and
  steelmanned controversies into FACTS.md, source and inspect open-license
  editorial media and CC0 audio stems, resize downloaded images (<= 1600 px),
  and log full attributions in CREDITS.md. Use for every MotionLab film with
  real-world facts, reporting, history, policy, or external media.
---

# MotionLab Research, Primary Data & Open Media

Read [AGENTS.md](../../../AGENTS.md) and [DIRECTOR-NOTES.md](../../../docs/DIRECTOR-NOTES.md). Quality storytelling starts with airtight research: never guess numbers, flatten controversies, invent quotes, or touch watermarked stock sites.

## 1. Primary-Source Fact & Data Gathering (`FACTS.md`)

For every real-world, policy, tech, corporate, historical, or investigative film, gather **verifiable primary data** before writing a line of script:

1. **Prefer primary filings over secondary summaries:** Cite named statutes, official press releases (`PIB`, `RBI`, `SEBI`, `CRIS`, court orders, parliamentary replies), audited annual reports, peer-reviewed studies, or official engineering docs—recording **exact publication date (`YYYY-MM-DD`)**, **institution**, and **exact numbers with numerator, denominator, and baseline** (never cherry-picked percentages without context).
2. **Collect visualizable data ready for motion design:** Extract exact timelines, before/after deltas, capacity breakdowns, geographic stops, or unit comparisons so the Director can turn verified numbers directly into `transit-map`, `chart`, `teardown`, or `visual-investigation` graphics without inventing placeholders.
3. **Steelman every side (for engagement + fairness):** Ban melodramatic hype (`"shocking"`, `"destroyed"`, `"exposed"`). For disputed systems, rules, or controversies, document **both**:
   - The strongest institutional / official rationale (circulars, abuse metrics, engineering constraints).
   - The strongest verified counter-evidence / consumer or public critique (PIL filings, edge-case failures, asymmetric incentives).
4. **Write structured tiers into `productions/<slug>/FACTS.md`:**
   - **Verified Record (`KNOWN`):** Exact dates, primary source URLs/titles, figures, verbatim short clauses.
   - **Data Breakdown / Timeline:** Clean bullet/table numbers ready for graphics and charts.
   - **Contested Claims & Controversies:** Side-by-side steelmanned arguments clearly attributed to each side.
   - **Unresolved Questions (`UNRESOLVED`):** Open inquiries, missing disclosures, or unverified hypotheses—never presented as settled fact.

## 2. Open-License Visual & Audio Foley Sourcing

1. **Real photography & archival records:** Search verified open-license sources (**Wikimedia Commons**, **Library of Congress**, **Smithsonian Open Access**, official public-domain government releases) when a beat gains realism from real places, hardware, or documents.
2. **Real CC0/PDM sound effects:** Query Openverse Audio (`https://api.openverse.org/v1/audio/?q=<term>&license=cc0,pdm`) or Wikimedia Commons for domain-authentic foley (`station ambience`, `mechanical ticks`, `shutters`, `diesels`, `paper stamps`) under `productions/<slug>/assets/sfx/`.
3. **Zero paid/watermarked scraping:** Never scrape or strip watermarks from paid stock sites (`Getty`, `Shutterstock`, `Alamy`, `iStock`, etc.).
4. **Visually inspect every downloaded image:** Open each saved image with `read_file` before using it to verify sharpness, orientation, crop room for captions, and absence of watermarks or compression artifacts. Keep project media under `productions/<slug>/assets/` with relative paths (`assets/...`, never leading `/`).

## 3. Resize Oversized Images (`<= 1600 px`)

Never leave multi-megapixel originals inside `productions/<slug>/assets/`. Resize external photos to display bounds (`max_edge = 1600`) immediately after download using `motionlab-engine` MCP (`call_mcp_tool`):

- **MCP tool:** `resize_media(target_path="productions/<slug>/assets", max_edge=1600)`
- **CLI fallback:** `.venv/Scripts/python.exe .agents/skills/motionlab-research-media/scripts/resize_media.py productions/<slug>/assets --max-edge 1600`

## 4. Attribution Ledger (`CREDITS.md`)

Log every external photo, archival scan, font, 3D model, and CC0/PDM audio stem in `productions/<slug>/CREDITS.md` with:
- Local relative file path (`assets/...`)
- Exact asset title & full source URL
- Author / archive / creator credit
- Exact license (`CC BY-SA 4.0`, `CC BY 4.0`, `CC0`, `Public Domain`, etc.) and attribution line
