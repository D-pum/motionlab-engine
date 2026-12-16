"""Shared Stickman-style word-timing generator (words.json) for MotionLab productions.

Aligns words inside each Kokoro cue from voice_timings.json (preferred) or falls
back to FFmpeg silencedetect + syllable-weighted DP when using an external voice.wav.

Usage:
  .venv/Scripts/python.exe tools/kokoro/make_captions.py productions/<slug>
"""
import argparse
import functools
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from text_norm import normalize_for_tts  # noqa: E402

SPOKEN_SYLLABLES = {
    "r-b-i": 3, "rbi": 3, "i-p-o": 3, "ipo": 3, "u-b-s": 3, "ubs": 3,
    "a-p-r": 3, "apr": 3, "n-b-f-c": 4, "nbfc": 4, "c-f-p-b": 4, "cfpb": 4,
    "ai": 2, "eu": 2, "uk": 2, "us": 2, "usa": 3,
}


def _word_syll(clean: str) -> int:
    if not clean:
        return 1
    if clean in SPOKEN_SYLLABLES:
        return SPOKEN_SYLLABLES[clean]
    parts = [p for p in clean.split("-") if p]
    if len(parts) > 1:
        return sum(_word_syll(p) for p in parts)
    if len(clean) == 1 and clean.isalpha():
        return 1
    n = len(re.findall(r"[aeiouy]+", clean))
    if clean.endswith("e") and n > 1 and not clean.endswith("le"):
        n -= 1
    return max(1, n)


def syll(w: str) -> int:
    if any(ch.isdigit() or ch in "$₹£€%:/–" for ch in w):
        spoken = normalize_for_tts(w)
        tokens = [re.sub(r"[^a-z'-]", "", tok.lower()) for tok in spoken.replace(",", " ").split()]
        tokens = [t for t in tokens if t]
        if tokens:
            return sum(_word_syll(t) for t in tokens)
    clean = re.sub(r"[^a-z0-9'-]", "", w.lower())
    return _word_syll(clean)


def align_from_timings(timings_path: Path) -> list[dict]:
    data = json.loads(timings_path.read_text(encoding="utf-8-sig"))
    words = []
    for cue in data.get("cues", []):
        text = cue["text"].replace("—", " ")
        ws = [tok.strip() for tok in text.split() if tok.strip()]
        if not ws:
            continue
        sy = [syll(w) for w in ws]
        total_sy = sum(sy)
        t = float(cue["start_s"])
        dur = float(cue["end_s"]) - t
        for w, s_cnt in zip(ws, sy):
            wd = dur * s_cnt / total_sy
            words.append({"w": w, "s": round(t, 3), "e": round(t + wd, 3)})
            t += wd
    return words


def align_from_wav(voice_path: Path, script: str) -> list[dict]:
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voice_path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip())
    err = subprocess.run(
        ["ffmpeg", "-i", str(voice_path), "-af", "silencedetect=n=-35dB:d=0.22", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    segs, cur = [], 0.0
    for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        if s - cur > 0.08:
            segs.append([cur, s])
        cur = e
    if dur - cur > 0.08:
        segs.append([cur, dur])

    raw = re.findall(r"(?:[^,.;:!?]|(?<=\d),(?=\d))+[,.;:!?\"”']*", script.replace("\n", " "))
    phrases = [p.strip() for p in raw if p.strip()]
    P, S = len(phrases), len(segs)
    syl = [sum(syll(w) for w in p.split()) for p in phrases]
    rate = sum(syl) / max(0.1, sum(e - s for s, e in segs))
    INF = 1e9

    @functools.lru_cache(None)
    def best(i, j):
        if i == P and j == S:
            return (0.0, ())
        if i == P or j == S:
            return (INF, ())
        out = (INF, ())
        for k in range(i + 1, min(P, i + 5) + 1):
            for l in range(j + 1, min(S, j + 4) + 1):
                if k - i > 1 and l - j > 1:
                    continue
                d = segs[l - 1][1] - segs[j][0]
                s_ = sum(syl[i:k]) / rate
                cost = (d - s_) ** 2 / max(d, 0.3)
                cost += sum(0.35 for m in range(i, k - 1) if re.search(r"[.!?][\"”']?$", phrases[m]))
                cost += sum(1.5 * (segs[m + 1][0] - segs[m][1]) for m in range(j, l - 1))
                sub = best(k, l)
                if sub[0] + cost < out[0]:
                    out = (sub[0] + cost, ((i, k, j, l),) + sub[1])
        return out

    _, plan = best(0, 0)
    words = []
    for i, k, j, l in plan:
        a, b = segs[j][0], segs[l - 1][1]
        ws = " ".join(phrases[i:k]).split()
        sy = [syll(w) for w in ws]
        tot = sum(sy)
        t = a
        for w, s_ in zip(ws, sy):
            d = (b - a) * s_ / tot
            words.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)})
            t += d
    return words


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production_dir", type=Path, help="Production directory (e.g. productions/my-short)")
    args = parser.parse_args()
    prod = args.production_dir.resolve()

    timings_path = prod / "voice_timings.json"
    if timings_path.is_file():
        words = align_from_timings(timings_path)
    else:
        plan = json.loads((prod / "production-plan.json").read_text(encoding="utf-8-sig"))
        cues = plan.get("narration", {}).get("cues", [])
        script = " ".join(c["text"] for c in cues)
        words = align_from_wav(prod / "voice.wav", script)

    (prod / "words.json").write_text(json.dumps(words, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Aligned {len(words)} words -> {prod / 'words.json'}")


if __name__ == "__main__":
    main()
