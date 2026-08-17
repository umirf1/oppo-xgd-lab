"""Minutes-aware player analysis joined to team-match npxGD."""

from __future__ import annotations

import pandas as pd

from .correlation import calculate_correlations

RATE_TYPES = {"success_rate", "share", "average"}
PER_90_TYPES = {"volume", "successful_volume", "output"}


def join_player_rows_to_team_npxgd(
    players: pd.DataFrame,
    team_matches: pd.DataFrame,
) -> pd.DataFrame:
    """Join every player squad row to exactly one provider team-match target."""
    player_provider = set(players["provider"].dropna().unique())
    team_provider = set(team_matches["provider"].dropna().unique())
    if player_provider != team_provider:
        raise ValueError(
            "Player and team files use different providers. Player relationships must use the matching provider npxGD."
        )
    targets = team_matches[["match_id", "npxgd"]].drop_duplicates("match_id")
    joined = players.merge(targets, on="match_id", how="left", validate="many_to_one")
    missing = int(joined["npxgd"].isna().sum())
    if missing:
        raise ValueError(
            f"{missing} player rows could not be matched to team npxGD. Check that the team and player exports cover the same fixtures."
        )
    return joined


def filter_player_rows(
    joined: pd.DataFrame,
    positions: pd.DataFrame,
    *,
    min_match_minutes: int,
    venue: str = "All",
    participation: str = "All appearances",
    position_groups: list[str] | None = None,
) -> pd.DataFrame:
    """Remove unused squad rows and apply match-context filters."""
    frame = joined.loc[
        joined["appearance"].astype(bool) & (joined["minutes_played"] >= min_match_minutes)
    ].copy()
    frame = frame.merge(positions, on="player_name", how="left", validate="many_to_one")
    frame["position_group"] = frame["position_group"].fillna("Unassigned")
    if venue != "All":
        frame = frame.loc[frame["venue"] == venue.casefold()]
    if participation == "Starters":
        frame = frame.loc[frame["started"].astype(bool)]
    elif participation == "Substitutes":
        frame = frame.loc[~frame["started"].astype(bool)]
    if position_groups:
        frame = frame.loc[frame["position_group"].isin(position_groups)]
    return frame


def eligible_players(
    filtered: pd.DataFrame,
    *,
    min_matches: int,
    min_total_minutes: int,
) -> pd.DataFrame:
    """Return players with enough filtered exposure for analysis."""
    summary = (
        filtered.groupby(["player_name", "position_group"], as_index=False)
        .agg(matches=("match_id", "nunique"), minutes=("minutes_played", "sum"), starts=("started", "sum"))
        .sort_values("minutes", ascending=False)
    )
    return summary.loc[
        (summary["matches"] >= min_matches) & (summary["minutes"] >= min_total_minutes)
    ].reset_index(drop=True)


def apply_value_lens(
    rows: pd.DataFrame,
    registry: pd.DataFrame,
    *,
    lens: str,
) -> pd.DataFrame:
    """Convert count/output metrics to per 90 while leaving rates and averages unchanged."""
    output = rows.copy()
    if lens == "Per 90":
        metric_types = registry.set_index("metric")["metric_type"].to_dict()
        for metric in output.select_dtypes(include="number").columns:
            if metric_types.get(metric) in PER_90_TYPES:
                output[metric] = output[metric] * 90 / output["minutes_played"]
    return output


def calculate_player_correlations(
    filtered: pd.DataFrame,
    registry: pd.DataFrame,
    player_names: list[str],
    *,
    lens: str,
    min_matches: int,
    min_total_minutes: int,
) -> pd.DataFrame:
    """Calculate a separate metric-to-team-npxGD analysis for each player."""
    results: list[pd.DataFrame] = []
    for player_name in player_names:
        player_rows = filtered.loc[filtered["player_name"] == player_name].copy()
        match_count = int(player_rows["match_id"].nunique())
        total_minutes = int(player_rows["minutes_played"].sum())
        if match_count < min_matches or total_minutes < min_total_minutes:
            continue
        analysed = apply_value_lens(player_rows, registry, lens=lens)
        correlations = calculate_correlations(
            analysed,
            registry,
            team_name=player_name,
            min_sample=min_matches,
            max_missing_rate=0.35,
        )
        if correlations.empty:
            continue
        correlations.insert(0, "player_name", player_name)
        correlations.insert(1, "player_matches", match_count)
        correlations.insert(2, "player_minutes", total_minutes)
        correlations.insert(3, "value_lens", lens)
        relationship = correlations["pearson_corr"].map(
            lambda value: "better" if value >= 0 else "worse"
        )
        correlations["player_interpretation"] = [
            f"In {player_name}'s qualifying appearances, higher {metric.replace('_', ' ')} "
            f"({lens.casefold()}) is associated with {outcome} team npxGD. This is a match relationship, not proof of individual impact."
            for metric, outcome in zip(correlations["metric"], relationship, strict=True)
        ]
        results.append(correlations)
    if not results:
        return pd.DataFrame()
    return pd.concat(results, ignore_index=True).sort_values("abs_pearson", ascending=False)


def player_style_table(
    filtered: pd.DataFrame,
    registry: pd.DataFrame,
    metric: str,
    *,
    lens: str,
    min_matches: int,
    min_total_minutes: int,
) -> pd.DataFrame:
    """Aggregate one selected metric for a transparent player style comparison."""
    analysed = apply_value_lens(filtered, registry, lens=lens)
    summary = (
        analysed.groupby(["player_name", "position_group"], as_index=False)
        .agg(
            matches=("match_id", "nunique"),
            minutes=("minutes_played", "sum"),
            mean_value=(metric, "mean"),
            median_value=(metric, "median"),
            total_value=(metric, "sum"),
        )
        .loc[lambda frame: (frame["matches"] >= min_matches) & (frame["minutes"] >= min_total_minutes)]
        .sort_values("mean_value", ascending=False)
        .reset_index(drop=True)
    )
    summary.insert(2, "metric", metric)
    summary.insert(3, "value_lens", lens)
    return summary
