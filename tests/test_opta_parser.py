from pathlib import Path

import pandas as pd
import pytest

from src.oppo_xgd_lab.ingest.opta import parse_opta_team_file


def test_opta_uses_exact_non_penalty_fields_and_excludes_rank(tmp_path: Path) -> None:
    path = tmp_path / "opta.xlsx"
    pd.DataFrame(
        {
            "Rk": [1, 2],
            "Team Name": ["Arsenal", "Arsenal"],
            "Home": ["Arsenal", "Brighton and Hove Albion"],
            "Away": ["Alpha", "Arsenal"],
            "Games Played": [1, 1],
            "Goals": [2, 1],
            "Goals Conceded": [1, 0],
            "Expected Goals": [2.1, 1.2],
            "Expected Goals Against": [0.9, 0.7],
            "Expected Goals (ex. Penalties)": [1.34, 1.2],
            "Expected Goals No Penalty Conceded": [0.9, 0.7],
            "Total Take-Ons": [20, 12],
            "Successful Take-Ons": [10, 7],
            "Take-on Success Rate": [50.0, 58.33],
        }
    ).to_excel(path, index=False)

    result = parse_opta_team_file(path, team_name="Arsenal")

    assert result.matches.loc[0, "npxgd"] == pytest.approx(0.44)
    assert "rk" not in " ".join(result.matches.columns).casefold()
    assert result.matches.loc[1, "home_team"] == "Brighton"
    assert result.quality["npxg_method"] == "exact Opta non-penalty xG fields"
