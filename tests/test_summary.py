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
