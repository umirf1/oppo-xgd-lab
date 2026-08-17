"""Provider-aware metric taxonomy and deterministic definitions."""

from __future__ import annotations

import re

import pandas as pd

from ..ingest.common import snake_case

DEFINITION_URLS = {
    "wyscout": "https://dataglossary.wyscout.com/",
    "opta": "https://www.statsperform.com/opta-event-definitions/",
}

IDENTITY_COLUMNS = {
    "match_id",
    "provider",
    "match_date",
    "match_name",
    "competition",
    "team_name",
    "opponent_name",
    "home_team",
    "away_team",
    "venue",
    "source_file",
    "npxg_method",
    "player_name",
    "minutes_played",
    "started",
    "appearance",
    "substitute_on",
    "substitute_off",
    "position_group",
}

TARGET_COLUMNS = {"xg_for", "xg_against", "xgd", "npxg_for", "npxg_against", "npxgd"}


def infer_metric_type(source_name: str, canonical_name: str) -> str:
    """Classify a metric by what its value represents, not its football theme."""
    source = source_name.casefold()
    name = canonical_name.casefold()
    if name.endswith("_rate"):
        return "success_rate"
    if name.endswith("_share"):
        return "share"
    if name.endswith("_volume"):
        if any(token in name for token in ("_won_", "_accurate_", "_successful_", "_with_shots_")):
            return "successful_volume"
        if not re.search(r"(^|_)(goals?|assists?|shots?|saves?|big_chances?)(_|$)", name):
            return "volume"
    direct_output = name in TARGET_COLUMNS or bool(
        re.match(
            r"^(goals?|assists?|shots?|saves?|big_chances?|expected_goals?|expected_assists?|xg|xa)(_|$)",
            name,
        )
    )
    direct_output = direct_output or source.startswith(
        ("shots", "total shots", "blocked shots", "expected goals", "expected assists")
    )
    if direct_output and not any(
        token in name for token in ("goal_kick", "goal_ending", "shot_distance", "with_shots_rate")
    ):
        return "output"
    if source.startswith("percentage of") or source.startswith("% time"):
        return "share"
    if "goal" in source and ("percentage" in source or "%" in source) and "conversion" not in source:
        return "share"
    if source.endswith(" success"):
        return "success_rate"
    if any(
        token in source
        for token in ("average", " per ", "tempo", "ppda", "directness", "intensity", "max speed")
    ):
        return "average"
    if "distance" in source and not source.startswith("total") and not any(
        token in source for token in ("distance run", "running distance", "sprinting distance")
    ):
        return "average"
    if any(token in name for token in ("possession_pct", "_share", "long_pass_pct")):
        return "share"
    if any(token in source for token in ("success rate", "accuracy", "percentage", "%")) or name.endswith(
        ("_success_rate", "_accuracy_rate", "_with_shots_rate", "_rate")
    ):
        return "success_rate"
    if any(token in source for token in ("successful", "accurate", " completed", " won", "with shots")) or any(
        token in name for token in ("_won_volume", "_accurate_volume", "_successful_volume", "_with_shots_volume")
    ):
        return "successful_volume"
    return "volume"


def canonical_metric_name(source_name: str) -> str:
    """Create a clear canonical label while retaining provider wording."""
    base = snake_case(source_name)
    metric_type = infer_metric_type(source_name, base)
    if metric_type == "volume" and not base.endswith("_volume"):
        return f"{base}_volume"
    if metric_type == "successful_volume" and not base.endswith("_volume"):
        return f"{base}_volume"
    if metric_type == "success_rate":
        base = re.sub(r"_(pct|percentage|accuracy|success_rate)$", "", base)
        return base if base.endswith("_rate") else f"{base}_rate"
    if metric_type == "share":
        base = re.sub(r"_(pct|percentage)$", "", base)
        return base if base.endswith("_share") else f"{base}_share"
    return base


def infer_category(source_name: str, canonical_name: str) -> str:
    """Return the stable football theme for a metric."""
    text = f"{source_name} {canonical_name}".casefold()
    metric_type = infer_metric_type(source_name, canonical_name)
    if metric_type == "output" or any(token in text for token in ("expected goal", "big chance")):
        return "obvious_output"
    if any(token in text for token in ("corner", "set piece", "free kick", "freekick", "throw in")):
        return "set_piece"
    if any(token in text for token in ("ppda", "pressure", "duel", "tackle", "interception", "clearance", "block")):
        return "pressing_defending"
    if any(token in text for token in ("final third", "penalty area entr", "deep completed", "box entr", "territor")):
        return "territory_access"
    if any(token in text for token in ("pass", "carry", "build up", "build-up", "distribution", "goal kick")):
        return "build_up_distribution"
    if any(token in text for token in ("possession", "recover", "losses", "turnover")):
        return "possession_control"
    return "tactical_indicator"


def infer_unit(metric_type: str) -> str:
    """Return the display unit implied by the taxonomy."""
    if metric_type in {"success_rate", "share"}:
        return "percent"
    if metric_type == "average":
        return "provider_unit"
    return "count_per_match"


def definition_for(metric_name: str, metric_type: str) -> str:
    """Generate an honest app-level definition when no exact provider text is bundled."""
    label = metric_name.replace("_", " ")
    templates = {
        "volume": f"Raw match count for {label}. This measures frequency, not execution quality.",
        "successful_volume": f"Successful, won or completed match count for {label}.",
        "success_rate": f"Successful or completed percentage for {label}; this measures efficiency when the action occurs.",
        "share": f"Percentage share for {label}; this describes profile composition rather than success.",
        "average": f"Average provider value for {label}, such as distance, length, tempo or quality.",
        "output": f"Direct football output for {label}.",
    }
    return templates[metric_type]


def build_metric_registry(
    frame: pd.DataFrame,
    provider: str,
    source_names: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Build one registry row for each analysable numeric metric."""
    source_names = source_names or {}
    rows: list[dict[str, object]] = []
    for metric_name in frame.select_dtypes(include="number").columns:
        if metric_name in IDENTITY_COLUMNS:
            continue
        source_name = source_names.get(metric_name, metric_name.replace("_", " "))
        metric_type = infer_metric_type(source_name, metric_name)
        rows.append(
            {
                "metric": metric_name,
                "provider": provider,
                "source_name": source_name,
                "metric_type": metric_type,
                "metric_category": infer_category(source_name, metric_name),
                "unit": infer_unit(metric_type),
                "definition": definition_for(metric_name, metric_type),
                "definition_url": DEFINITION_URLS[provider],
                "definition_status": "app_derived_from_provider_label",
                "inverse_semantics": any(
                    token in metric_name
                    for token in ("ppda", "against", "conceded", "lost", "losses", "errors", "cards")
                ),
            }
        )
    return pd.DataFrame(rows)
