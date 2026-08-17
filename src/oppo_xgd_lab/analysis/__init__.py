"""Statistical analysis and deterministic reporting."""

from .correlation import calculate_correlations
from .player import (
    calculate_player_correlations,
    eligible_players,
    filter_player_rows,
    join_player_rows_to_team_npxgd,
    player_style_table,
)
from .summary import generate_team_summary

__all__ = [
    "calculate_correlations",
    "calculate_player_correlations",
    "eligible_players",
    "filter_player_rows",
    "generate_team_summary",
    "join_player_rows_to_team_npxgd",
    "player_style_table",
]
