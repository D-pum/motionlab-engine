---
name: video-scriptwriting
description: Write or revise production-ready scripts for YouTube videos and Shorts, including outlines, timed narration cues, spoken-to-display cue pairs, and visual cues. Use when developing a video idea into a script or revising a script for voiceover and editing.
---

# Video Scriptwriting

Use the brief, approved title or thumbnail promise, research, and any available scripts the creator has approved. Match the creator's voice, pacing, and handoff format when there are examples. If examples are unavailable, use conversational narration and state any assumption about runtime that affects the draft. Preserve approved wording and untouched sections during targeted revisions.

## Runtime, word budget, and pacing

- **Runtime budget for Shorts / Reels:** Hard cap `90 s` (`~220 words`); target **`28–42 s` (`~70–105 words`)** for cold IG Reels and focused mechanism/puzzle Shorts—never pad once the proof lands.
- **One job per channel (Picture / Words / Sound):** Keep the spoken opener short enough to read in place; name *only* what the picture leaves open, in plain words first, introducing technical terms only when the viewer can see the part they name.
- **Visual state change cadence:** Require a concrete visual state change every `1–2` sentences (a camera move, cut, mechanical state transition, diagram highlight, or prop interaction) so the frame never stalls.
- **Pay in installments (and mid-video re-hook for `60–90 s`):** Reveal the first useful clue early so each answer creates the *next* sharper question. On `60–90 s` scripts, place a deliberate re-hook around `35–45 s`.
- **Write for the ear:** Read the narration aloud or rehearse it at speaking pace, trimming repeated ideas, filler, and sentences that overload a single breath. Leave room for pauses and moments carried by visuals or sound.
- **Verify facts & enforce objectivity:** Check consequential claims, numbers, quotations, and chronology against reliable sources. Flag unresolved facts that could change the narration and avoid invented dialogue or evidence. For disputes, policy, or current-affairs topics, steelman each side's core legal/factual argument rather than taking a partisan or melodramatic tone, avoid hype adjectives (`"shocking"`, `"snapped"`, `"destroyed"`), and explicitly distinguish verified record from contested claims and open outcomes.

## Spoken vs. Visual Cue Discipline

When writing `voice_cues.json` for Chatterbox TTS alongside on-screen graphics and captions:

- **Write clean natural notation — NEVER manually spell numbers out as alphabet words:** Write `"66%"`, `"2026"`, `"May 11, 1998"`, `"3:43 PM"`, `"₹75,000"`, `"$2,000"`, `"36–48%"`, `"999"`, `"Article 121"`, `"RBI"`, `"IPO"`, `"APR"` cleanly in `voice_cues.json`. `tools/text_norm.py` normalizes numbers, dates, times, currencies, ranges, ordinals, and acronyms into natural spoken English at TTS time while preserving approved script text in `voice_cues.json` and `voice_timings.json` (`captions.html` builds directly from Chatterbox's Whisper-aligned `words.json`). (Only hyphenate an unusual/obscure acronym not in `INITIALISMS` if misread, and register it via `--display-map`.)
- **Place explicit pauses (`pause_after` or `[PAUSE ...s]`):** Use `0.25–0.40 s` `pause_after` on normal cuts, and **`0.80–1.20 s` dramatic silence** right before major pivots or collisions (like `Cannae`'s *"Hannibal built a living trap instead"*). Inline `[PAUSE 1.0s]` markers split spoken segments (`C01.1`, `C01.2`) while preserving `parent_id` and grouped `parent_cues` spans in `voice_timings.json`. Use `0.00` on the final cue and leave a `0.6–2.0 s` visual/ambient sound tail in `index.html` and `sound.py`.

## Cannae × Hook Book Mode (High-Retention Narrative Pattern)

For historical, financial-trap, or strategic showdown Shorts where retention > "how-to tips", unify *The Hook Book*'s curiosity framing with `Cannae`'s continuous suspense:
- **First frame around one action + fixed mark (Mute Test, Ch. 4–5):** Open at `0.0 s` directly inside the physical world with one clear movement against a fixed reference mark (`86,000` crossing the river toward a thin pale crescent). Give each channel **one job**—do **not** stack top chapter headlines, floating banners, or competing text boxes over the central hero.
- **Pay in installments (`Ch. 7`) via Heist-Blueprint structure:** Establish Force A's brute push -> pause `0.8–1.2 s` -> drop a 5–7 word pivot -> show the trap's moving pieces upfront so viewers stay locked for the pleasure of seeing the mechanism lock shut (`85–90%` climax).
- **Plain physical verbs before jargon (`Ch. 3`):** Write *packed, bent backward, jammed together, snapped shut, folded in half* instead of abstract corporate/economic nouns (*accrued, breakage, consolidated*) until the visual already proved the mechanism.
- **Preserve the action thread across cuts (`Ch. 9`):** Keep one continuous spatial stage (`core/cameraRig.js` splines) or a shared cross-cut movement anchor so cuts never feel like unrelated slides.
- **Last-Line Cut Test & proof tail (`Ch. 7`):** End on the irreversible consequence/proof—test removing the final narration line if the final visual finishes the proof more cleanly on its own—and leave a `1.5–2.0 s` ambient sound tail instead of a `"Step 1 / 2 / 3"` homework checklist.

## Shape the Hook Backward from Proof

Never open with a vague accusation (*"You've used this wrong"*) or a flat topic label (*"Today we look at..."*). Give the unknown a concrete shape—**familiar object + normal expectation + violating detail**—chosen backward from the frame/document/test that proves the payoff:

1. **A Visible Puzzle**: Show an apparent contradiction against a fixed reference mark (*"Both gates are shut. What's lifting the boat?"*).
2. **Action First**: Drop straight into the contrasting result or decisive action at `0.00 s`, then unpack the cause.
3. **Expectation → Reversal**: State the familiar rule in one breath and immediately show the exception breaking it.
4. **Result Someone Came to Get**: Lead with the finished before/after proof so the viewer inspects the method.
5. **Trace of Something Larger**: Open on a tight visual anomaly (*satellite dots, odd clause, lone detail*), then widen to expose the system.
6. **Choice That Matters**: Put two concrete options, a deadline, and a visible consequence on screen so a stranger can take a side.

**Tests before locking the script:**
- **Mute Test:** Mute the opening—can a viewer at phone size still see what changed and what evidence to watch for?
- **Ending & Last-Line Cut Test:** End on a **visual proof**, a **consequence**, or a concrete **DM-send hypothesis** (*"Dad, this is why..."*). Delete the last line of narration and check: if the picture finishes the proof more cleanly without words, end on the picture.

## VO sheet handoff (always at the top of chat)

When delivering a script for recording or TTS, **always print a clean, plain-text VO sheet at the very top of your chat response** so the user can review or record `voice.wav` immediately without digging through prose or tables. Include estimated timestamps per beat and clean spoken lines only (no inline camera directions inside the spoken lines):

```text
VO SHEET — <Title> (~<XX>s / <NNN> words)

[00:00–00:08]
<Spoken line(s) for beat 1.>

[00:08–00:22]
<Spoken line(s) for beat 2.>
```

Below the VO sheet (or in `production-plan.json` for MotionLab), include the beat-by-beat visual, camera, and sound cues matched to the timed narration cues.
