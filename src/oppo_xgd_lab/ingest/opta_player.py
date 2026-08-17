"""Parser for match-by-match Opta player exports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..metrics.registry import build_metric_registry, canonical_metric_name
from ..models import ParseResult
from .common import canonical_club, deduplicate_columns, fixture_id, read_tabular

REQUIRED_COLUMNS = {
    "Player Name",
    "Home",
    "Away",
    "Games Played",
    "Games Started",
    "Minutes Played",
}

NON_ANALYTIC_COLUMNS = {
    "Rk",
    "Player Name",
    "Home",
    "Away",
    "Games Played",
    "Games Started",
    "Minutes Played",
    "Substitute On",
    "Substitute Off",
    "Games Won",
    "Games Drawn",
    "Games Drawn Nil-Nil",
    "Games Lost",
    "Home Wins",
    "Away Wins",
}

EXPLICIT_MAPPINGS = {
    "Goals": "goals",
    "Assists": "assists",
    "Expected Goals": "xg",
    "Expected Goals (ex. Penalties)": "npxg",
    "Expected Assists": "xa",
    "Expected Goals Against": "xg_against",
    "Expected Goals Conceded (ex. Penalties)": "npxg_against",
}


def parse_opta_player_file(path: Path, *, team_name: str) -> ParseResult:
    """Parse an Opta player export into squad rows with explicit participation flags."""
    raw = read_tabular(path)
    missing = REQUIRED_COLUMNS - set(raw.columns)
    if missing:
        raise ValueError(f"Missing required Opta player columns: {sorted(missing)}")

    metric_sources = [column for column in raw.columns if column not in NON_ANALYTIC_COLUMNS]
    metric_names = deduplicate_columns(
        [EXPLICIT_MAPPINGS.get(column, canonical_metric_name(column)) for column in metric_sources]
    )
    source_names = dict(zip(metric_names, metric_sources, strict=True))
    metrics = raw[metric_sources].copy()
    metrics.columns = metric_names
    metrics = metrics.apply(pd.to_numeric, errors="coerce")

    target = canonical_club(team_name)
    home = raw["Home"].map(canonical_club)
    away = raw["Away"].map(canonical_club)
    minutes = pd.to_numeric(raw["Minutes Played"], errors="coerce").fillna(0)
    games_played = pd.to_numeric(raw["Games Played"], errors="coerce").fillna(0)
    games_started = pd.to_numeric(raw["Games Started"], errors="coerce").fillna(0)
    substitute_on_source = (
        raw["Substitute On"] if "Substitute On" in raw else pd.Series(0, index=raw.index)
    )
    substitute_off_source = (
        raw["Substitute Off"] if "Substitute Off" in raw else pd.Series(0, index=raw.index)
    )
    substitute_on = pd.to_numeric(substitute_on_source, errors="coerce").fillna(0)
    substitute_off = pd.to_numeric(substitute_off_source, errors="coerce").fillna(0)
    identity = pd.DataFrame(
        {
            "provider": "opta",
            "match_date": pd.NaT,
            "match_name": home.astype(str) + " - " + away.astype(str),
            "competition": "",
            "team_name": target,
            "player_name": raw["Player Name"].astype(str).str.strip(),
            "home_team": home,
            "away_team": away,
            "minutes_played": minutes,
            "appearance": (games_played > 0) & (minutes > 0),
            "started": games_started > 0,
            "substitute_on": substitute_on > 0,
            "substitute_off": substitute_off > 0,
            "source_file": path.name,
        }
    )
    identity["opponent_name"] = identity.apply(
        lambda row: row["away_team"] if row["home_team"] == target else row["home_team"], axis=1
    )
    identity["venue"] = identity["home_team"].map(lambda value: "home" if value == target else "away")
    identity["match_id"] = identity.apply(
        lambda row: fixture_id(row["home_team"], row["away_team"]), axis=1
    )
    players = pd.concat([identity, metrics], axis=1)

    duplicates = int(players.duplicated(["match_id", "player_name"]).sum())
    if duplicates:
        raise ValueError(f"Opta player export contains {duplicates} duplicate player-fixture rows.")
    fixture_summary = players.groupby("match_id").agg(
        squad_rows=("player_name", "size"),
        starters=("started", "sum"),
        participants=("appearance", "sum"),
    )
    quality = {
        "squad_rows": len(players),
        "matches": int(players["match_id"].nunique()),
        "players": int(players["player_name"].nunique()),
        "participating_rows": int(players["appearance"].sum()),
        "unused_squad_rows": int((~players["appearance"]).sum()),
        "duplicate_player_fixtures": duplicates,
        "squad_rows_per_match": [
            int(fixture_summary["squad_rows"].min()),
            int(fixture_summary["squad_rows"].max()),
        ],
        "starters_per_match": [
            int(fixture_summary["starters"].min()),
            int(fixture_summary["starters"].max()),
        ],
        "participants_per_match": [
            int(fixture_summary["participants"].min()),
            int(fixture_summary["participants"].max()),
        ],
        "position_source": "not supplied; analyst mapping required",
        "excluded_context_columns": sorted(NON_ANALYTIC_COLUMNS & set(raw.columns)),
    }
    return ParseResult(
        provider="opta",
        data_level="player",
        matches=players,
        registry=build_metric_registry(players, "opta", source_names),
        quality=quality,
    )
