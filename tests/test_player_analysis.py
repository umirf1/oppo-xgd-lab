import pandas as pd
import pytest

from src.oppo_xgd_lab.analysis.player import (
    apply_value_lens,
    calculate_player_correlations,
    filter_player_rows,
    join_player_rows_to_team_npxgd,
)


def _player_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "provider": ["opta"] * 5,
            "match_id": ["m1", "m2", "m3", "m4", "m5"],
            "player_name": ["Player A"] * 5,
            "minutes_played": [90, 45, 60, 90, 0],
            "appearance": [True, True, True, True, False],
            "started": [True, False, True, True, False],
            "venue": ["home", "away", "home", "away", "home"],
            "actions_volume": [1.0, 1.0, 2.0, 4.0, 0.0],
            "action_success_rate": [50.0, 60.0, 70.0, 80.0, 0.0],
        }
    )


def _registry() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "metric": "actions_volume",
                "metric_type": "volume",
                "metric_category": "tactical_indicator",
                "definition": "Action count.",
                "definition_url": "",
                "inverse_semantics": False,
            },
            {
                "metric": "action_success_rate",
                "metric_type": "success_rate",
                "metric_category": "tactical_indicator",
                "definition": "Action success percentage.",
                "definition_url": "",
                "inverse_semantics": False,
            },
        ]
    )


def test_player_join_excludes_unused_and_per90_only_scales_counts() -> None:
    players = _player_rows()
    team = pd.DataFrame(
        {"provider": ["opta"] * 5, "match_id": ["m1", "m2", "m3", "m4", "m5"], "npxgd": [-1, 0, 0.5, 1, -0.5]}
    )
    positions = pd.DataFrame({"player_name": ["Player A"], "position_group": ["Midfielder"]})

    joined = join_player_rows_to_team_npxgd(players, team)
    filtered = filter_player_rows(joined, positions, min_match_minutes=1)
    per90 = apply_value_lens(filtered, _registry(), lens="Per 90")

    assert len(filtered) == 4
    assert per90.loc[per90["match_id"] == "m2", "actions_volume"].iloc[0] == pytest.approx(2.0)
    assert per90.loc[per90["match_id"] == "m2", "action_success_rate"].iloc[0] == 60


def test_player_correlations_use_that_players_matches() -> None:
    players = _player_rows()
    team = pd.DataFrame(
        {"provider": ["opta"] * 5, "match_id": ["m1", "m2", "m3", "m4", "m5"], "npxgd": [-1, 0, 0.5, 1, -0.5]}
    )
    positions = pd.DataFrame({"player_name": ["Player A"], "position_group": ["Midfielder"]})
    joined = join_player_rows_to_team_npxgd(players, team)
    filtered = filter_player_rows(joined, positions, min_match_minutes=1)

    result = calculate_player_correlations(
        filtered,
        _registry(),
        ["Player A"],
        lens="Raw per appearance",
        min_matches=3,
        min_total_minutes=1,
    )

    assert set(result["player_name"]) == {"Player A"}
    assert set(result["n"]) == {4}
    assert "proof of individual impact" in result.iloc[0]["player_interpretation"]
