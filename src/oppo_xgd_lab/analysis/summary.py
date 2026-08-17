"""Deterministic scouting-style summaries."""

from __future__ import annotations

import pandas as pd

CAVEAT = "Correlation is not causation. Use this to identify patterns for video review."


def _metric_phrase(row: pd.Series) -> str:
    direction = "higher" if row["pearson_corr"] >= 0 else "lower"
    return f"{direction} {row['metric'].replace('_', ' ')} (r={row['pearson_corr']:.2f})"


def _family_name(metric: str) -> str:
    """Return a loose action family for matching volume and efficiency variants."""
    label = metric.casefold()
    for suffix in (
        "_success_rate",
        "_accuracy_rate",
        "_with_shots_rate",
        "_rate",
        "_volume",
    ):
        label = label.removesuffix(suffix)
    for token in ("_won", "_accurate", "_successful", "_with_shots", "_on_target"):
        label = label.replace(token, "")
    replacements = {"passes": "pass", "duels": "duel", "crosses": "cross", "tackles": "tackle"}
    return "_".join(replacements.get(part, part) for part in label.split("_") if part)


def _volume_efficiency_sentence(correlations: pd.DataFrame) -> str | None:
    if "metric_type" not in correlations:
        return None
    volumes = correlations.loc[correlations["metric_type"] == "volume"].copy()
    rates = correlations.loc[correlations["metric_type"] == "success_rate"].copy()
    if volumes.empty or rates.empty:
        return None
    volumes["family"] = volumes["metric"].map(_family_name)
    rates["family"] = rates["metric"].map(_family_name)
    pairs = volumes.merge(rates, on="family", suffixes=("_volume", "_rate"))
    if pairs.empty:
        return None
    pairs["pair_strength"] = pairs[["pearson_corr_volume", "pearson_corr_rate"]].abs().max(axis=1)
    row = pairs.sort_values("pair_strength", ascending=False).iloc[0]
    volume_outcome = "better" if row["pearson_corr_volume"] >= 0 else "worse"
    rate_outcome = "better" if row["pearson_corr_rate"] >= 0 else "worse"
    family = str(row["family"]).replace("_", " ")
    return (
        f"For {family}, higher action volume is associated with {volume_outcome} npxGD "
        f"(r={row['pearson_corr_volume']:.2f}), while higher success rate is associated with "
        f"{rate_outcome} npxGD (r={row['pearson_corr_rate']:.2f}). This separates how often the "
        "action occurs from how efficiently it is executed."
    )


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
    volume_efficiency = _volume_efficiency_sentence(correlations)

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
    if volume_efficiency:
        lines.extend(["## Volume versus efficiency", volume_efficiency, ""])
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
