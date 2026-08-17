import pandas as pd
import pytest

from src.oppo_xgd_lab.analysis.comparison import (
    build_team_relationship_comparison,
    build_team_style_comparison,
)


def _registry() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "metric": ["passes_volume", "pass_success_rate"],
            "metric_type": ["volume", "success_rate"],
            "metric_category": ["build_up_distribution", "build_up_distribution"],
            "definition": ["Pass count.", "Pass completion percentage."],
        }
    )


def test_team_style_comparison_keeps_raw_values_and_pair_index() -> None:
    first = pd.DataFrame({"passes_volume": [400, 500], "pass_success_rate": [80, 90]})
    second = pd.DataFrame({"passes_volume": [300, 400], "pass_success_rate": [70, 80]})

    result = build_team_style_comparison(
        first, _registry(), second, _registry(), team_a="Arsenal", team_b="PSG"
    ).set_index("metric")

    assert result.loc["passes_volume", "team_a_mean"] == 450
    assert result.loc["passes_volume", "team_a_index"] == 100
    assert result.loc["passes_volume", "team_b_index"] < 100


def test_team_relationship_comparison_aligns_common_metrics() -> None:
    first = pd.DataFrame(
        {
            "metric": ["passes_volume"],
            "metric_type": ["volume"],
            "metric_category": ["build_up_distribution"],
            "pearson_corr": [0.4],
            "spearman_corr": [0.3],
            "n": [30],
            "confidence": ["high"],
            "mean_value": [450],
        }
    )
    second = first.assign(pearson_corr=-0.2, spearman_corr=-0.1, mean_value=390)

    result = build_team_relationship_comparison(
        first, second, team_a="Arsenal", team_b="PSG"
    )

    assert result.loc[0, "relationship_gap"] == pytest.approx(0.6)
    assert result.loc[0, "team_a_pearson"] == 0.4
    assert result.loc[0, "team_b_pearson"] == -0.2
