"""Generate Chatterbox narration on CUDA, then align the final WAV on CPU."""

import argparse
import gc
import json
import math
from pathlib import Path
import re
import sys
import tempfile

import numpy as np
import soundfile as sf

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from text_norm import normalize_for_tts  # noqa: E402
from voice_mastering import SAMPLE_RATE, write_delivery_wav  # noqa: E402

PAUSE = re.compile(r"\[PAUSE\s+(\d+(?:\.\d+)?)\s*s\]", re.IGNORECASE)
BASE_REPO_ID = "ResembleAI/chatterbox"
BASE_MODEL_FILES = ("ve.safetensors", "t3_cfg.safetensors", "s3gen.safetensors", "tokenizer.json", "conds.pt")
TURBO_REPO_ID = "ResembleAI/chatterbox-turbo"
TURBO_ALLOW_PATTERNS = ("*.safetensors", "*.json", "*.txt", "*.pt", "*.model")


def input_cues(text, lines_file):
    if lines_file is not None:
        source = lines_file.read_text(encoding="utf-8-sig")
        if lines_file.suffix.lower() == ".json":
            data = json.loads(source)
            if isinstance(data, dict):
                data = data.get("narration", {}).get("cues") or data.get("cues") or []
            return data
        text = source
    return [{"text": line, "pause_after": 0.0} for line in text.splitlines() if line.strip()]


def segments(cues):
    result = []
    for idx, cue in enumerate(cues):
        cue_id = str(cue.get("id", f"C{idx + 1:02d}"))
        parts = PAUSE.split(cue["text"])
        spoken = [j for j in range(0, len(parts), 2) if parts[j].strip()]
        seg_count = len(spoken)
        ids = {j: (cue_id if seg_count == 1 else f"{cue_id}.{i + 1}", i + 1) for i, j in enumerate(spoken)}
        for j, part in enumerate(parts):
            if j % 2:
                result.append((None, float(part), cue_id, None, None))
            elif j in ids:
                seg_id, seg_idx = ids[j]
                result.append((seg_id, part.strip(), cue_id, seg_idx, seg_count))
        default = 0.35 if idx < len(cues) - 1 else 0.0
        pause = float(cue.get("pause_after", cue.get("pause_after_s", default)))
        if not math.isfinite(pause) or pause < 0:
            raise ValueError(f"{cue_id} needs a finite, nonnegative pause.")
        if pause and not (len(parts) > 1 and not parts[-1].strip()):
            result.append((None, pause, cue_id, None, None))
    if not any(cue_id is not None for cue_id, _, _, _, _ in result):
        raise ValueError("Provide at least one spoken line.")
    return result


def build_parent_cues(timings: list[dict]) -> list[dict]:
    """Group split pause segments back to each authored parent cue ID."""
    grouped: list[dict] = []
    by_parent: dict[str, dict] = {}
    for seg in timings:
        parent_id = str(seg.get("parent_id") or seg["id"])
        entry = by_parent.get(parent_id)
        if entry is None:
            entry = {
                "id": parent_id,
                "start_s": seg["start_s"],
                "end_s": seg["end_s"],
                "dur_s": seg["dur_s"],
                "segment_ids": [seg["id"]],
            }
            by_parent[parent_id] = entry
            grouped.append(entry)
        else:
            entry["start_s"] = min(entry["start_s"], seg["start_s"])
            entry["end_s"] = max(entry["end_s"], seg["end_s"])
            entry["dur_s"] = round(entry["end_s"] - entry["start_s"], 3)
            entry["segment_ids"].append(seg["id"])
    return grouped


def normalize_line(samples: np.ndarray, rate: int) -> np.ndarray:
    peak = float(np.max(np.abs(samples), initial=0))
    if not math.isfinite(peak) or peak <= 1e-6:
        raise RuntimeError("Chatterbox returned an empty or invalid spoken line.")
    active = np.flatnonzero(np.abs(samples) >= peak * 0.012)
    lo = max(0, int(active[0]) - round(0.03 * rate))
    hi = min(len(samples), int(active[-1]) + 1 + round(0.05 * rate))
    line = samples[lo:hi] * np.clip(0.76 / peak, 0.75, 1.8)
    fade = min(len(line) // 4, round(0.006 * rate))
    if fade:
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        line[:fade] *= ramp
        line[-fade:] *= ramp[::-1]
    return np.clip(line, -0.94, 0.94)


def _load_chatterbox_model(variant: str):
    import huggingface_hub

    if variant == "base":
        from chatterbox.tts import ChatterboxTTS as Model

        try:
            local_paths = [
                Path(huggingface_hub.hf_hub_download(BASE_REPO_ID, fn, local_files_only=True))
                for fn in BASE_MODEL_FILES
            ]
            return Model.from_local(local_paths[-1].parent, device="cuda")
        except Exception:
            return Model.from_pretrained(device="cuda")

    from chatterbox.tts_turbo import ChatterboxTurboTTS as Model

    try:
        ckpt_dir = huggingface_hub.snapshot_download(
            TURBO_REPO_ID, allow_patterns=list(TURBO_ALLOW_PATTERNS), local_files_only=True
        )
        return Model.from_local(ckpt_dir, device="cuda")
    except Exception:
        return Model.from_pretrained(device="cuda")


def synthesize(args, entries, source):
    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("Chatterbox requires CUDA. Check PyTorch in .venv-chatterbox.")

    model = None
    try:
        model = _load_chatterbox_model(args.variant)
        rate = model.sr
        cursor = round(args.lead_s * rate)
        pieces = [np.zeros(cursor, dtype=np.float32)]
        timings = []
        options = {}
        if args.ref_wav is not None:
            options["audio_prompt_path"] = str(args.ref_wav.resolve())
        if args.variant == "base":
            options.update(exaggeration=args.exaggeration, cfg_weight=args.cfg_weight)
        with torch.inference_mode():
            for cue_id, value, parent_id, seg_idx, seg_count in entries:
                if cue_id is None:
                    count = round(value * rate)
                    pieces.append(np.zeros(count, dtype=np.float32))
                    cursor += count
                    continue
                spoken_text = normalize_for_tts(value) or value
                audio = model.generate(spoken_text, **options)
                gpu_line = audio.detach().to(device="cpu", dtype=torch.float32)
                del audio
                line = normalize_line(gpu_line.numpy().reshape(-1), rate)
                del gpu_line
                torch.cuda.empty_cache()
                start = cursor / rate
                cursor += len(line)
                timing_entry = {
                    "id": cue_id,
                    "parent_id": parent_id,
                    "text": value,
                    "start_s": round(start, 3),
                    "end_s": round(cursor / rate, 3),
                    "dur_s": round(len(line) / rate, 3),
                }
                if seg_count and seg_count > 1:
                    timing_entry["segment_index"] = seg_idx
                    timing_entry["segment_count"] = seg_count
                timings.append(timing_entry)
                pieces.append(line)
        sf.write(source, np.concatenate(pieces), rate, subtype="PCM_16")
        return timings
    except (torch.cuda.OutOfMemoryError, RuntimeError) as exc:
        if isinstance(exc, torch.cuda.OutOfMemoryError) or "out of memory" in str(exc).lower():
            raise RuntimeError(
                "CUDA ran out of memory. For base, try --variant turbo with a reference WAV. "
                "CUDA cache is cleared between spoken lines."
            ) from None
        raise
    finally:
        del model
        gc.collect()
        torch.cuda.empty_cache()


def align(path):
    from faster_whisper import WhisperModel

    try:
        recognizer = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    except Exception:
        recognizer = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
    transcript, _ = recognizer.transcribe(
        str(path), word_timestamps=True, language="en", beam_size=1, condition_on_previous_text=False,
    )
    words = []
    duration = sf.info(path).duration
    previous_end = 0.0
    for segment in transcript:
        for word in segment.words or ():
            token = word.word.strip()
            start = round(max(previous_end, word.start), 3)
            end = round(min(duration, word.end), 3)
            if token and math.isfinite(start) and math.isfinite(end) and end > start:
                words.append({"w": token, "s": start, "e": end})
                previous_end = end
    if not words:
        raise RuntimeError("Whisper returned no usable word timestamps.")
    return words


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--text")
    inputs.add_argument("--lines-file", type=Path, help="UTF-8 text or a MotionLab cues/plan JSON file")
    parser.add_argument("--out-wav", required=True, type=Path)
    parser.add_argument("--out-words", required=True, type=Path)
    parser.add_argument("--out-timings", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--lead-s", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--variant", choices=("base", "turbo"), default="base")
    parser.add_argument("--ref-wav", type=Path)
    parser.add_argument("--exaggeration", type=float, default=0.65)
    parser.add_argument("--cfg-weight", type=float, default=0.35)
    parser.add_argument("--broadcast-eq", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--overwrite", action="store_true", help="Allow overwriting existing output narration files")
    args = parser.parse_args()
    if args.variant == "turbo" and args.ref_wav is None:
        parser.error("--variant turbo requires --ref-wav with a clean 5-10 second WAV.")
    if args.ref_wav is not None:
        if not args.ref_wav.is_file():
            parser.error(f"--ref-wav file not found: {args.ref_wav}")
        try:
            ref = sf.info(args.ref_wav)
        except Exception as exc:
            parser.error(f"Could not read --ref-wav ({args.ref_wav}): {exc}")
        if ref.format != "WAV" or not 5 <= ref.duration <= 10:
            parser.error("--ref-wav must be a 5-10 second WAV.")
    if not math.isfinite(args.lead_s) or args.lead_s < 0:
        parser.error("--lead-s must be finite and nonnegative.")
    if not math.isfinite(args.exaggeration) or not math.isfinite(args.cfg_weight):
        parser.error("--exaggeration and --cfg-weight must be finite.")
    if not args.overwrite:
        existing = [p for p in (args.out_wav, args.out_words, args.out_timings) if p is not None and p.exists()]
        if existing:
            raise FileExistsError(
                "Existing narration outputs found ("
                + ", ".join(p.name for p in existing)
                + "); pass --overwrite to replace approved narration."
            )
    entries = segments(input_cues(args.text, args.lines_file))

    args.out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".chatterbox-", dir=args.out_wav.parent) as scratch:
        source = Path(scratch) / "raw.wav"
        final = Path(scratch) / "mastered.wav"
        timings = synthesize(args, entries, source)
        write_delivery_wav(source, final, broadcast_eq=args.broadcast_eq)
        # synthesize() has deleted the model and cleared CUDA before Whisper loads.
        words = align(final)
        duration = sf.info(final).duration
        final.replace(args.out_wav)
        args.out_words.parent.mkdir(parents=True, exist_ok=True)
        args.out_words.write_text(json.dumps(words, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.out_timings is not None:
            args.out_timings.parent.mkdir(parents=True, exist_ok=True)
            args.out_timings.write_text(json.dumps({
                "voice": args.variant, "provider": "chatterbox", "lang": "en",
                "sample_rate": SAMPLE_RATE, "total_duration_s": round(duration, 3),
                "cues": timings,
                "parent_cues": build_parent_cues(timings),
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {args.out_wav} and {args.out_words} ({len(words)} words)")


if __name__ == "__main__":
    main()
