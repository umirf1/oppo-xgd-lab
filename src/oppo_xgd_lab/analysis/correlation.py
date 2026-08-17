"""Transparent univariate correlation analysis."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

from ..metrics.registry import IDENTITY_COLUMNS

EXCLUDED_TARGET_DERIVATIONS = {"npxgd", "xgd"}


def _confidence(n: int, correlation: float) -> str:
    absolute = abs(correlation)
    if n >= 20 and absolute >= 0.35:
        return "high"
    if n >= 12 and absolute >= 0.25:
        return "medium"
    return "low"


def _benjamini_hochberg(p_values: pd.Series) -> pd.Series:
    """Adjust valid p-values while preserving their original row order."""
    valid = p_values.dropna().sort_values()
    if valid.empty:
        return pd.Series(np.nan, index=p_values.index, dtype=float)
    count = len(valid)
    adjusted = valid * count / np.arange(1, count + 1)
    adjusted = adjusted.iloc[::-1].cummin().iloc[::-1].clip(upper=1)
    output = pd.Series(np.nan, index=p_values.index, dtype=float)
    output.loc[adjusted.index] = adjusted
    return output


def _strength(correlation: float) -> str:
    absolute = abs(correlation)
    if absolute >= 0.5:
        return "strongly"
    if absolute >= 0.3:
        return "moderately"
    return "weakly"


def _direction(metric: str, correlation: float) -> str:
    label = metric.replace("_", " ")
    if correlation >= 0:
        return f"Higher {label} -> better npxGD; lower {label} -> worse npxGD."
    return f"Higher {label} -> worse npxGD; lower {label} -> better npxGD."


def _interpretation(
    metric: str,
    metric_type: str,
    correlation: float,
    team_name: str,
    inverse_semantics: bool,
) -> str:
    label = metric.replace("_", " ")
    outcome = "better" if correlation >= 0 else "worse"
    strength = _strength(correlation)
    if metric == "ppda":
        if correlation < 0:
            return (
                f"Higher PPDA is {strength} associated with worse npxGD. Because lower PPDA means "
                f"the opponent is allowed fewer passes before a defensive action, {team_name}'s better "
                "matches tend to feature more intense pressing."
            )
        return (
            f"Higher PPDA is {strength} associated with better npxGD. This means the raw relationship "
            "does not support lower PPDA as a positive signal in this sample."
        )
    templates = {
        "volume": f"Higher {label} volume is {strength} associated with {outcome} npxGD. This describes how often the action occurs, not how well it is performed.",
        "successful_volume": f"More successful {label} actions are {strength} associated with {outcome} npxGD, combining opportunity and execution volume.",
        "success_rate": f"A higher {label} is {strength} associated with {outcome} npxGD, indicating the relationship with execution efficiency.",
        "share": f"A larger {label} share is {strength} associated with {outcome} npxGD; this describes the shape of the match profile.",
        "average": f"A higher average {label} is {strength} associated with {outcome} npxGD.",
        "output": f"Higher {label} output is {strength} associated with {outcome} npxGD. This is separated from less direct tactical indicators.",
    }
    text = templates[metric_type]
    if inverse_semantics and correlation < 0:
        text += " Lower values are the favourable side of this relationship."
    return text


def calculate_correlations(
    matches: pd.DataFrame,
    registry: pd.DataFrame,
    *,
    team_name: str,
    target: str = "npxgd",
    min_sample: int = 10,
    max_missing_rate: float = 0.35,
) -> pd.DataFrame:
    """Correlate every eligible numeric match metric with the selected target."""
    if target not in matches.columns:
        raise ValueError(f"Target column '{target}' does not exist.")
    registry_lookup = registry.set_index("metric").to_dict("index")
    rows: list[dict[str, object]] = []
    numeric = matches.select_dtypes(include="number")
    for metric in numeric.columns:
        if metric == target or metric in EXCLUDED_TARGET_DERIVATIONS or metric in IDENTITY_COLUMNS:
            continue
        paired = matches[[metric, target]].replace([np.inf, -np.inf], np.nan).dropna()
        missing_rows = len(matches) - len(paired)
        missing_rate = missing_rows / len(matches) if len(matches) else math.nan
        if len(paired) < min_sample or missing_rate > max_missing_rate or paired[metric].nunique() <= 1:
            continue
        pearson = stats.pearsonr(paired[metric], paired[target])
        spearman = stats.spearmanr(paired[metric], paired[target])
        metadata = registry_lookup.get(metric, {})
        metric_type = str(metadata.get("metric_type", "volume"))
        category = str(metadata.get("metric_category", "tactical_indicator"))
        confidence = _confidence(len(paired), float(pearson.statistic))
        if confidence == "low":
            analysis_group = "noisy_or_low_confidence"
        elif category == "obvious_output":
            analysis_group = "obvious_output"
        elif pearson.statistic < 0:
            analysis_group = "negative_warning"
        elif metric_type == "volume":
            analysis_group = "tactical_volume_signal"
        elif metric_type in {"success_rate", "share", "average"}:
            analysis_group = "efficiency_or_profile_signal"
        else:
            analysis_group = "tactical_signal"
        rows.append(
            {
                "metric": metric,
                "pearson_corr": float(pearson.statistic),
                "spearman_corr": float(spearman.statistic),
                "n": len(paired),
                "p_value": float(pearson.pvalue),
                "missing_rows": missing_rows,
                "missing_rate": missing_rate,
                "metric_type": metric_type,
                "metric_category": category,
                "analysis_group": analysis_group,
                "confidence": confidence,
                "mean_value": float(paired[metric].mean()),
                "median_value": float(paired[metric].median()),
                "min_value": float(paired[metric].min()),
                "max_value": float(paired[metric].max()),
                "definition": metadata.get("definition", ""),
                "definition_url": metadata.get("definition_url", ""),
                "direction": _direction(metric, float(pearson.statistic)),
                "interpretation": _interpretation(
                    metric,
                    metric_type,
                    float(pearson.statistic),
                    team_name,
                    bool(metadata.get("inverse_semantics", False)),
                ),
            }
        )
    result = pd.DataFrame(rows)
    if result.empty:
        return result
    result["q_value"] = _benjamini_hochberg(result["p_value"])
    result["abs_pearson"] = result["pearson_corr"].abs()
    return result.sort_values(["abs_pearson", "n"], ascending=[False, False]).reset_index(drop=True)
