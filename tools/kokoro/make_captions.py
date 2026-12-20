"""Compatibility wrapper; canonical fallback word aligner lives in tools/make_captions.py."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.make_captions import (  # noqa: F401, E402
    SPOKEN_SYLLABLES,
    align_from_timings,
    align_from_wav,
    main,
    syll,
)

if __name__ == "__main__":
    main()
