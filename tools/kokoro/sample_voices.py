"""Generate audition samples for all voices in tools/kokoro/voices-v1.0.bin."""
import subprocess
import wave
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parent
MODEL_PATH = HERE / "kokoro-v1.0.onnx"
VOICES_PATH = HERE / "voices-v1.0.bin"
OUT_DIR = HERE / "samples"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PREFIX_META = {
    "af": ("American English Female", "en-us"),
    "am": ("American English Male", "en-us"),
    "bf": ("British English Female", "en-gb"),
    "bm": ("British English Male", "en-gb"),
    "ef": ("Spanish Female", "es"),
    "em": ("Spanish Male", "es"),
    "ff": ("French Female", "fr-fr"),
    "hf": ("Hindi Female", "hi"),
    "hm": ("Hindi Male", "hi"),
    "if": ("Italian Female", "it"),
    "im": ("Italian Male", "it"),
    "jf": ("Japanese Female", "ja"),
    "jm": ("Japanese Male", "ja"),
    "pf": ("Portuguese Female", "pt-br"),
    "pm": ("Portuguese Male", "pt-br"),
    "zf": ("Mandarin Female", "cmn"),
    "zm": ("Mandarin Male", "cmn"),
}


def write_wav_24k(path: Path, samples: np.ndarray) -> None:
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak > 0:
        samples = samples * (0.84 / peak)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm.tobytes())


def main():
    kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
    voices = sorted(kokoro.get_voices())
    combined = []
    gap = np.zeros(int(0.45 * 24000), dtype=np.float32)
    index_lines = ["# Kokoro ONNX Voice Audition Samples", ""]
    cursor = 0.0

    for v in voices:
        prefix = v.split("_", 1)[0]
        accent_label, lang = PREFIX_META.get(prefix, ("English", "en-us"))
        spoken_name = v.replace("_", " ")
        text = f"Hi, I am {spoken_name}. I speak like this, and my accent is {accent_label} A I."
        try:
            audio, sr = kokoro.create(text, voice=v, speed=1.0, lang=lang)
        except Exception:
            audio, sr = kokoro.create(text, voice=v, speed=1.0, lang="en-us")
            lang = "en-us (fallback)"

        audio = audio.astype(np.float32)
        dur = len(audio) / sr
        clip_path = OUT_DIR / f"{v}.wav"
        write_wav_24k(clip_path, audio)

        combined.append(audio)
        combined.append(gap)
        index_lines.append(f"- `{v}` ({accent_label}, `{lang}`): `{cursor:06.2f}s -> {cursor + dur:06.2f}s` -> [`{v}.wav`]({v}.wav)")
        cursor += dur + 0.45

    tmp_24k = OUT_DIR / "_all_24k.wav"
    write_wav_24k(tmp_24k, np.concatenate(combined))
    all_wav = OUT_DIR / "all_voices_audition.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(tmp_24k), "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(all_wav)],
        check=True,
    )
    tmp_24k.unlink()

    (OUT_DIR / "README.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    print(f"Generated {len(voices)} individual samples + {all_wav.name} ({cursor:.2f}s total)")


if __name__ == "__main__":
    main()
