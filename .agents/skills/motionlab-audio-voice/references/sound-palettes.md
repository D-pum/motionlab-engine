# Style-to-Sound Palettes (`tools/music_sfx.py`)

Match the score and foley density to the chosen visual treatment instead of reusing one generic beat. All instruments (`pad_chord`, `marimba`, `pluck`, `bass_note`, `brass`, `drum`, `pulse_note`) and SFX (`whoosh`, `pop`, `snap`, `thunk`, `ting`, `sting`, `rumble`, `crash`, `hydraulic_hiss`, `ratchet_clank`) live in `tools/music_sfx.py`.

## Visual Family → Audio Recipe

| Visual Family | Instruments & Harmony | Foley & Cut Hits | Tempo / Density |
|---|---|---|---|
| **Investigation / Legal / News** (`visual-investigation`, `halftone-dossier`, `news-package`) | Low minor `pad_chord` (Dm–Bb–Gm–A), sparse `marimba` / `pluck` eighths, subdued `bass_note` roots | Subtle `whoosh` + `pop` on locker cuts, `ting` on verified checks, `thunk` / `snap` on rulings or rejections, 1 Hz `pop` clock ticks | Leave breathing gaps at section turns (`0.2–0.3 s` pause before reveals) |
| **Mechanical / Teardown / Industrial** (`teardown`, `blueprint`, `circuit-board`) | Crisp `pluck` arpeggios, tight `bass_note` + `drum("kick")` / `drum("hat")` pulse | `ratchet_clank` on gear/axle locks, `hydraulic_hiss` on pneumatic/exploded spreads, `thunk` on housing seating | Lock percussive hits to exact mechanical keyframes |
| **Print / Hand-drawn / Historical** (`engraving`, `ink-wash`, `watercolor`, `woodcut`, `newsreel`) | Warm low-passed `pad_chord` + gentle `pluck` / `marimba`; avoid heavy electronic `drum` kits | Light paper-like `whoosh` (short `0.18–0.25 s` at low gain) + soft `pop` or `ting` on ink highlights | Sparse — let narration and natural silences carry weight |
| **Retro / Games / Hyper-Kinetic** (`pixel-rpg`, `hd-2d`, `microgame`, `game-show`) | `pulse_note` square leads, energetic `bass_note` + `drum("kick")` / `drum("snare")` / `drum("hat")` | Snappy `pop` (high `f0`), `ting` on score/level-up, short `sting` on dramatic twists | Beat-locked (`0.25 s` or `0.5 s` grid); pull gain down during fast VO |
| **Cinema / Tension / Dramatic** (`backrooms`, `countdown`, `spy-titles`) | Deep `pad_chord` drones, `brass` stabs on pivots, `rumble` beds | `sting` / `crash` strictly on earned climax, `whoosh` transitions | Dynamic contrast: quiet tension bed → single sharp punctuation |

## Mixing Ratios (Default Starting Point)

* Voice-led films: `S.mix_stems(voice, music, fx, mix_raw, duck_strength=0.48, music_ratio=0.35, sfx_ratio=0.38)` → `loudnorm` to **`-16.0 LUFS`**, **`TP <= -1.5 dBFS`**.
* Bed-only audit (`sfx_mix.wav`): `highpass=f=45,loudnorm=I=-16.0:TP=-1.5:LRA=7,volume=-25.2dB` → **`-43.0 LUFS`**, **`TP <= -22.0 dBFS`**.
