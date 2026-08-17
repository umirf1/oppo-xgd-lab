"""Conservative provider and data-level detection."""

from __future__ import annotations

from pathlib import Path

from .common import read_tabular


def detect_provider(path: Path) -> tuple[str, str, str]:
    """Return provider, data level and a human-readable confidence note."""
    frame = read_tabular(path, header=0)
    columns = {str(column).strip() for column in frame.columns}
    if {"Team", "Match", "xG", "Shots / on target"}.issubset(columns):
        return "wyscout", "team", "High confidence: Wyscout paired team/opponent structure detected."
    if {"Team Name", "Home", "Away", "Expected Goals"}.issubset(columns):
        return "opta", "team", "High confidence: Opta match-by-match team export detected."
    if {"Player Name", "Home", "Away", "Minutes Played"}.issubset(columns):
        return "opta", "player", "High confidence: Opta player-match export detected."
    return "unknown", "unknown", "The provider could not be identified safely from the headers."
