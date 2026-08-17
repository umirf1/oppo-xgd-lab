"""Parser for paired-row Wyscout team-stat exports."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from ..metrics.registry import build_metric_registry
from ..models import ParseResult
from .common import canonical_club, deduplicate_columns, fixture_id, read_tabular, snake_case

GROUPED_COLUMNS: dict[str, list[str]] = {
    "Shots / on target": ["shots_volume", "shots_on_target_volume", "shots_on_target_rate"],
    "Passes / accurate": ["passes_volume", "passes_accurate_volume", "pass_accuracy_rate"],
    "Losses / Low / Medium / High": [
        "losses_volume",
        "losses_low_volume",
        "losses_medium_volume",
        "losses_high_volume",
    ],
    "Recoveries / Low / Medium / High": [
        "recoveries_volume",
        "recoveries_low_volume",
        "recoveries_medium_volume",
        "recoveries_high_volume",
    ],
    "Duels / won": ["duels_volume", "duels_won_volume", "duels_success_rate"],
    "Shots from outside penalty area / on target": [
        "outside_box_shots_volume",
        "outside_box_shots_on_target_volume",
        "outside_box_shots_on_target_rate",
    ],
    "Positional attacks / with shots": [
        "positional_attacks_volume",
        "positional_attacks_with_shots_volume",
        "positional_attacks_with_shots_rate",
    ],
    "Counterattacks / with shots": [
        "counterattacks_volume",
        "counterattacks_with_shots_volume",
        "counterattacks_with_shots_rate",
    ],
    "Set pieces / with shots": [
        "set_pieces_volume",
        "set_pieces_with_shots_volume",
        "set_pieces_with_shots_rate",
    ],
    "Corners / with shots": [
        "corners_volume",
        "corners_with_shots_volume",
        "corners_with_shots_rate",
    ],
    "Free kicks / with shots": [
        "free_kicks_volume",
        "free_kicks_with_shots_volume",
        "free_kicks_with_shots_rate",
    ],
    "Penalties / converted": [
        "penalties_attempted_volume",
        "penalties_converted_volume",
        "penalty_conversion_rate",
    ],
    "Crosses / accurate": ["crosses_volume", "crosses_accurate_volume", "cross_accuracy_rate"],
    "Penalty area entries (runs / crosses)": [
        "penalty_area_entries_volume",
        "penalty_area_entries_runs_volume",
        "penalty_area_entries_crosses_volume",
    ],
    "Offensive duels / won": [
        "offensive_duels_volume",
        "offensive_duels_won_volume",
        "offensive_duels_success_rate",
    ],
    "Shots against / on target": [
        "shots_against_volume",
        "shots_on_target_against_volume",
        "shots_on_target_against_rate",
    ],
    "Defensive duels / won": [
        "defensive_duels_volume",
        "defensive_duels_won_volume",
        "defensive_duels_success_rate",
    ],
    "Aerial duels / won": [
        "aerial_duels_volume",
        "aerial_duels_won_volume",
        "aerial_duels_success_rate",
    ],
    "Sliding tackles / successful": [
        "sliding_tackles_volume",
        "sliding_tackles_successful_volume",
        "sliding_tackle_success_rate",
    ],
    "Forward passes / accurate": [
        "forward_passes_volume",
        "forward_passes_accurate_volume",
        "forward_pass_accuracy_rate",
    ],
    "Back passes / accurate": [
        "back_passes_volume",
        "back_passes_accurate_volume",
        "back_pass_accuracy_rate",
    ],
    "Lateral passes / accurate": [
        "lateral_passes_volume",
        "lateral_passes_accurate_volume",
        "lateral_pass_accuracy_rate",
    ],
    "Long passes / accurate": [
        "long_passes_volume",
        "long_passes_accurate_volume",
        "long_pass_success_rate",
    ],
    "Passes to final third / accurate": [
        "final_third_passes_volume",
        "final_third_passes_accurate_volume",
        "final_third_pass_accuracy_rate",
    ],
    "Progressive passes / accurate": [
        "progressive_passes_volume",
        "progressive_passes_accurate_volume",
        "progressive_pass_accuracy_rate",
    ],
    "Smart passes / accurate": [
        "smart_passes_volume",
        "smart_passes_accurate_volume",
        "smart_pass_accuracy_rate",
    ],
    "Throw ins / accurate": [
        "throw_ins_volume",
        "throw_ins_accurate_volume",
        "throw_in_accuracy_rate",
    ],
}

SINGLE_COLUMNS = {
    "Date": "match_date",
    "Match": "match_name",
    "Competition": "competition",
    "Duration": "match_duration",
    "Team": "team_name",
    "Scheme": "formation",
    "Goals": "goals_for",
    "xG": "xg_for",
    "Possession, %": "possession_share",
    "Deep completed crosses": "deep_completed_crosses_volume",
    "Deep completed passes": "deep_completed_passes_volume",
    "Touches in penalty area": "touches_in_penalty_area_volume",
    "Offsides": "offsides_volume",
    "Conceded goals": "goals_against",
    "Interceptions": "interceptions_volume",
    "Clearances": "clearances_volume",
    "Fouls": "fouls_volume",
    "Yellow cards": "yellow_cards_volume",
    "Red cards": "red_cards_volume",
    "Goal kicks": "goal_kicks_volume",
    "Match tempo": "match_tempo",
    "Average passes per possession": "average_passes_per_possession",
    "Long pass %": "long_pass_share",
    "Average shot distance": "average_shot_distance",
    "Average pass length": "average_pass_length",
    "PPDA": "ppda",
}


def _expanded_headers(raw_headers: list[object]) -> tuple[list[str], dict[str, str]]:
    columns: list[str] = [""] * len(raw_headers)
    source_names: dict[str, str] = {}
    index = 0
    while index < len(raw_headers):
        source = "" if pd.isna(raw_headers[index]) else str(raw_headers[index]).strip()
        if source in GROUPED_COLUMNS:
            names = GROUPED_COLUMNS[source]
            if index + len(names) > len(raw_headers):
                raise ValueError(f"Grouped metric is truncated: {source}")
            for offset, name in enumerate(names):
                columns[index + offset] = name
                source_names[name] = source
            index += len(names)
            continue
        if source:
            name = SINGLE_COLUMNS.get(source, snake_case(source))
            columns[index] = name
            source_names[name] = source
        else:
            columns[index] = f"unmapped_column_{index + 1}"
        index += 1
    return deduplicate_columns(columns), source_names


def _parse_fixture_name(match_name: str) -> tuple[str, str]:
    try:
        home, away_score = match_name.split(" - ", 1)
    except ValueError as exc:
        raise ValueError(f"Cannot parse home and away teams from match: {match_name}") from exc
    away = re.sub(r"\s+\d+:\d+$", "", away_score).strip()
    return canonical_club(home), canonical_club(away)


def _validate_grouped_metrics(frame: pd.DataFrame) -> dict[str, int]:
    successful_over_total = 0
    rate_mismatches = 0
    for names in GROUPED_COLUMNS.values():
        if len(names) != 3 or not names[1].endswith("_volume") or not names[2].endswith("_rate"):
            continue
        if not set(names).issubset(frame.columns):
            continue
        total, successful, rate = names
        valid = frame[[total, successful, rate]].apply(pd.to_numeric, errors="coerce")
        successful_over_total += int((valid[successful] > valid[total]).sum())
        expected = np.where(valid[total] > 0, valid[successful] / valid[total] * 100, 0)
        rate_mismatches += int(((valid[rate] - expected).abs() > 0.15).sum())
    return {
        "successful_volume_over_total_rows": successful_over_total,
        "grouped_rate_mismatch_rows": rate_mismatches,
    }


def parse_wyscout_team_file(
    path: Path,
    *,
    team_name: str,
    penalty_xg_value: float = 0.76,
) -> ParseResult:
    """Parse a Wyscout paired-row team export into one row per target-team match."""
    raw = read_tabular(path, sheet_name="TeamStats", header=None)
    columns, source_names = _expanded_headers(raw.iloc[0].tolist())
    frame = raw.iloc[1:].copy()
    frame.columns = columns
    frame = frame.loc[frame["team_name"].notna()].copy()
    frame["team_name"] = frame["team_name"].map(canonical_club)
    target = canonical_club(team_name)
    if target not in set(frame["team_name"]):
        raise ValueError(f"Team '{team_name}' was not found in the Wyscout team rows.")

    for column in frame.columns:
        if column not in {"match_date", "match_name", "competition", "team_name", "formation"}:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["match_date"] = pd.to_datetime(frame["match_date"], errors="coerce")

    records: list[dict[str, object]] = []
    for match_name, fixture_rows in frame.groupby("match_name", sort=False):
        team_rows = fixture_rows.loc[fixture_rows["team_name"] == target]
        opponent_rows = fixture_rows.loc[fixture_rows["team_name"] != target]
        if len(team_rows) != 1 or len(opponent_rows) != 1:
            raise ValueError(
                f"Match '{match_name}' needs exactly one {target} row and one opponent row."
            )
        team_row = team_rows.iloc[0]
        opponent_row = opponent_rows.iloc[0]
        home, away = _parse_fixture_name(str(match_name))
        match_date = team_row["match_date"]
        record: dict[str, object] = {
            "match_id": fixture_id(home, away, team_row["competition"], match_date),
            "provider": "wyscout",
            "match_date": match_date,
            "match_name": match_name,
            "competition": team_row["competition"],
            "team_name": target,
            "opponent_name": opponent_row["team_name"],
            "home_team": home,
            "away_team": away,
            "venue": "home" if home == target else "away",
            "source_file": path.name,
            "npxg_method": f"estimated_penalty_value_{penalty_xg_value:.2f}",
        }
        for column, value in team_row.items():
            if column not in {"match_date", "match_name", "competition", "team_name", "formation"} and not column.startswith("unmapped_"):
                record[column] = value
        record["xg_against"] = opponent_row["xg_for"]
        record["goals_against"] = opponent_row["goals_for"]
        team_penalty_value = team_row.get("penalties_attempted_volume", 0)
        opponent_penalty_value = opponent_row.get("penalties_attempted_volume", 0)
        team_penalties = float(team_penalty_value) if pd.notna(team_penalty_value) else 0.0
        opponent_penalties = float(opponent_penalty_value) if pd.notna(opponent_penalty_value) else 0.0
        record["xgd"] = record["xg_for"] - record["xg_against"]
        record["npxg_for"] = record["xg_for"] - penalty_xg_value * team_penalties
        record["npxg_against"] = record["xg_against"] - penalty_xg_value * opponent_penalties
        record["npxgd"] = record["npxg_for"] - record["npxg_against"]
        opponent_context = {
            "corners_volume": "corners_against_volume",
            "set_pieces_volume": "set_pieces_against_volume",
            "touches_in_penalty_area_volume": "touches_in_penalty_area_against_volume",
            "deep_completed_passes_volume": "deep_completed_passes_against_volume",
            "possession_share": "opponent_possession_share",
        }
        for source_column, target_column in opponent_context.items():
            record[target_column] = opponent_row.get(source_column)
            source_names[target_column] = f"Opponent {source_names.get(source_column, source_column)}"
        records.append(record)

    matches = pd.DataFrame(records).sort_values("match_date").reset_index(drop=True)
    source_names.update(
        {
            "xg_against": "Opponent xG",
            "xgd": "xG difference",
            "npxg_for": "Estimated non-penalty xG for",
            "npxg_against": "Estimated non-penalty xG against",
            "npxgd": "Estimated non-penalty xG difference",
        }
    )
    quality = {
        "matches": len(matches),
        "source_rows_used": len(frame),
        "team_rows": int((frame["team_name"] == target).sum()),
        "opponent_rows": int((frame["team_name"] != target).sum()),
        "npxg_method": f"estimated with penalty xG value {penalty_xg_value:.2f}",
        **_validate_grouped_metrics(frame),
    }
    return ParseResult(
        provider="wyscout",
        data_level="team",
        matches=matches,
        registry=build_metric_registry(matches, "wyscout", source_names),
        quality=quality,
    )
