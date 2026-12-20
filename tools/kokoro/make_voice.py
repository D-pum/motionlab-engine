"""Legacy Kokoro path retained only as a non-Kokoro compatibility shim.

Kokoro ONNX synthesis is retired from MotionLab's active workflow. This wrapper
forwards explicit ``--provider elevenlabs`` or ``--tts-engine chatterbox`` callers
to canonical ``tools/make_voice.py`` and refuses Kokoro synthesis rather than
silently generating Kokoro audio or swapping voices on older episodes.
"""
from __future__ import annotations

import sys
from pathlib import Path

_KOKORO_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _KOKORO_DIR.parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.make_voice import main as _canonical_main, trim_audio  # noqa: F401, E402
from tools.text_norm import normalize_for_tts as tts_text_for  # noqa: F401, E402


def main(argv: list[str] | None = None) -> None:
    raw_args = list(sys.argv[1:] if argv is None else argv)

    # Translate legacy --tts-engine flag into --provider cleanly.
    forwarded: list[str] = []
    tts_engine: str | None = None
    provider: str | None = None
    i = 0
    while i < len(raw_args):
        tok = raw_args[i]
        if tok == "--tts-engine" and i + 1 < len(raw_args):
            tts_engine = raw_args[i + 1]
            i += 2
            continue
        if tok.startswith("--tts-engine="):
            tts_engine = tok.split("=", 1)[1]
            i += 1
            continue
        if tok == "--provider" and i + 1 < len(raw_args):
            provider = raw_args[i + 1]
        elif tok.startswith("--provider="):
            provider = tok.split("=", 1)[1]
        forwarded.append(tok)
        i += 1

    if tts_engine == "chatterbox":
        if provider == "elevenlabs":
            raise SystemExit("Choose either --tts-engine chatterbox or --provider elevenlabs.")
        if provider is None:
            forwarded.extend(["--provider", "chatterbox"])
        _canonical_main(forwarded)
        return

    if provider == "elevenlabs":
        _canonical_main(forwarded)
        return

    raise SystemExit(
        "Kokoro ONNX synthesis is retired from MotionLab's active production workflow. "
        "Use tools/make_voice.py (Chatterbox default) for new narration, or keep "
        "existing approved voice.wav untouched (skip_voice=True)."
    )


if __name__ == "__main__":
    main()
