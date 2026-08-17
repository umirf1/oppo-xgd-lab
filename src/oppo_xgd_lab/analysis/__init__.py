"""Statistical analysis and deterministic reporting."""

from .comparison import (
    build_performance_comparison,
    build_player_profile_comparison,
    build_team_relationship_comparison,
    build_team_style_comparison,
)
from .correlation import calculate_correlations
from .player import (
    calculate_player_correlations,
    eligible_players,
    filter_player_rows,
    join_player_rows_to_team_npxgd,
    player_style_table,
)
from .reporting import build_report_html, build_report_svg, build_report_zip
from .stability import correlation_stability
from .summary import generate_team_summary

__all__ = [
    "calculate_correlations",
    "calculate_player_correlations",
    "build_performance_comparison",
    "build_player_profile_comparison",
    "build_report_html",
    "build_report_svg",
    "build_report_zip",
    "build_team_relationship_comparison",
    "build_team_style_comparison",
    "correlation_stability",
    "eligible_players",
    "filter_player_rows",
    "generate_team_summary",
    "join_player_rows_to_team_npxgd",
    "player_style_table",
]
