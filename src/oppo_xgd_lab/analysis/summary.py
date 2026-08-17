"""Deterministic scouting-style summaries."""

from __future__ import annotations

import pandas as pd

CAVEAT = "Correlation is not causation. Use this to identify patterns for video review."


def _metric_phrase(row: pd.Series) -> str:
    direction = "higher" if row["pearson_corr"] >= 0 else "lower"
    return f"{direction} {row['metric'].replace('_', ' ')} (r={row['pearson_corr']:.2f})"


def generate_team_summary(
    team_name: str,
    correlations: pd.DataFrame,
    *,
    match_count: int,
    npxg_method: str,
) -> str:
    """Create a reproducible summary with no language-model dependency."""
    if correlations.empty:
        return f"No metrics met the current sample and data-quality thresholds.\n\n{CAVEAT}"
    tactical = correlations.loc[
        (correlations["metric_category"] != "obvious_output")
        & (correlations["confidence"].isin(["high", "medium"]))
    ]
    positives = tactical.loc[tactical["pearson_corr"] > 0].head(3)
    warnings = tactical.loc[tactical["pearson_corr"] < 0].head(3)
    obvious = correlations.loc[correlations["metric_category"] == "obvious_output"].head(3)

    lines = [f"# {team_name}: npxGD relationship summary", ""]
    if not positives.empty:
        lines.extend(
            [
                "## Stronger-match tactical signals",
                f"Across {match_count} matches, the leading non-output associations are "
                + ", ".join(_metric_phrase(row) for _, row in positives.iterrows())
                + ".",
                "",
            ]
        )
    if not warnings.empty:
        lines.extend(
            [
                "## Warning signs",
                "The clearest negative relationships are "
                + ", ".join(_metric_phrase(row) for _, row in warnings.iterrows())
                + ". These describe matches with worse npxGD and should be checked against game context.",
                "",
            ]
        )
    if not obvious.empty:
        lines.extend(
            [
                "## Obvious outputs kept separate",
                ", ".join(_metric_phrase(row) for _, row in obvious.iterrows()) + ".",
                "",
            ]
        )
    lines.extend(
        [
            "## Data caveats",
            f"npxG method: {npxg_method}. Hundreds of individual relationships are exploratory; q-values show how multiple-testing adjustment changes the evidence.",
            "",
            "## Suggested video checks",
            "1. Do the leading volume signals come from proactive control or from reacting to the opponent?",
            "2. Where on the pitch do the strongest possession and territory signals begin?",
            "3. When volume and success rate disagree, is the change driven by opportunity, execution or game state?",
            "",
            CAVEAT,
        ]
    )
    return "\n".join(lines)
