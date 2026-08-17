import numpy as np
import pandas as pd

from src.oppo_xgd_lab.analysis.stability import correlation_stability


def test_correlation_stability_is_deterministic_and_reports_sign() -> None:
    target = np.linspace(-1, 1, 30)
    matches = pd.DataFrame(
        {"npxgd": target, "territory_volume": target * 10 + np.sin(np.arange(30))}
    )

    first, distribution = correlation_stability(
        matches, "territory_volume", iterations=200, seed=7
    )
    second, _ = correlation_stability(matches, "territory_volume", iterations=200, seed=7)

    assert first == second
    assert first["observed_corr"] > 0.9
    assert first["sign_consistency"] == 1
    assert first["rating"] == "stable"
    assert len(distribution) == first["iterations_used"]
