"""Application paths and analysis defaults."""

from __future__ import annotations

import os
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
PROJECTS_ROOT = Path(os.getenv("OPPO_XGD_PROJECTS_DIR", APP_ROOT / "projects"))
DEFAULT_PENALTY_XG = 0.76
DEFAULT_MIN_SAMPLE = 10
DEFAULT_MAX_MISSING_RATE = 0.35
