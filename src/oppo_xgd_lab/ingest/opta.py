"""Parser for match-by-match Opta team exports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..metrics.registry import build_metric_registry, canonical_metric_name
from ..models import ParseResult
from .common import canonical_club, deduplicate_columns, fixture_id, read_tabular

REQUIRED_COLUMNS = {
    "Team Name",
    "Home",
    "Away",
    "Expected Goals",
    "Expected Goals Against",
    "Expected Goals (ex. Penalties)",
    "Expected Goals No Penalty Conceded",
}

EXCLUDED_COLUMNS = {"Rk", "Team Name", "Home", "Away", "Games Played"}

EXPLICIT_MAPPINGS = {
    "Goals": "goals_for",
    "Goals Conceded": "goals_against",
    "Expected Goals": "xg_for",
    "Expected Goals Against": "xg_against",
    "Expected Goals (ex. Penalties)": "npxg_for",
    "Expected Goals No Penalty Conceded": "npxg_against",
}


def parse_opta_team_file(path: Path, *, team_name: str) -> ParseResult:
    """Parse an Opta team export using exact provider non-penalty xG fields."""
    raw = read_tabular(path)
    missing = REQUIRED_COLUMNS - set(raw.columns)
    if missing:
        raise ValueError(f"Missing required Opta team columns: {sorted(missing)}")
    target = canonical_club(team_name)
    raw["Team Name"] = raw["Team Name"].map(canonical_club)
    frame = raw.loc[raw["Team Name"] == target].copy()
    if frame.empty:
        raise ValueError(f"Team '{team_name}' was not found in the Opta team export.")

    metric_sources = [column for column in frame.columns if column not in EXCLUDED_COLUMNS]
    metric_names = deduplicate_columns(
        [EXPLICIT_MAPPINGS.get(column, canonical_metric_name(column)) for column in metric_sources]
    )
    source_names = dict(zip(metric_names, metric_sources, strict=True))
    metrics = frame[metric_sources].copy()
    metrics.columns = metric_names
    metrics = metrics.apply(pd.to_numeric, errors="coerce")

    identity = pd.DataFrame(
        {
            "provider": "opta",
            "match_date": pd.NaT,
            "match_name": frame["Home"].astype(str) + " - " + frame["Away"].astype(str),
            "competition": "",
            "team_name": target,
            "home_team": frame["Home"].map(canonical_club),
            "away_team": frame["Away"].map(canonical_club),
            "source_file": path.name,
            "npxg_method": "exact_provider_non_penalty_fields",
        },
        index=frame.index,
    )
    identity["opponent_name"] = identity.apply(
        lambda row: row["away_team"] if row["home_team"] == target else row["home_team"], axis=1
    )
    identity["venue"] = identity["home_team"].map(lambda value: "home" if value == target else "away")
    identity["match_id"] = identity.apply(
        lambda row: fixture_id(row["home_team"], row["away_team"]), axis=1
    )
    matches = pd.concat([identity.reset_index(drop=True), metrics.reset_index(drop=True)], axis=1)
    matches["xgd"] = matches["xg_for"] - matches["xg_against"]
    matches["npxgd"] = matches["npxg_for"] - matches["npxg_against"]
    source_names.update({"xgd": "xG difference", "npxgd": "Non-penalty xG difference"})

    duplicate_fixtures = int(matches["match_id"].duplicated().sum())
    if duplicate_fixtures:
        raise ValueError(f"Opta export contains {duplicate_fixtures} duplicate fixture rows.")
    quality = {
        "matches": len(matches),
        "duplicate_fixtures": duplicate_fixtures,
        "npxg_method": "exact Opta non-penalty xG fields",
        "excluded_identifier_columns": sorted(EXCLUDED_COLUMNS & set(raw.columns)),
        "constant_numeric_metrics": int(
            sum(matches[column].nunique(dropna=True) <= 1 for column in metrics.columns)
        ),
    }
    return ParseResult(
        provider="opta",
        data_level="team",
        matches=matches,
        registry=build_metric_registry(matches, "opta", source_names),
        quality=quality,
    )
