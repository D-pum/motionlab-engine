"""Index MotionLab SFX and master a sample-aligned stereo mix with FFmpeg."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "assets" / "sfx"
MANIFEST = LIBRARY / "manifest.json"
CATEGORIES = ("beds", "impacts", "risers", "whooshes", "tactile")
FORMATS = {".wav", ".mp3", ".flac", ".ogg"}
RATE = 48_000


def probe_duration(path: Path) -> float:
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=duration:format=duration", "-of", "json", str(path),
    ])
    probe = json.loads(result)
    if not probe.get("streams"):
        raise ValueError(f"No audio stream in {path}")
    for duration in (probe["streams"][0].get("duration"), probe.get("format", {}).get("duration")):
        if duration not in (None, "N/A"):
            length = float(duration)
            if math.isfinite(length) and length > 0:
                return length
    raise ValueError(f"No usable audio duration in {path}")


def reindex() -> list[dict]:
    entries = []
    for category in CATEGORIES:
        folder = LIBRARY / category
        if folder.is_symlink() or not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*"), key=lambda item: item.as_posix().casefold()):
            if not path.is_file() or path.is_symlink() or path.suffix.lower() not in FORMATS:
                continue
            if not path.resolve().is_relative_to(folder.resolve()):
                continue
            entries.append({
                "id": path.stem,
                "category": category,
                "path": path.relative_to(ROOT).as_posix(),
                "duration_sec": probe_duration(path),
            })
    MANIFEST.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    return entries


def resolve_asset(value: str, entries: list[dict], cue_dir: Path) -> Path:
    matches = [entry for entry in entries if entry["id"] == value]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous SFX ID {value!r}. Use a file path.")
    if matches:
        path = ROOT / matches[0]["path"]
        if path.is_file():
            return path
        raise ValueError(f"Indexed audio is missing: {path}")
    path = Path(value)
    for candidate in (path, cue_dir / path, ROOT / path):
        if candidate.is_file():
            return candidate.resolve()
    raise ValueError(f"Audio ID or path not found: {value!r}")


def decode(path: Path) -> np.ndarray:
    pcm = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
        "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-",
    ])
    if not pcm:
        raise ValueError(f"No audio samples in {path}")
    return np.frombuffer(pcm, dtype="<f4").reshape(-1, 2)


def write_stem(path: Path, stem: np.ndarray) -> None:
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2",
        "-i", "-", "-c:a", "pcm_f32le", str(path),
    ], input=stem.astype("<f4", copy=False).tobytes(), check=True)


def seconds(value, name: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{name} must be finite and nonnegative.")
    return number


def gain(db: float) -> float:
    value = float(db)
    if not math.isfinite(value):
        raise ValueError("Gain must be finite.")
    return 10 ** (value / 20)


def loop_bed(audio: np.ndarray, frames: int) -> np.ndarray:
    bed = np.zeros((frames, 2), dtype=np.float32)
    length = len(audio)
    fade = min(round(RATE * 0.25), length // 2)
    up = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fade)))[:, None]
    first = min(frames, length)
    bed[:first] = audio[:first]
    end = first
    while end < frames:
        start = end - fade
        stop = min(frames, start + length)
        if fade:
            bed[start:end] = bed[start:end] * (1 - up) + audio[:fade] * up
        bed[end:stop] = audio[fade:stop - start]
        end = stop
    return bed


def duck_window(bed: np.ndarray, center: int) -> None:
    radius = round(RATE * 0.1)
    start = max(0, center - radius)
    end = min(len(bed), center + radius + 1)
    if end <= start:
        return
    phase = (np.arange(start, end) - center) / radius
    depth = 0.5 + 0.5 * np.cos(np.pi * phase)
    bed[start:end] *= (10 ** (-14 * depth / 20))[:, None]


def build_stems(cues: dict, voice: Path | None, entries: list[dict], cue_dir: Path):
    audio_cache = {}

    def load(value):
        path = resolve_asset(value, entries, cue_dir)
        if path not in audio_cache:
            audio_cache[path] = decode(path)
        return audio_cache[path]

    bed_audio = load(cues["bed"]) if cues.get("bed") else None
    voice_frames = len(decode(voice)) if voice is not None else 0
    events = []
    for event in cues.get("events", []):
        at = seconds(event["at_sec"], "at_sec")
        pre_lap = seconds(event.get("pre_lap_sec", 0), "pre_lap_sec")
        pan = float(event.get("pan", 0))
        if not -1 <= pan <= 1:
            raise ValueError("pan must be between -1 and 1.")
        audio = load(event["id_or_path"])
        start = round(max(0, at - pre_lap) * RATE)
        angle = (pan + 1) * math.pi / 4
        levels = np.array([math.cos(angle), math.sin(angle)], dtype=np.float32)
        levels *= math.sqrt(2) * gain(event.get("gain_db", 0))
        events.append((start, audio, levels, round(at * RATE), event.get("cutout_bed", False)))

    content = max(voice_frames, max((start + len(audio) for start, audio, *_ in events), default=0))
    if cues.get("duration_sec") is not None:
        content = round(seconds(cues["duration_sec"], "duration_sec") * RATE)
    elif not content and bed_audio is not None:
        content = len(bed_audio)
    frames = content + round(seconds(cues.get("tail_sec", 1.8), "tail_sec") * RATE)
    if frames <= 0:
        raise ValueError("Specify audio or a positive duration.")

    bed = loop_bed(bed_audio, frames) if bed_audio is not None else np.zeros((frames, 2), np.float32)
    bed *= gain(cues.get("bed_gain_db", -14))
    fade = min(frames, round(RATE * 0.6))
    bed[-fade:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade)))[:, None]
    sfx = np.zeros_like(bed)
    for start, audio, levels, center, cutout in events:
        count = min(frames - start, len(audio))
        if count > 0:
            sfx[start:start + count] += audio[:count] * levels
        if cutout:
            duck_window(bed, center)
    return bed, sfx


def master(bed: Path, sfx: Path, voice: Path | None, output: Path, frames: int, target: float,
           music: Path | None = None, music_gain_db: float = -12.0, tail_sec: float = 1.8,
           beats_json: Path | None = None) -> None:
    arguments = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-y", "-i", str(bed), "-i", str(sfx)]
    if voice is not None:
        arguments.extend(["-i", str(voice)])
        blend = (
            f"[2:a:0]aformat=sample_fmts=fltp:sample_rates={RATE}:channel_layouts=stereo,"
            f"apad,atrim=end_sample={frames},asplit=2[v_mix][v_sc];"
            "[0:a][v_sc]sidechaincompress=threshold=0.03:ratio=4:attack=25:release=250[bed_ducked];"
            "[bed_ducked][v_mix][1:a]amix=inputs=3:duration=longest:normalize=0"
        )
    else:
        blend = "[0:a][1:a]amix=inputs=2:duration=longest:normalize=0"
    if music is not None:
        # Music keeps its original time origin; only the delivery window and
        # smooth ending fade are applied. Repeat only when a source is shorter.
        music_index = 3 if voice is not None else 2
        music_duration = probe_duration(music)
        loop = ""
        if music_duration < frames / RATE:
            if beats_json is None:
                raise ValueError("A shorter music source needs --beats-json for a beat-aligned loop.")
            bpm = float(json.loads(beats_json.read_text(encoding="utf-8-sig"))["bpm"])
            if not math.isfinite(bpm) or bpm <= 0:
                raise ValueError("The music beat grid must contain a positive BPM.")
            period = RATE * 60 / bpm
            loop_frames = round(math.floor(music_duration * RATE / period) * period)
            if loop_frames < 2:
                raise ValueError("Music is too short for a complete beat.")
            seam = min(0.008, loop_frames / RATE / 4)
            loop = (
                f"atrim=end_sample={loop_frames},afade=t=in:d={seam},"
                f"afade=t=out:st={loop_frames / RATE - seam}:d={seam},"
                f"aloop=loop=-1:size={loop_frames},"
            )
        arguments.extend(["-i", str(music)])
        fade_start = max(0.0, frames / RATE - tail_sec)
        fade = f",afade=t=out:st={fade_start}:d={tail_sec}" if tail_sec else ""
        music_filter = (
            f"[{music_index}:a]aformat=sample_fmts=fltp:sample_rates={RATE}:channel_layouts=stereo,"
            f"{loop}atrim=end_sample={frames},equalizer=f=2100:width_type=o:width=1.5:g=-3,"
            f"volume={music_gain_db}dB{fade}[music]"
        )
        if voice is not None:
            blend = (
                f"[2:a:0]aformat=sample_fmts=fltp:sample_rates={RATE}:channel_layouts=stereo,"
                f"apad,atrim=end_sample={frames},asplit=3[v_mix][v_sc][m_sc];"
                "[0:a][v_sc]sidechaincompress=threshold=0.03:ratio=4:attack=25:release=250[bed_ducked];"
                + music_filter + ";"
                "[music][m_sc]sidechaincompress=threshold=0.035:ratio=3.5:attack=30:release=300[music_ducked];"
                "[bed_ducked][v_mix][1:a][music_ducked]amix=inputs=4:duration=longest:normalize=0"
            )
        else:
            blend = music_filter + ";[0:a][1:a][music]amix=inputs=3:duration=longest:normalize=0"
    chain = f"{blend},alimiter=limit=0.95:latency=1,loudnorm=I={target}:TP=-1.5:LRA=7"
    analysis = subprocess.run(
        [*arguments, "-filter_complex", chain + ":print_format=json[master]", "-map", "[master]", "-f", "null", "-"],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, check=True,
    )
    report = json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}', analysis.stderr)[-1])
    if math.isfinite(float(report["input_i"])):
        chain += (
            f":measured_I={report['input_i']}:measured_TP={report['input_tp']}"
            f":measured_LRA={report['input_lra']}:measured_thresh={report['input_thresh']}"
            f":offset={report['target_offset']}:linear=true"
        )
    else:
        # Digital silence has no integrated loudness to normalize.
        chain = f"{blend},alimiter=limit=0.95:latency=1"
    chain += f",aresample={RATE},apad,atrim=end_sample={frames}[master]"
    codec = ["-c:a", "pcm_s24le"] if output.suffix.lower() == ".wav" else ["-c:a", "aac", "-b:a", "256k"]
    with tempfile.TemporaryDirectory(prefix=".mix-", dir=output.parent) as temp:
        result = Path(temp) / output.name
        subprocess.run(
            [*arguments, "-loglevel", "error", "-filter_complex", chain, "-map", "[master]", *codec, str(result)],
            check=True,
        )
        result.replace(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reindex", action="store_true")
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--cues-json", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--target-lufs", type=float, default=-16.0)
    parser.add_argument("--music", type=Path)
    parser.add_argument("--music-gain-db", type=float, default=-12.0)
    parser.add_argument("--beats-json", type=Path, help="Required only for a shorter music track that needs looping.")
    args = parser.parse_args()
    if args.reindex or not MANIFEST.is_file():
        entries = reindex()
        print(f"Indexed {len(entries)} files.")
    else:
        entries = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    if args.reindex:
        return
    if args.cues_json is None or args.out is None or args.out.suffix.lower() not in {".m4a", ".wav"}:
        parser.error("Provide --cues-json and --out with a .wav or .m4a extension.")
    if not -70 <= args.target_lufs <= -5:
        parser.error("--target-lufs must be between -70 and -5.")
    output = args.out.resolve()
    bed_path, sfx_path = (output.with_name(name) for name in ("bed_stem.wav", "sfx_stem.wav"))
    if output in (bed_path, sfx_path) or (args.voice and args.voice.resolve() in (output, bed_path, sfx_path)):
        parser.error("Choose a master path distinct from the input voice and generated stems.")
    cues = json.loads(args.cues_json.read_text(encoding="utf-8-sig"))
    bed, sfx = build_stems(cues, args.voice, entries, args.cues_json.resolve().parent)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_stem(bed_path, bed)
    write_stem(sfx_path, sfx)
    master(bed_path, sfx_path, args.voice, output, len(bed), args.target_lufs,
           args.music, args.music_gain_db, seconds(cues.get("tail_sec", 1.8), "tail_sec"), args.beats_json)


if __name__ == "__main__":
    main()
