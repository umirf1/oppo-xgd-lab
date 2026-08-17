import numpy as np
import pandas as pd

from src.oppo_xgd_lab.analysis.correlation import calculate_correlations
from src.oppo_xgd_lab.metrics.registry import build_metric_registry


def test_correlations_include_direction_values_and_skip_constants() -> None:
    npxgd = np.linspace(-1, 1, 20)
    matches = pd.DataFrame(
        {
            "npxgd": npxgd,
            "xgd": npxgd + 0.1,
            "ppda": 12 - npxgd * 2,
            "recoveries_volume": 50 + npxgd * 8,
            "constant_volume": 1,
        }
    )
    registry = build_metric_registry(matches, "wyscout")

    result = calculate_correlations(matches, registry, team_name="Arsenal", min_sample=10)
    indexed = result.set_index("metric")

    assert "constant_volume" not in indexed.index
    assert "xgd" not in indexed.index
    assert indexed.loc["ppda", "pearson_corr"] < 0
    assert "Higher ppda -> worse npxGD" in indexed.loc["ppda", "direction"]
    assert indexed.loc["recoveries_volume", "mean_value"] == 50
    assert indexed["q_value"].notna().all()
