"""Opta player style and team-npxGD relationship page."""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

from ..analysis import (
    calculate_player_correlations,
    eligible_players,
    filter_player_rows,
    join_player_rows_to_team_npxgd,
    player_style_table,
)
from ..models import Project
from ..storage import (
    list_imports,
    load_player_import,
    load_player_positions,
    load_team_import,
    save_player_positions,
)

POSITION_GROUPS = ["Unassigned", "Goalkeeper", "Defender", "Midfielder", "Winger", "Forward"]


def _export_xlsx(
    joined: pd.DataFrame,
    registry: pd.DataFrame,
    results: pd.DataFrame,
    sheet_name: str,
) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        joined.to_excel(writer, sheet_name="Player matches", index=False)
        registry.to_excel(writer, sheet_name="Metric registry", index=False)
        results.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    return buffer.getvalue()


def _position_editor(project: Project, players: pd.DataFrame) -> pd.DataFrame:
    positions = load_player_positions(project, players["player_name"].unique().tolist())
    with st.expander("Player position groups", expanded=False):
        st.caption(
            "Opta did not include position in this export. Assign broad groups here if you want position filters; Unassigned remains valid."
        )
        edited = st.data_editor(
            positions,
            width="stretch",
            hide_index=True,
            disabled=["player_name"],
            column_config={
                "position_group": st.column_config.SelectboxColumn(
                    "Position group", options=POSITION_GROUPS, required=True
                )
            },
            key=f"positions_{project.slug}",
        )
        if st.button("Save position groups", key="save_positions"):
            save_player_positions(project, edited)
            st.success("Position groups saved locally for this project.")
        return edited


def _common_filters(
    joined: pd.DataFrame,
    positions: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, str, int, int]:
    controls = st.columns(5)
    min_match_minutes = controls[0].slider("Minutes in each match", 1, 90, 30)
    min_matches = controls[1].slider("Minimum matches", 3, 30, 8)
    max_minutes = max(90, int(joined.groupby("player_name")["minutes_played"].sum().max()))
    min_total_minutes = controls[2].slider(
        "Minimum total minutes", 0, max_minutes, min(450, max_minutes), 90
    )
    venue = controls[3].selectbox("Venue", ["All", "Home", "Away"])
    participation = controls[4].selectbox(
        "Role in match", ["All appearances", "Starters", "Substitutes"]
    )
    position_options = sorted(positions["position_group"].unique())
    selected_positions = st.multiselect(
        "Position groups", position_options, default=position_options
    )
    filtered = filter_player_rows(
        joined,
        positions,
        min_match_minutes=min_match_minutes,
        venue=venue,
        participation=participation,
        position_groups=selected_positions,
    )
    eligible = eligible_players(
        filtered, min_matches=min_matches, min_total_minutes=min_total_minutes
    )
    return filtered, eligible, participation, min_matches, min_total_minutes


def _render_style_mode(
    filtered: pd.DataFrame,
    eligible: pd.DataFrame,
    registry: pd.DataFrame,
    *,
    min_matches: int,
    min_total_minutes: int,
    project: Project,
    joined: pd.DataFrame,
) -> None:
    st.markdown("### Player style / output")
    st.caption(
        "This view compares what players recorded. It does not claim the metric caused team performance."
    )
    lens = st.segmented_control("Value lens", ["Per 90", "Raw per appearance"], default="Per 90")
    registry_options = registry.loc[registry["metric"].isin(filtered.columns)].copy()
    filter_columns = st.columns(2)
    type_options = sorted(registry_options["metric_type"].unique())
    selected_types = filter_columns[0].multiselect(
        "Metric type", type_options, default=type_options, key="style_types"
    )
    category_options = sorted(registry_options["metric_category"].unique())
    selected_categories = filter_columns[1].multiselect(
        "Theme", category_options, default=category_options, key="style_categories"
    )
    registry_options = registry_options.loc[
        registry_options["metric_type"].isin(selected_types)
        & registry_options["metric_category"].isin(selected_categories)
    ]
    if registry_options.empty:
        st.info("No metrics match those filters.")
        return
    metric = st.selectbox(
        "Metric",
        registry_options["metric"].tolist(),
        format_func=lambda name: name.replace("_", " "),
    )
    metadata = registry_options.set_index("metric").loc[metric]
    style = player_style_table(
        filtered.loc[filtered["player_name"].isin(eligible["player_name"])],
        registry,
        metric,
        lens=lens,
        min_matches=min_matches,
        min_total_minutes=min_total_minutes,
    )
    if style.empty:
        st.info("No players meet the current minutes and matches thresholds for this metric.")
        return
    suffix = "%" if metadata["metric_type"] in {"success_rate", "share"} else ""
    st.markdown(f"**Definition:** {metadata['definition']}")
    st.caption(
        f"Values are {lens.casefold()}{' and displayed as percentages' if suffix else ''}. Rates and averages are never converted to per 90."
    )
    chart = px.bar(
        style.sort_values("mean_value"),
        x="mean_value",
        y="player_name",
        color="position_group",
        orientation="h",
        hover_data={"matches": True, "minutes": True, "median_value": ":.2f"},
        labels={"mean_value": f"{metric.replace('_', ' ')} {suffix}", "player_name": ""},
        color_discrete_sequence=["#111111", "#444444", "#777777", "#999999", "#bbbbbb", "#dddddd"],
    )
    chart.update_layout(
        height=max(480, 35 * len(style) + 160),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 20, "r": 20, "t": 20, "b": 30},
    )
    st.plotly_chart(chart, width="stretch")
    st.dataframe(style, width="stretch", hide_index=True, height=520)
    downloads = st.columns(2)
    downloads[0].download_button(
        "Style table CSV",
        style.to_csv(index=False).encode("utf-8"),
        f"{project.slug}_{metric}_player_style.csv",
        "text/csv",
        width="stretch",
    )
    downloads[1].download_button(
        "Player style XLSX",
        _export_xlsx(joined, registry, style, "Style comparison"),
        f"{project.slug}_player_style.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )


def _render_relationship_mode(
    filtered: pd.DataFrame,
    eligible: pd.DataFrame,
    registry: pd.DataFrame,
    *,
    min_matches: int,
    min_total_minutes: int,
    project: Project,
    joined: pd.DataFrame,
) -> None:
    st.markdown("### Player metric relationship with team npxGD")
    st.caption(
        "Each player is analysed separately across their qualifying appearances. The sample is matches for that player, not total squad rows."
    )
    lens = st.segmented_control(
        "Value lens", ["Per 90", "Raw per appearance"], default="Per 90", key="relationship_lens"
    )
    player_options = eligible["player_name"].tolist()
    selected_players = st.multiselect(
        "Players",
        player_options,
        default=player_options[:1],
        help="Select a small group for readable charts. Every selected player gets their own correlation calculation.",
    )
    if not selected_players:
        st.info("Select at least one eligible player.")
        return
    with st.spinner("Calculating each player's match-by-match relationships..."):
        correlations = calculate_player_correlations(
            filtered,
            registry,
            selected_players,
            lens=lens,
            min_matches=min_matches,
            min_total_minutes=min_total_minutes,
        )
    if correlations.empty:
        st.info("No varying metrics meet the current thresholds for those players.")
        return

    filter_columns = st.columns(4)
    sign = filter_columns[0].selectbox(
        "Direction", ["All", "Positive only", "Negative only"], key="player_sign"
    )
    types = sorted(correlations["metric_type"].unique())
    selected_types = filter_columns[1].multiselect("Metric type", types, default=types, key="player_types")
    categories = sorted(correlations["metric_category"].unique())
    selected_categories = filter_columns[2].multiselect(
        "Theme", categories, default=categories, key="player_categories"
    )
    sort = filter_columns[3].selectbox(
        "Sort",
        ["Strongest relationship", "Pearson: high to low", "Pearson: low to high", "Metric name"],
        key="player_sort",
    )
    display = correlations.loc[
        correlations["metric_type"].isin(selected_types)
        & correlations["metric_category"].isin(selected_categories)
    ].copy()
    if sign == "Positive only":
        display = display.loc[display["pearson_corr"] > 0]
    elif sign == "Negative only":
        display = display.loc[display["pearson_corr"] < 0]
    sort_rules = {
        "Strongest relationship": ("abs_pearson", False),
        "Pearson: high to low": ("pearson_corr", False),
        "Pearson: low to high": ("pearson_corr", True),
        "Metric name": ("metric", True),
    }
    column, ascending = sort_rules[sort]
    display = display.sort_values(column, ascending=ascending)
    query = st.text_input("Find a metric", key="player_metric_search")
    if query:
        display = display.loc[display["metric"].str.contains(query, case=False, regex=False)]
    limit = st.select_slider("Metrics shown", [30, 60, 100, "All"], value=30, key="player_limit")
    chart_data = display if limit == "All" else display.head(int(limit))
    chart_data = chart_data.copy()
    chart_data["chart_label"] = chart_data["player_name"] + " · " + chart_data["metric"].str.replace("_", " ")
    chart = px.bar(
        chart_data.sort_values("pearson_corr"),
        x="pearson_corr",
        y="chart_label",
        color="player_name",
        orientation="h",
        hover_data={
            "spearman_corr": ":.3f",
            "n": True,
            "player_minutes": True,
            "metric_type": True,
            "mean_value": ":.2f",
        },
        labels={"pearson_corr": "Relationship with team npxGD", "chart_label": ""},
        color_discrete_sequence=["#111111", "#555555", "#999999", "#cccccc"],
    )
    chart.update_layout(
        height=max(540, min(10000, 30 * len(chart_data) + 180)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 20, "r": 20, "t": 20, "b": 30},
    )
    chart.add_vline(x=0, line_width=1, line_color="#111111")
    st.plotly_chart(chart, width="stretch")

    table_tab, list_tab = st.tabs(["Sortable table", "Detailed list"])
    with table_tab:
        st.dataframe(
            display[
                [
                    "player_name",
                    "metric",
                    "pearson_corr",
                    "spearman_corr",
                    "n",
                    "player_minutes",
                    "p_value",
                    "q_value",
                    "metric_type",
                    "metric_category",
                    "confidence",
                    "mean_value",
                ]
            ],
            width="stretch",
            hide_index=True,
            height=700,
        )
    with list_tab:
        for _, row in display.iterrows():
            suffix = "%" if row["metric_type"] in {"success_rate", "share"} else ""
            sign_class = "positive" if row["pearson_corr"] >= 0 else "negative"
            st.markdown(
                f"""
                <div class="metric-card">
                  <h4>{row['player_name']} · {row['metric']}</h4>
                  <div class="metric-meta"><span class="{sign_class}">Pearson: {row['pearson_corr']:+.2f}</span> · Spearman: {row['spearman_corr']:+.2f} · Type: {row['metric_type']} · n: {row['n']} matches · Minutes: {row['player_minutes']} · Confidence: {row['confidence']}</div>
                  <div class="metric-meta"><b>Definition:</b> {row['definition']}</div>
                  <div class="metric-meta"><b>Source:</b> <a href="{row['definition_url']}" target="_blank">Provider glossary</a></div>
                  <div class="direction">{row['direction']}</div>
                  <div>{row['player_interpretation']}</div>
                  <div class="metric-meta"><b>Observed:</b> mean {row['mean_value']:.2f}{suffix}, median {row['median_value']:.2f}{suffix}, range {row['min_value']:.2f}{suffix} to {row['max_value']:.2f}{suffix}.</div>
                  <div class="metric-meta"><b>Coverage:</b> {row['n']}/{row['player_matches']} qualifying matches · Missing rate: {row['missing_rate']:.0%}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    downloads = st.columns(2)
    downloads[0].download_button(
        "Player correlations CSV",
        correlations.to_csv(index=False).encode("utf-8"),
        f"{project.slug}_player_npxgd_correlations.csv",
        "text/csv",
        width="stretch",
    )
    downloads[1].download_button(
        "Player analysis XLSX",
        _export_xlsx(joined, registry, correlations, "npxGD relationships"),
        f"{project.slug}_player_analysis.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    st.warning("Correlation is not causation. Use this to identify patterns for video review.")


def render_player_analysis(project: Project) -> None:
    """Render player import selection, filters, style and npxGD relationship modes."""
    player_imports = list_imports(project, data_level="player")
    team_imports = list_imports(project, data_level="team")
    if player_imports.empty:
        st.info("Import the Opta player workbook from Upload / Import first.")
        return
    player_labels = {
        row["import_id"]: f"{row['provider'].upper()} · {row['source_name']}"
        for _, row in player_imports.iterrows()
    }
    player_import_id = st.selectbox(
        "Player dataset", list(player_labels), format_func=player_labels.get
    )
    players, registry, quality = load_player_import(project, player_import_id)
    provider = str(players["provider"].iloc[0])
    matching_teams = team_imports.loc[team_imports["provider"] == provider]
    if matching_teams.empty:
        st.error(f"Import a matching {provider.upper()} team file so player rows have a team npxGD target.")
        return
    team_labels = {
        row["import_id"]: f"{row['provider'].upper()} · {row['source_name']}"
        for _, row in matching_teams.iterrows()
    }
    team_import_id = st.selectbox(
        "Team npxGD dataset", list(team_labels), format_func=team_labels.get
    )
    team_matches, _, _ = load_team_import(project, team_import_id)
    try:
        joined = join_player_rows_to_team_npxgd(players, team_matches)
    except ValueError as exc:
        st.error(str(exc))
        return

    st.markdown(f"## {project.team_name} · Player analysis")
    st.caption(
        "Player metrics come from Opta; the outcome is the matching Opta team npxGD. Unused substitutes remain auditable but never enter performance calculations."
    )
    cards = st.columns(4)
    cards[0].metric("Fixtures joined", joined["match_id"].nunique())
    cards[1].metric("Players", joined["player_name"].nunique())
    cards[2].metric("Participating rows", int(joined["appearance"].sum()))
    cards[3].metric("Unused rows excluded", int((~joined["appearance"]).sum()))
    with st.expander("Import quality", expanded=False):
        st.json(quality)

    positions = _position_editor(project, players)
    filtered, eligible, _, min_matches, min_total_minutes = _common_filters(joined, positions)
    st.caption(
        f"{len(filtered)} player-match appearances remain after match filters; {len(eligible)} players meet the total exposure thresholds."
    )
    if eligible.empty:
        st.info("No players meet the current minimum matches and minutes. Lower those thresholds.")
        return
    mode = st.segmented_control(
        "Analysis question",
        ["Relationship with team npxGD", "Style / output"],
        default="Relationship with team npxGD",
    )
    if mode == "Style / output":
        _render_style_mode(
            filtered,
            eligible,
            registry,
            min_matches=min_matches,
            min_total_minutes=min_total_minutes,
            project=project,
            joined=joined,
        )
    else:
        _render_relationship_mode(
            filtered,
            eligible,
            registry,
            min_matches=min_matches,
            min_total_minutes=min_total_minutes,
            project=project,
            joined=joined,
        )
