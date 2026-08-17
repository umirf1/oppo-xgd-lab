"""Bootstrap and leave-one-out diagnostics for univariate correlations."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def correlation_stability(
    matches: pd.DataFrame,
    metric: str,
    *,
    target: str = "npxgd",
    iterations: int = 500,
    seed: int = 42,
) -> tuple[dict[str, object], pd.DataFrame]:
    """Return deterministic bootstrap and leave-one-out Pearson diagnostics."""
    paired = (
        matches[[metric, target]]
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
        .astype(float)
    )
    if len(paired) < 5 or paired[metric].nunique() <= 1 or paired[target].nunique() <= 1:
        raise ValueError("At least five varying metric/target pairs are required for stability analysis.")
    observed = float(stats.pearsonr(paired[metric], paired[target]).statistic)
    rng = np.random.default_rng(seed)
    samples: list[float] = []
    values = paired[[metric, target]].to_numpy()
    for _ in range(iterations):
        sample = values[rng.integers(0, len(values), len(values))]
        if np.unique(sample[:, 0]).size <= 1 or np.unique(sample[:, 1]).size <= 1:
            continue
        samples.append(float(stats.pearsonr(sample[:, 0], sample[:, 1]).statistic))
    if not samples:
        raise ValueError("Bootstrap samples did not contain enough variation.")

    leave_one_out = []
    for index in range(len(paired)):
        reduced = paired.drop(paired.index[index])
        leave_one_out.append(float(stats.pearsonr(reduced[metric], reduced[target]).statistic))

    sample_series = pd.Series(samples, name="pearson_corr")
    ci_low, ci_high = sample_series.quantile([0.025, 0.975]).tolist()
    observed_sign = np.sign(observed)
    sign_consistency = float((np.sign(sample_series) == observed_sign).mean())
    interval_excludes_zero = bool(ci_low > 0 or ci_high < 0)
    if sign_consistency >= 0.9 and interval_excludes_zero:
        rating = "stable"
    elif sign_consistency >= 0.75:
        rating = "mixed"
    else:
        rating = "fragile"
    summary: dict[str, object] = {
        "metric": metric,
        "n": len(paired),
        "observed_corr": observed,
        "bootstrap_median": float(sample_series.median()),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "sign_consistency": sign_consistency,
        "positive_probability": float((sample_series > 0).mean()),
        "loo_min": float(min(leave_one_out)),
        "loo_max": float(max(leave_one_out)),
        "loo_max_change": float(max(abs(np.array(leave_one_out) - observed))),
        "rating": rating,
        "iterations_used": len(samples),
    }
    distribution = pd.DataFrame(
        {"iteration": range(1, len(samples) + 1), "pearson_corr": samples}
    )
    return summary, distribution
