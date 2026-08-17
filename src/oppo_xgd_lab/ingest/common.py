"""Shared import helpers."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd

CLUB_ALIASES = {
    "brighton and hove albion": "Brighton",
    "brighton & hove albion": "Brighton",
    "paris saint-germain": "PSG",
    "paris saint germain": "PSG",
}


def snake_case(value: object) -> str:
    """Convert a provider label to a stable ASCII-style metric name."""
    text = str(value).strip().casefold()
    text = text.replace("%", " pct ").replace("+", " plus ")
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return re.sub(r"_+", "_", text).strip("_")


def canonical_club(value: object) -> str:
    """Normalise known provider naming differences without fuzzy matching."""
    text = str(value).strip()
    return CLUB_ALIASES.get(text.casefold(), text)


def fixture_id(home: object, away: object, competition: object = "", date: object = "") -> str:
    """Create a deterministic fixture id from available export identity."""
    raw = "|".join(
        [canonical_club(home).casefold(), canonical_club(away).casefold(), str(competition), str(date)]
    )
    return hashlib.sha1(raw.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]


def read_tabular(path: Path, *, sheet_name: str | int = 0, header: int | None = 0) -> pd.DataFrame:
    """Read a supported local tabular file."""
    suffix = path.suffix.casefold()
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, sheet_name=sheet_name, header=header)
    if suffix == ".csv":
        return pd.read_csv(path, header=header)
    if suffix == ".json":
        return pd.read_json(path)
    if suffix == ".parquet":
        return pd.read_parquet(path)
    raise ValueError(f"Unsupported file extension: {path.suffix}")


def deduplicate_columns(columns: list[str]) -> list[str]:
    """Make canonical names unique while preserving their source order."""
    counts: dict[str, int] = {}
    output: list[str] = []
    for name in columns:
        counts[name] = counts.get(name, 0) + 1
        output.append(name if counts[name] == 1 else f"{name}_{counts[name]}")
    return output
