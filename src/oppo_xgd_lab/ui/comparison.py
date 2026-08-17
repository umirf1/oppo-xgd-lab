"""Team and player comparison workspace."""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

from ..analysis import (
    build_performance_comparison,
    build_player_profile_comparison,
    build_team_relationship_comparison,
    build_team_style_comparison,
    calculate_correlations,
    calculate_player_correlations,
    eligible_players,
    filter_player_rows,
    join_player_rows_to_team_npxgd,
)
from ..models import Project
from ..projects import list_projects
from ..storage import (
    list_imports,
    load_player_import,
    load_player_positions,
    load_team_import,
)

TEAM_COLOURS = ["#111111", "#a8a8a8"]
PLAYER_COLOURS = ["#111111", "#555555", "#888888", "#b5b5b5", "#d5d5d5"]


def _chart_layout(chart: object, row_count: int) -> None:
    chart.update_layout(
        height=max(500, min(12000, row_count * 31 + 180)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 20, "r": 20, "t": 20, "b": 40},
        font={"family": "Instrument Sans", "color": "#111111"},
        legend_title_text="",
    )
    chart.update_xaxes(gridcolor="#e6e6e6", zeroline=False)
    chart.update_yaxes(gridcolor="rgba(0,0,0,0)")


def _xlsx_bytes(sheets: dict[str, pd.DataFrame]) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
    return buffer.getvalue()


def _team_source_catalogue(projects: list[Project]) -> list[dict[str, object]]:
    sources: list[dict[str, object]] = []
    for project in projects:
        for _, row in list_imports(project, data_level="team").iterrows():
            sources.append(
                {
                    "key": f"{project.slug}:{row['import_id']}",
                    "project": project,
                    "import_id": row["import_id"],
                    "provider": row["provider"],
                    "label": (
                        f"{project.team_name} · {project.season} · "
                        f"{str(row['provider']).upper()} · {row['source_name']}"
                    ),
                    "source_name": row["source_name"],
                }
            )
    return sources


def _filter_comparison(frame: pd.DataFrame, *, key: str) -> pd.DataFrame:
    controls = st.columns([1.1, 1.4, 1.5])
    types = sorted(frame["metric_type"].dropna().unique())
    selected_types = controls[0].multiselect(
        "Metric type", types, default=types, key=f"{key}_types"
    )
    categories = sorted(frame["metric_category"].dropna().unique())
    selected_categories = controls[1].multiselect(
        "Theme", categories, default=categories, key=f"{key}_categories"
    )
    search = controls[2].text_input(
        "Find a metric", placeholder="PPDA, duels, carries...", key=f"{key}_search"
    )
    output = frame.loc[
        frame["metric_type"].isin(selected_types)
        & frame["metric_category"].isin(selected_categories)
    ].copy()
    if search:
        output = output.loc[output["metric"].str.contains(search, case=False, regex=False)]
    return output


def _render_performance_overview(
    matches_a: pd.DataFrame,
    matches_b: pd.DataFrame,
    *,
    team_a: str,
    team_b: str,
) -> pd.DataFrame:
    performance = build_performance_comparison(
        matches_a, matches_b, team_a=team_a, team_b=team_b
    )
    st.markdown("### Performance level")
    st.caption(
        "Average non-penalty chance quality per match. npxG against is defensive output, so lower is better."
    )
    chart = px.bar(
        performance,
        x="label",
        y="mean_value",
        color="team",
        barmode="group",
        text_auto=".2f",
        color_discrete_sequence=TEAM_COLOURS,
        labels={"label": "", "mean_value": "Per-match average", "team": ""},
    )
    _chart_layout(chart, 8)
    chart.update_layout(height=410)
    st.plotly_chart(chart, width="stretch", key="performance_comparison_chart")
    return performance


def _relationship_sentence(row: pd.Series, team_column: str, team_name: str) -> str:
    value = float(row[team_column])
    direction = "better" if value >= 0 else "worse"
    return (
        f"{team_name}: higher {str(row['metric']).replace('_', ' ')} is associated with "
        f"{direction} npxGD (Pearson {value:+.2f})."
    )


def _render_team_relationship(
    matches_a: pd.DataFrame,
    registry_a: pd.DataFrame,
    matches_b: pd.DataFrame,
    registry_b: pd.DataFrame,
    *,
    team_a: str,
    team_b: str,
    performance: pd.DataFrame,
) -> None:
    min_available = min(len(matches_a), len(matches_b))
    if min_available < 5:
        st.info("At least five matches per dataset are required for relationship comparison.")
        return
    min_sample = st.slider(
        "Minimum valid matches", 5, min_available, min(10, min_available), key="compare_min_sample"
    )
    first = calculate_correlations(
        matches_a, registry_a, team_name=team_a, min_sample=min_sample
    )
    second = calculate_correlations(
        matches_b, registry_b, team_name=team_b, min_sample=min_sample
    )
    comparison = build_team_relationship_comparison(
        first, second, team_a=team_a, team_b=team_b
    )
    if comparison.empty:
        st.info("These datasets have no common canonical metrics that meet the current thresholds.")
        return
    display = _filter_comparison(comparison, key="team_relationship")
    sort_options = [
        f"{team_a}: relationship high to low",
        f"{team_b}: relationship high to low",
        "Strongest relationship",
        "Largest difference",
        "Theme",
        "Metric name",
    ]
    sort = st.selectbox("Sort metrics", sort_options, key="team_relationship_sort")
    if sort == sort_options[0]:
        display = display.sort_values("team_a_pearson", ascending=False)
    elif sort == sort_options[1]:
        display = display.sort_values("team_b_pearson", ascending=False)
    elif sort == "Strongest relationship":
        display = display.sort_values("strongest_relationship", ascending=False)
    elif sort == "Largest difference":
        display = display.reindex(display["relationship_gap"].abs().sort_values(ascending=False).index)
    elif sort == "Theme":
        display = display.sort_values(["metric_category", "metric"])
    else:
        display = display.sort_values("metric")
    limit = st.select_slider(
        "Metrics shown", [30, 60, 100, "All"], value=60, key="team_relationship_limit"
    )
    plotted = display if limit == "All" else display.head(int(limit))
    long = plotted.melt(
        id_vars=["metric"],
        value_vars=["team_a_pearson", "team_b_pearson"],
        var_name="team_key",
        value_name="pearson_corr",
    )
    long["team"] = long["team_key"].map(
        {"team_a_pearson": team_a, "team_b_pearson": team_b}
    )
    chart = px.bar(
        long,
        x="pearson_corr",
        y="metric",
        color="team",
        barmode="group",
        orientation="h",
        color_discrete_sequence=TEAM_COLOURS,
        labels={"pearson_corr": "Pearson relationship with npxGD", "metric": "", "team": ""},
    )
    chart.update_yaxes(categoryorder="array", categoryarray=plotted["metric"].tolist()[::-1])
    chart.add_vline(x=0, line_width=1, line_color="#111111")
    _chart_layout(chart, len(plotted))
    st.plotly_chart(chart, width="stretch", key="team_relationship_chart")

    if not display.empty:
        explained_metric = st.selectbox(
            "Explain a metric", display["metric"].tolist(), key="team_explain_metric"
        )
        row = display.loc[display["metric"] == explained_metric].iloc[0]
        st.markdown(
            f"**{_relationship_sentence(row, 'team_a_pearson', team_a)}**  \n"
            f"**{_relationship_sentence(row, 'team_b_pearson', team_b)}**"
        )
        if row["team_a_pearson"] * row["team_b_pearson"] < 0:
            st.caption(
                "The direction differs between the teams. Treat this as a team-specific hypothesis, not a universal football rule."
            )

    st.dataframe(display, width="stretch", hide_index=True, height=650)
    downloads = st.columns(3)
    downloads[0].download_button(
        "Comparison CSV",
        comparison.to_csv(index=False).encode("utf-8"),
        "team_npxgd_relationship_comparison.csv",
        "text/csv",
        width="stretch",
    )
    downloads[1].download_button(
        "Comparison XLSX",
        _xlsx_bytes({"Performance": performance, "Relationships": comparison}),
        "team_comparison.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    downloads[2].download_button(
        "Chart HTML",
        chart.to_html(include_plotlyjs="cdn").encode("utf-8"),
        "team_relationship_chart.html",
        "text/html",
        width="stretch",
    )


def _render_team_style(
    matches_a: pd.DataFrame,
    registry_a: pd.DataFrame,
    matches_b: pd.DataFrame,
    registry_b: pd.DataFrame,
    *,
    team_a: str,
    team_b: str,
    performance: pd.DataFrame,
) -> None:
    comparison = build_team_style_comparison(
        matches_a,
        registry_a,
        matches_b,
        registry_b,
        team_a=team_a,
        team_b=team_b,
    )
    if comparison.empty:
        st.info("These datasets have no common canonical metrics with compatible metric types.")
        return
    st.info(
        "The chart uses a pair index because counts, percentages and averages cannot share one raw axis. "
        "For each metric, the larger absolute team mean is 100. This is not a league percentile and does not mean better."
    )
    display = _filter_comparison(comparison, key="team_style")
    sort_options = [
        f"{team_a}: raw value high to low",
        f"{team_b}: raw value high to low",
        "Largest indexed gap",
        "Theme",
        "Metric name",
    ]
    sort = st.selectbox("Sort metrics", sort_options, key="team_style_sort")
    if sort == sort_options[0]:
        display = display.sort_values("team_a_mean", ascending=False)
    elif sort == sort_options[1]:
        display = display.sort_values("team_b_mean", ascending=False)
    elif sort == "Largest indexed gap":
        display = display.reindex(display["index_gap"].abs().sort_values(ascending=False).index)
    elif sort == "Theme":
        display = display.sort_values(["metric_category", "metric"])
    else:
        display = display.sort_values("metric")
    limit = st.select_slider(
        "Metrics shown", [30, 60, 100, "All"], value=60, key="team_style_limit"
    )
    plotted = display if limit == "All" else display.head(int(limit))
    long = plotted.melt(
        id_vars=["metric", "team_a_mean", "team_b_mean"],
        value_vars=["team_a_index", "team_b_index"],
        var_name="team_key",
        value_name="pair_index",
    )
    long["team"] = long["team_key"].map(
        {"team_a_index": team_a, "team_b_index": team_b}
    )
    long["raw_mean"] = long.apply(
        lambda row: row["team_a_mean"] if row["team_key"] == "team_a_index" else row["team_b_mean"],
        axis=1,
    )
    chart = px.bar(
        long,
        x="pair_index",
        y="metric",
        color="team",
        barmode="group",
        orientation="h",
        hover_data={"raw_mean": ":.2f", "pair_index": ":.1f"},
        color_discrete_sequence=TEAM_COLOURS,
        labels={"pair_index": "Within-pair index", "metric": "", "team": ""},
    )
    chart.update_yaxes(categoryorder="array", categoryarray=plotted["metric"].tolist()[::-1])
    _chart_layout(chart, len(plotted))
    st.plotly_chart(chart, width="stretch", key="team_style_chart")
    st.dataframe(display, width="stretch", hide_index=True, height=650)
    downloads = st.columns(3)
    downloads[0].download_button(
        "Style comparison CSV",
        comparison.to_csv(index=False).encode("utf-8"),
        "team_style_comparison.csv",
        "text/csv",
        width="stretch",
    )
    downloads[1].download_button(
        "Comparison XLSX",
        _xlsx_bytes({"Performance": performance, "Style": comparison}),
        "team_comparison.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    downloads[2].download_button(
        "Chart HTML",
        chart.to_html(include_plotlyjs="cdn").encode("utf-8"),
        "team_style_chart.html",
        "text/html",
        width="stretch",
    )


def _render_team_comparison(projects: list[Project]) -> None:
    sources = _team_source_catalogue(projects)
    if len(sources) < 2:
        st.info(
            "Import team data into a second project to compare teams. Two provider imports from one project also work for method checking."
        )
        return
    source_lookup = {str(source["key"]): source for source in sources}
    labels = {str(source["key"]): str(source["label"]) for source in sources}
    selectors = st.columns(2)
    key_a = selectors[0].selectbox("Team A dataset", list(labels), format_func=labels.get)
    alternatives = [key for key in labels if key != key_a]
    key_b = selectors[1].selectbox(
        "Team B dataset", alternatives, format_func=labels.get, key="team_b_dataset"
    )
    source_a = source_lookup[key_a]
    source_b = source_lookup[key_b]
    project_a = source_a["project"]
    project_b = source_b["project"]
    matches_a, registry_a, _ = load_team_import(project_a, str(source_a["import_id"]))
    matches_b, registry_b, _ = load_team_import(project_b, str(source_b["import_id"]))
    team_a = str(project_a.team_name)
    team_b = str(project_b.team_name)
    provider_a = str(source_a["provider"]).upper()
    provider_b = str(source_b["provider"]).upper()
    if team_a == team_b:
        team_a = f"{team_a} ({provider_a})"
        team_b = f"{team_b} ({provider_b})"

    cards = st.columns(4)
    cards[0].metric("Team A", team_a, provider_a)
    cards[1].metric("A matches", len(matches_a))
    cards[2].metric("Team B", team_b, provider_b)
    cards[3].metric("B matches", len(matches_b))
    if provider_a != provider_b:
        st.warning(
            "Cross-provider comparison is restricted to matching canonical names and metric types. "
            "Wyscout and Opta event definitions can still differ, so verify the displayed definitions before treating values as equivalent."
        )
    performance = _render_performance_overview(
        matches_a, matches_b, team_a=team_a, team_b=team_b
    )
    st.markdown("### Metric comparison")
    mode = st.segmented_control(
        "Analysis question",
        ["Relationship with npxGD", "Raw style level"],
        default="Relationship with npxGD",
        key="team_comparison_mode",
    )
    if mode == "Raw style level":
        _render_team_style(
            matches_a,
            registry_a,
            matches_b,
            registry_b,
            team_a=team_a,
            team_b=team_b,
            performance=performance,
        )
    else:
        _render_team_relationship(
            matches_a,
            registry_a,
            matches_b,
            registry_b,
            team_a=team_a,
            team_b=team_b,
            performance=performance,
        )


def _player_project_options(projects: list[Project]) -> list[Project]:
    return [project for project in projects if not list_imports(project, data_level="player").empty]


def _render_player_comparison(projects: list[Project]) -> None:
    options = _player_project_options(projects)
    if not options:
        st.info("Import an Opta player file to compare players.")
        return
    project_labels = {project.slug: f"{project.team_name} · {project.season}" for project in options}
    slug = st.selectbox("Player project", list(project_labels), format_func=project_labels.get)
    project = next(project for project in options if project.slug == slug)
    player_imports = list_imports(project, data_level="player")
    player_labels = {
        row["import_id"]: f"{str(row['provider']).upper()} · {row['source_name']}"
        for _, row in player_imports.iterrows()
    }
    player_id = st.selectbox("Player dataset", list(player_labels), format_func=player_labels.get)
    players, registry, _ = load_player_import(project, player_id)
    provider = str(players["provider"].iloc[0])
    teams = list_imports(project, data_level="team")
    teams = teams.loc[teams["provider"] == provider]
    if teams.empty:
        st.error(f"Import matching {provider.upper()} team data to provide the npxGD target.")
        return
    team_labels = {
        row["import_id"]: f"{str(row['provider']).upper()} · {row['source_name']}"
        for _, row in teams.iterrows()
    }
    team_id = st.selectbox("Team npxGD dataset", list(team_labels), format_func=team_labels.get)
    team_matches, _, _ = load_team_import(project, team_id)
    joined = join_player_rows_to_team_npxgd(players, team_matches)
    positions = load_player_positions(project, players["player_name"].unique().tolist())

    filters = st.columns(3)
    min_match_minutes = filters[0].slider("Minutes in each match", 1, 90, 30, key="compare_minutes")
    min_matches = filters[1].slider("Minimum matches", 3, 30, 8, key="compare_matches")
    maximum_minutes = int(joined.groupby("player_name")["minutes_played"].sum().max())
    min_total_minutes = filters[2].slider(
        "Minimum total minutes", 0, maximum_minutes, min(450, maximum_minutes), 90,
        key="compare_total_minutes",
    )
    filtered = filter_player_rows(
        joined, positions, min_match_minutes=min_match_minutes, position_groups=None
    )
    eligible = eligible_players(
        filtered, min_matches=min_matches, min_total_minutes=min_total_minutes
    )
    if len(eligible) < 2:
        st.info("At least two players must meet the exposure thresholds. Lower the filters.")
        return
    selected = st.multiselect(
        "Players to compare",
        eligible["player_name"].tolist(),
        default=eligible["player_name"].head(2).tolist(),
        max_selections=5,
    )
    if len(selected) < 2:
        st.info("Select at least two players.")
        return
    lens = st.segmented_control(
        "Value lens", ["Per 90", "Raw per appearance"], default="Per 90", key="compare_player_lens"
    )
    mode = st.segmented_control(
        "Analysis question",
        ["Style / output", "Relationship with team npxGD"],
        default="Style / output",
        key="player_comparison_mode",
    )
    if mode == "Style / output":
        profile = build_player_profile_comparison(
            filtered, registry, selected, lens=lens
        )
        profile = _filter_comparison(profile, key="player_style")
        available_metrics = profile["metric"].drop_duplicates().tolist()
        metrics = st.multiselect(
            "Metrics in profile", available_metrics, default=available_metrics[:12]
        )
        plotted = profile.loc[profile["metric"].isin(metrics)]
        st.info(
            "Each metric is indexed to the highest absolute mean among the selected players. "
            "This supports profile comparison across different units; it is not a squad or league percentile."
        )
        chart = px.bar(
            plotted,
            x="selection_index",
            y="metric",
            color="player_name",
            barmode="group",
            orientation="h",
            hover_data={"mean_value": ":.2f", "metric_type": True},
            color_discrete_sequence=PLAYER_COLOURS,
            labels={"selection_index": "Within-selection index", "metric": "", "player_name": ""},
        )
        _chart_layout(chart, len(metrics))
        st.plotly_chart(chart, width="stretch", key="player_style_comparison_chart")
        results = profile
    else:
        results = calculate_player_correlations(
            filtered,
            registry,
            selected,
            lens=lens,
            min_matches=min_matches,
            min_total_minutes=min_total_minutes,
        )
        if results.empty:
            st.info("No varying player metrics meet the current thresholds.")
            return
        results = _filter_comparison(results, key="player_relationship")
        metrics = st.multiselect(
            "Metrics in chart",
            results["metric"].drop_duplicates().tolist(),
            default=results["metric"].drop_duplicates().head(20).tolist(),
            key="player_relationship_metrics",
        )
        plotted = results.loc[results["metric"].isin(metrics)]
        chart = px.bar(
            plotted,
            x="pearson_corr",
            y="metric",
            color="player_name",
            barmode="group",
            orientation="h",
            color_discrete_sequence=PLAYER_COLOURS,
            labels={"pearson_corr": "Relationship with team npxGD", "metric": "", "player_name": ""},
        )
        chart.add_vline(x=0, line_width=1, line_color="#111111")
        _chart_layout(chart, len(metrics))
        st.plotly_chart(chart, width="stretch", key="player_relationship_comparison_chart")
        st.warning(
            "These are separate match relationships for each player, not proof that a player caused the team npxGD result."
        )
    st.dataframe(results, width="stretch", hide_index=True, height=650)
    downloads = st.columns(2)
    downloads[0].download_button(
        "Player comparison CSV",
        results.to_csv(index=False).encode("utf-8"),
        "player_comparison.csv",
        "text/csv",
        width="stretch",
    )
    downloads[1].download_button(
        "Player comparison XLSX",
        _xlsx_bytes({"Player comparison": results}),
        "player_comparison.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )


def render_comparison() -> None:
    """Render team and player comparison tabs across local projects."""
    st.markdown("## Comparison studio")
    st.caption(
        "Compare performance, style and npxGD relationships as separate questions. Raw data remains provider-specific."
    )
    projects = list_projects()
    team_tab, player_tab = st.tabs(["Teams", "Players"])
    with team_tab:
        _render_team_comparison(projects)
    with player_tab:
        _render_player_comparison(projects)
