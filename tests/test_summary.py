import pandas as pd

from src.oppo_xgd_lab.analysis.summary import CAVEAT, generate_team_summary


def test_summary_always_contains_method_and_caveat() -> None:
    correlations = pd.DataFrame(
        [
            {
                "metric": "recoveries_volume",
                "pearson_corr": 0.45,
                "metric_category": "possession_control",
                "confidence": "high",
            }
        ]
    )
    summary = generate_team_summary(
        "Arsenal", correlations, match_count=38, npxg_method="exact provider fields"
    )

    assert "exact provider fields" in summary
    assert CAVEAT in summary


def test_summary_compares_volume_and_efficiency_when_both_exist() -> None:
    correlations = pd.DataFrame(
        [
            {
                "metric": "defensive_duels_volume",
                "pearson_corr": -0.4,
                "metric_category": "pressing_defending",
                "metric_type": "volume",
                "confidence": "medium",
            },
            {
                "metric": "defensive_duels_success_rate",
                "pearson_corr": 0.3,
                "metric_category": "pressing_defending",
                "metric_type": "success_rate",
                "confidence": "medium",
            },
        ]
    )

    summary = generate_team_summary(
        "Arsenal", correlations, match_count=30, npxg_method="exact"
    )

    assert "Volume versus efficiency" in summary
    assert "how often the action occurs" in summary
