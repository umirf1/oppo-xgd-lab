from pathlib import Path

import pandas as pd

from src.oppo_xgd_lab.ingest.opta_player import parse_opta_player_file


def test_opta_player_parser_preserves_squad_rows_and_marks_participation(tmp_path: Path) -> None:
    path = tmp_path / "players.xlsx"
    pd.DataFrame(
        {
            "Rk": [1, 2, 3],
            "Player Name": ["Starter", "Substitute", "Unused"],
            "Home": ["Arsenal"] * 3,
            "Away": ["Brighton and Hove Albion"] * 3,
            "Games Played": [1, 1, 0],
            "Games Started": [1, 0, 0],
            "Minutes Played": [90, 20, 0],
            "Substitute On": [0, 1, 0],
            "Substitute Off": [0, 0, 0],
            "Goals": [0, 1, 0],
            "Expected Goals": [0.1, 0.4, 0],
            "Expected Goals (ex. Penalties)": [0.1, 0.4, 0],
            "Duel Success": [60, 50, 0],
            "Total Carry Distance": [400, 120, 0],
        }
    ).to_excel(path, index=False)

    result = parse_opta_player_file(path, team_name="Arsenal")
    registry = result.registry.set_index("metric")

    assert len(result.matches) == 3
    assert result.matches["appearance"].tolist() == [True, True, False]
    assert result.matches["started"].tolist() == [True, False, False]
    assert result.matches.loc[0, "away_team"] == "Brighton"
    assert result.quality["unused_squad_rows"] == 1
    assert "rk" not in " ".join(result.matches.columns).casefold()
    assert registry.loc["duel_success_rate", "metric_type"] == "success_rate"
    assert registry.loc["total_carry_distance_volume", "metric_type"] == "volume"

