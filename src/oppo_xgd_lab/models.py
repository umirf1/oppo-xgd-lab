"""Shared typed models."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class Project:
    slug: str
    team_name: str
    season: str
    competition: str
    path: Path


@dataclass
class ParseResult:
    provider: str
    data_level: str
    matches: pd.DataFrame
    registry: pd.DataFrame
    quality: dict[str, object]
