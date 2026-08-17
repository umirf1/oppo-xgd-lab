"""Team npxGD relationship analysis page."""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

from ..analysis import calculate_correlations, correlation_stability, generate_team_summary
from ..models import Project
from ..storage import list_imports, load_team_import


def _format_observed(row: pd.Series) -> str:
    suffix = "%" if row["metric_type"] in {"success_rate", "share"} else ""
    return (
        f"mean {row['mean_value']:.2f}{suffix}, median {row['median_value']:.2f}{suffix}, "
        f"range {row['min_value']:.2f}{suffix} to {row['max_value']:.2f}{suffix}"
    )


def _xlsx_bytes(matches: pd.DataFrame, correlations: pd.DataFrame, summary: str) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        matches.to_excel(writer, sheet_name="Cleaned matches", index=False)
        correlations.to_excel(writer, sheet_name="Correlations", index=False)
        pd.DataFrame({"summary_markdown": summary.splitlines()}).to_excel(
            writer, sheet_name="Summary", index=False
        )
    return buffer.getvalue()


def render_team_analysis(project: Project) -> None:
    """Render controls, charts, results and exports for one team import."""
    imports = list_imports(project)
    if imports.empty:
        st.info("Import a team file first. Nothing has been assumed or preloaded.")
        return
    labels = {
        row["import_id"]: f"{row['provider'].upper()} · {row['source_name']} · {row['created_at']}"
        for _, row in imports.iterrows()
    }
    import_id = st.selectbox("Analysis dataset", list(labels), format_func=labels.get)
    matches, registry, quality = load_team_import(project, import_id)
    provider = str(matches["provider"].iloc[0]).upper()

    st.markdown(f"## {project.team_name} · Team analysis")
    st.caption(f"{provider} target · {quality.get('npxg_method', '')}")
    cards = st.columns(4)
    cards[0].metric("Matches", len(matches))
    cards[1].metric("Average npxGD", f"{matches['npxgd'].mean():+.2f}")
    cards[2].metric("Average npxG for", f"{matches['npxg_for'].mean():.2f}")
    cards[3].metric("Average npxG against", f"{matches['npxg_against'].mean():.2f}")

    with st.expander("Analysis thresholds", expanded=False):
        controls = st.columns(2)
        min_sample = controls[0].slider("Minimum valid matches", 5, len(matches), min(10, len(matches)))
        max_missing = controls[1].slider("Maximum missing rate", 0.0, 0.8, 0.35, 0.05)
        st.caption(
            "Missing rate means the percentage of match rows where that metric has no value. A real zero is not missing."
        )
    correlations = calculate_correlations(
        matches,
        registry,
        team_name=project.team_name,
        min_sample=min_sample,
        max_missing_rate=max_missing,
    )
    if correlations.empty:
        st.warning("No metrics meet the current thresholds.")
        return

    filters = st.columns([1.1, 1.2, 1.4, 1.5])
    sign = filters[0].selectbox("Direction", ["All", "Positive only", "Negative only"])
    available_types = sorted(correlations["metric_type"].unique())
    metric_types = filters[1].multiselect("Metric type", available_types, default=available_types)
    available_categories = sorted(correlations["metric_category"].unique())
    categories = filters[2].multiselect("Theme", available_categories, default=available_categories)
    sort_by = filters[3].selectbox(
        "Sort",
        [
            "Strongest relationship",
            "Pearson: high to low",
            "Pearson: low to high",
            "Spearman: high to low",
            "Metric name",
        ],
    )
    filtered = correlations.loc[
        correlations["metric_type"].isin(metric_types)
        & correlations["metric_category"].isin(categories)
    ].copy()
    if sign == "Positive only":
        filtered = filtered.loc[filtered["pearson_corr"] > 0]
    elif sign == "Negative only":
        filtered = filtered.loc[filtered["pearson_corr"] < 0]
    sort_rules = {
        "Strongest relationship": ("abs_pearson", False),
        "Pearson: high to low": ("pearson_corr", False),
        "Pearson: low to high": ("pearson_corr", True),
        "Spearman: high to low": ("spearman_corr", False),
        "Metric name": ("metric", True),
    }
    column, ascending = sort_rules[sort_by]
    filtered = filtered.sort_values(column, ascending=ascending)
    search = st.text_input("Find a metric", placeholder="PPDA, defensive duels, progressive passes...")
    if search:
        filtered = filtered.loc[filtered["metric"].str.contains(search, case=False, regex=False)]

    st.markdown(f"### Relationship chart · {len(filtered)} metrics")
    chart_limit = st.select_slider("Metrics shown in chart", options=[30, 60, 100, "All"], value=30)
    chart_data = filtered if chart_limit == "All" else filtered.head(int(chart_limit))
    chart_data = chart_data.sort_values("pearson_corr")
    chart = px.bar(
        chart_data,
        x="pearson_corr",
        y="metric",
        orientation="h",
        color="pearson_corr",
        color_continuous_scale=[[0, "#b5b5b5"], [0.5, "#eeeeee"], [1, "#111111"]],
        color_continuous_midpoint=0,
        hover_data={
            "spearman_corr": ":.3f",
            "metric_type": True,
            "metric_category": True,
            "n": True,
            "mean_value": ":.2f",
            "pearson_corr": ":.3f",
        },
        labels={"pearson_corr": "Pearson relationship with npxGD", "metric": ""},
    )
    chart.update_layout(
        height=max(520, min(10000, 29 * len(chart_data) + 170)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
        margin={"l": 20, "r": 20, "t": 25, "b": 30},
        font={"family": "Instrument Sans", "color": "#111111"},
    )
    chart.add_vline(x=0, line_width=1, line_color="#111111")
    st.plotly_chart(chart, width="stretch")

    summary = generate_team_summary(
        project.team_name,
        correlations,
        match_count=len(matches),
        npxg_method=str(quality.get("npxg_method", "")),
    )
    table_tab, list_tab, summary_tab, stability_tab = st.tabs(
        ["Sortable table", "Detailed list", "Summary", "Stability check"]
    )
    with table_tab:
        st.dataframe(
            filtered[
                [
                    "metric",
                    "pearson_corr",
                    "spearman_corr",
                    "n",
                    "p_value",
                    "q_value",
                    "metric_type",
                    "metric_category",
                    "analysis_group",
                    "confidence",
                    "mean_value",
                    "missing_rate",
                ]
            ],
            width="stretch",
            hide_index=True,
            height=720,
            column_config={
                "pearson_corr": st.column_config.NumberColumn(format="%.3f"),
                "spearman_corr": st.column_config.NumberColumn(format="%.3f"),
                "p_value": st.column_config.NumberColumn(format="%.4f"),
                "q_value": st.column_config.NumberColumn(format="%.4f"),
                "mean_value": st.column_config.NumberColumn(format="%.2f"),
                "missing_rate": st.column_config.NumberColumn(format="percent"),
            },
        )
    with list_tab:
        st.caption(
            "Observed values describe the actual provider metric across matches. Coverage shows valid rows used; missing does not mean zero."
        )
        for _, row in filtered.iterrows():
            sign_class = "positive" if row["pearson_corr"] >= 0 else "negative"
            st.markdown(
                f"""
                <div class="metric-card">
                  <h4>{row['metric']}</h4>
                  <div class="metric-meta"><span class="{sign_class}">Pearson: {row['pearson_corr']:+.2f}</span> · Spearman: {row['spearman_corr']:+.2f} · Type: {row['metric_type']} · Theme: {row['metric_category']} · n: {row['n']} · Confidence: {row['confidence']}</div>
                  <div class="metric-meta"><b>Definition:</b> {row['definition']}</div>
                  <div class="metric-meta"><b>Source:</b> <a href="{row['definition_url']}" target="_blank">Provider glossary</a></div>
                  <div class="direction">{row['direction']}</div>
                  <div>{row['interpretation']}</div>
                  <div class="metric-meta"><b>Observed:</b> {_format_observed(row)}.</div>
                  <div class="metric-meta"><b>Coverage:</b> {row['n']}/{len(matches)} rows used · Missing rows: {row['missing_rows']} · Missing rate: {row['missing_rate']:.0%}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    with summary_tab:
        st.markdown(summary)
    with stability_tab:
        st.caption(
            "Bootstrap resampling asks whether the relationship keeps its direction in repeated versions of this sample. Leave-one-out checks whether one match drives it."
        )
        stability_metric = st.selectbox(
            "Metric to stress-test",
            correlations["metric"].tolist(),
            key="stability_metric",
        )
        iterations = st.select_slider(
            "Bootstrap iterations", [250, 500, 1000, 2000], value=500
        )
        stability, distribution = correlation_stability(
            matches, stability_metric, iterations=iterations
        )
        stability_cards = st.columns(4)
        stability_cards[0].metric("Observed Pearson", f"{stability['observed_corr']:+.2f}")
        stability_cards[1].metric(
            "95% bootstrap interval", f"{stability['ci_low']:+.2f} to {stability['ci_high']:+.2f}"
        )
        stability_cards[2].metric("Same-sign resamples", f"{stability['sign_consistency']:.0%}")
        stability_cards[3].metric("Assessment", str(stability["rating"]).title())
        distribution_chart = px.histogram(
            distribution,
            x="pearson_corr",
            nbins=32,
            color_discrete_sequence=["#222222"],
            labels={"pearson_corr": "Bootstrap Pearson correlation"},
        )
        distribution_chart.add_vline(
            x=float(stability["observed_corr"]), line_width=2, line_color="#777777"
        )
        distribution_chart.add_vline(x=0, line_width=1, line_dash="dot", line_color="#111111")
        distribution_chart.update_layout(
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            margin={"l": 20, "r": 20, "t": 20, "b": 30},
        )
        st.plotly_chart(distribution_chart, width="stretch")
        st.markdown(
            f"**Leave-one-out range:** {stability['loo_min']:+.2f} to {stability['loo_max']:+.2f}. "
            f"The largest change after removing one match is {stability['loo_max_change']:.2f}."
        )
        st.caption(
            "Stable means the 95% bootstrap interval excludes zero and at least 90% of resamples retain the observed direction. It still does not establish causality."
        )
        st.download_button(
            "Bootstrap samples CSV",
            distribution.to_csv(index=False).encode("utf-8"),
            f"{project.slug}_{stability_metric}_stability.csv",
            "text/csv",
        )

    st.markdown("### Export this analysis")
    downloads = st.columns(4)
    downloads[0].download_button(
        "Cleaned matches CSV",
        matches.to_csv(index=False).encode("utf-8"),
        f"{project.slug}_{provider.casefold()}_matches.csv",
        "text/csv",
        width="stretch",
    )
    downloads[1].download_button(
        "Correlations CSV",
        correlations.to_csv(index=False).encode("utf-8"),
        f"{project.slug}_{provider.casefold()}_correlations.csv",
        "text/csv",
        width="stretch",
    )
    downloads[2].download_button(
        "Complete XLSX",
        _xlsx_bytes(matches, correlations, summary),
        f"{project.slug}_{provider.casefold()}_analysis.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    downloads[3].download_button(
        "Chart HTML",
        chart.to_html(include_plotlyjs="cdn").encode("utf-8"),
        f"{project.slug}_{provider.casefold()}_chart.html",
        "text/html",
        width="stretch",
    )
