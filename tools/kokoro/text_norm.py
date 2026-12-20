"""Compatibility alias; canonical spoken-text normalizer lives in tools/text_norm.py."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.text_norm import *  # noqa: F401, F403, E402
