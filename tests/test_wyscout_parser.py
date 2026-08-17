from pathlib import Path

import pandas as pd
import pytest

from src.oppo_xgd_lab.ingest.wyscout import parse_wyscout_team_file


def _write_wyscout_fixture(path: Path) -> None:
    rows = [
        [
            "Date",
            "Match",
            "Competition",
            "Duration",
            "Team",
            "Scheme",
            "Goals",
            "xG",
            "Shots / on target",
            "",
            "",
            "Penalties / converted",
            "",
            "",
            "Defensive duels / won",
            "",
            "",
            "PPDA",
        ],
        ["Arsenal", None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None],
        ["Opponents", None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None],
        ["2026-01-01", "Arsenal - Alpha 2:1", "League", 98, "Arsenal", "4-3-3", 2, 2.0, 12, 5, 41.67, 1, 1, 100, 20, 12, 60, 8.0],
        ["2026-01-01", "Arsenal - Alpha 2:1", "League", 98, "Alpha", "4-4-2", 1, 1.0, 8, 2, 25, 0, 0, 0, 30, 14, 46.67, 12.0],
        ["2026-01-08", "Beta - Arsenal 0:1", "League", 96, "Arsenal", "4-3-3", 1, 1.4, 10, 4, 40, 0, 0, 0, 18, 9, 50, 7.0],
        ["2026-01-08", "Beta - Arsenal 0:1", "League", 96, "Beta", "4-2-3-1", 0, 0.5, 5, 1, 20, 0, 0, 0, 25, 10, 40, 14.0],
    ]
    pd.DataFrame(rows).to_excel(path, sheet_name="TeamStats", header=False, index=False)


def test_wyscout_grouped_metrics_and_opponent_pairing(tmp_path: Path) -> None:
    path = tmp_path / "wyscout.xlsx"
    _write_wyscout_fixture(path)

    result = parse_wyscout_team_file(path, team_name="Arsenal", penalty_xg_value=0.76)

    assert len(result.matches) == 2
    first = result.matches.iloc[0]
    assert first["xg_against"] == pytest.approx(1.0)
    assert first["npxg_for"] == pytest.approx(1.24)
    assert first["npxgd"] == pytest.approx(0.24)
    assert first["defensive_duels_volume"] == 20
    assert first["defensive_duels_won_volume"] == 12
    assert first["defensive_duels_success_rate"] == 60
    assert result.quality["team_rows"] == 2
    assert result.quality["opponent_rows"] == 2


def test_wyscout_registry_separates_volume_and_rate(tmp_path: Path) -> None:
    path = tmp_path / "wyscout.xlsx"
    _write_wyscout_fixture(path)
    registry = parse_wyscout_team_file(path, team_name="Arsenal").registry.set_index("metric")

    assert registry.loc["defensive_duels_volume", "metric_type"] == "volume"
    assert registry.loc["defensive_duels_won_volume", "metric_type"] == "successful_volume"
    assert registry.loc["defensive_duels_success_rate", "metric_type"] == "success_rate"
    assert registry.loc["ppda", "metric_type"] == "average"
