"""Comparable team and player profiles without mixing units or providers silently."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .player import apply_value_lens


def _pair_index(first: pd.Series, second: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Scale each metric pair to its largest absolute value while retaining sign."""
    denominator = pd.concat([first.abs(), second.abs()], axis=1).max(axis=1).replace(0, np.nan)
    return (first / denominator * 100).fillna(0), (second / denominator * 100).fillna(0)


def build_team_style_comparison(
    matches_a: pd.DataFrame,
    registry_a: pd.DataFrame,
    matches_b: pd.DataFrame,
    registry_b: pd.DataFrame,
    *,
    team_a: str,
    team_b: str,
) -> pd.DataFrame:
    """Return common, type-compatible team metrics with raw and pair-index values."""
    metadata_a = registry_a.set_index("metric")
    metadata_b = registry_b.set_index("metric")
    common = sorted(
        set(metadata_a.index)
        & set(metadata_b.index)
        & set(matches_a.select_dtypes(include="number").columns)
        & set(matches_b.select_dtypes(include="number").columns)
    )
    rows: list[dict[str, object]] = []
    for metric in common:
        type_a = str(metadata_a.loc[metric, "metric_type"])
        type_b = str(metadata_b.loc[metric, "metric_type"])
        if type_a != type_b:
            continue
        first = pd.to_numeric(matches_a[metric], errors="coerce").dropna()
        second = pd.to_numeric(matches_b[metric], errors="coerce").dropna()
        if first.empty or second.empty:
            continue
        rows.append(
            {
                "metric": metric,
                "metric_type": type_a,
                "metric_category": str(metadata_a.loc[metric, "metric_category"]),
                "team_a": team_a,
                "team_b": team_b,
                "team_a_mean": float(first.mean()),
                "team_b_mean": float(second.mean()),
                "team_a_median": float(first.median()),
                "team_b_median": float(second.median()),
                "team_a_n": len(first),
                "team_b_n": len(second),
                "definition_a": str(metadata_a.loc[metric, "definition"]),
                "definition_b": str(metadata_b.loc[metric, "definition"]),
            }
        )
    result = pd.DataFrame(rows)
    if result.empty:
        return result
    result["team_a_index"], result["team_b_index"] = _pair_index(
        result["team_a_mean"], result["team_b_mean"]
    )
    result["raw_difference"] = result["team_a_mean"] - result["team_b_mean"]
    result["index_gap"] = result["team_a_index"] - result["team_b_index"]
    return result


def build_team_relationship_comparison(
    correlations_a: pd.DataFrame,
    correlations_b: pd.DataFrame,
    *,
    team_a: str,
    team_b: str,
) -> pd.DataFrame:
    """Align common metric-to-npxGD relationships for two teams."""
    first = correlations_a.rename(
        columns={
            "pearson_corr": "team_a_pearson",
            "spearman_corr": "team_a_spearman",
            "n": "team_a_n",
            "confidence": "team_a_confidence",
            "mean_value": "team_a_mean",
        }
    )
    second = correlations_b.rename(
        columns={
            "pearson_corr": "team_b_pearson",
            "spearman_corr": "team_b_spearman",
            "n": "team_b_n",
            "confidence": "team_b_confidence",
            "mean_value": "team_b_mean",
        }
    )
    keep_a = [
        "metric",
        "metric_type",
        "metric_category",
        "team_a_pearson",
        "team_a_spearman",
        "team_a_n",
        "team_a_confidence",
        "team_a_mean",
    ]
    keep_b = [
        "metric",
        "metric_type",
        "team_b_pearson",
        "team_b_spearman",
        "team_b_n",
        "team_b_confidence",
        "team_b_mean",
    ]
    result = first[keep_a].merge(
        second[keep_b], on=["metric", "metric_type"], how="inner", validate="one_to_one"
    )
    if result.empty:
        return result
    result.insert(1, "team_a", team_a)
    result.insert(2, "team_b", team_b)
    result["relationship_gap"] = result["team_a_pearson"] - result["team_b_pearson"]
    result["strongest_relationship"] = result[
        ["team_a_pearson", "team_b_pearson"]
    ].abs().max(axis=1)
    return result


def build_performance_comparison(
    matches_a: pd.DataFrame,
    matches_b: pd.DataFrame,
    *,
    team_a: str,
    team_b: str,
) -> pd.DataFrame:
    """Summarise direct non-penalty performance outputs for two team datasets."""
    labels = {
        "npxg_for": "npxG for",
        "npxg_against": "npxG against",
        "npxgd": "npxGD",
    }
    rows = []
    for metric, label in labels.items():
        if metric not in matches_a or metric not in matches_b:
            continue
        rows.extend(
            [
                {"team": team_a, "metric": metric, "label": label, "mean_value": matches_a[metric].mean()},
                {"team": team_b, "metric": metric, "label": label, "mean_value": matches_b[metric].mean()},
            ]
        )
    return pd.DataFrame(rows)


def build_player_profile_comparison(
    rows: pd.DataFrame,
    registry: pd.DataFrame,
    player_names: list[str],
    *,
    lens: str,
) -> pd.DataFrame:
    """Build a multi-metric player profile with raw values and within-selection indexes."""
    selected = rows.loc[rows["player_name"].isin(player_names)].copy()
    if selected.empty:
        return pd.DataFrame()
    analysed = apply_value_lens(selected, registry, lens=lens)
    available = registry.loc[registry["metric"].isin(analysed.columns)].copy()
    metric_names = available["metric"].tolist()
    means = analysed.groupby("player_name")[metric_names].mean(numeric_only=True)
    long = means.reset_index().melt(
        id_vars="player_name", var_name="metric", value_name="mean_value"
    )
    long = long.dropna(subset=["mean_value"]).merge(
        available[["metric", "metric_type", "metric_category", "definition"]],
        on="metric",
        how="left",
        validate="many_to_one",
    )
    denominator = long.groupby("metric")["mean_value"].transform(
        lambda values: values.abs().max()
    ).replace(0, np.nan)
    long["selection_index"] = (long["mean_value"] / denominator * 100).fillna(0)
    long["value_lens"] = lens
    return long
