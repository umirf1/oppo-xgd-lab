"""Consolidated deterministic report workspace."""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from ..analysis import (
    build_report_html,
    build_report_svg,
    build_report_zip,
    calculate_correlations,
    generate_team_summary,
)
from ..models import Project
from ..storage import list_imports, load_team_import


def _xlsx_bytes(matches: pd.DataFrame, correlations: pd.DataFrame, summary: str) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        matches.to_excel(writer, sheet_name="Cleaned matches", index=False)
        correlations.to_excel(writer, sheet_name="Correlations", index=False)
        pd.DataFrame({"summary": summary.splitlines()}).to_excel(
            writer, sheet_name="Summary", index=False
        )
    return buffer.getvalue()


def render_reports(project: Project) -> None:
    """Render an analyst-ready report preview and export package."""
    st.markdown("## Reports")
    st.caption(
        "Create a reproducible local report from one validated team dataset. No language model is used."
    )
    imports = list_imports(project, data_level="team")
    if imports.empty:
        st.info("Import a team dataset before creating a report.")
        return
    labels = {
        row["import_id"]: f"{str(row['provider']).upper()} · {row['source_name']}"
        for _, row in imports.iterrows()
    }
    import_id = st.selectbox("Report dataset", list(labels), format_func=labels.get)
    matches, registry, quality = load_team_import(project, import_id)
    provider = str(matches["provider"].iloc[0])
    if len(matches) < 5:
        st.info("At least five matches are required to create a correlation report.")
        return
    controls = st.columns(2)
    min_sample = controls[0].slider(
        "Minimum valid matches", 5, len(matches), min(10, len(matches)), key="report_min_sample"
    )
    max_missing = controls[1].slider(
        "Maximum missing rate", 0.0, 0.8, 0.35, 0.05, key="report_missing"
    )
    correlations = calculate_correlations(
        matches,
        registry,
        team_name=project.team_name,
        min_sample=min_sample,
        max_missing_rate=max_missing,
    )
    if correlations.empty:
        st.info("No metrics meet the report thresholds.")
        return
    npxg_method = str(quality.get("npxg_method", ""))
    summary = generate_team_summary(
        project.team_name,
        correlations,
        match_count=len(matches),
        npxg_method=npxg_method,
    )
    report_html = build_report_html(
        project.team_name,
        provider,
        correlations,
        summary,
        match_count=len(matches),
        npxg_method=npxg_method,
    )
    report_svg = build_report_svg(
        project.team_name, provider, correlations, match_count=len(matches)
    )
    workbook = _xlsx_bytes(matches, correlations, summary)
    files = {
        "summary.md": summary.encode("utf-8"),
        "report.html": report_html.encode("utf-8"),
        "report_image.svg": report_svg,
        "cleaned_matches.csv": matches.to_csv(index=False).encode("utf-8"),
        "correlations.csv": correlations.to_csv(index=False).encode("utf-8"),
        "analysis.xlsx": workbook,
    }
    bundle = build_report_zip(files)

    cards = st.columns(4)
    cards[0].metric("Matches", len(matches))
    cards[1].metric("Metrics", len(correlations))
    cards[2].metric("High confidence", int((correlations["confidence"] == "high").sum()))
    cards[3].metric("Provider", provider.upper())
    summary_tab, evidence_tab = st.tabs(["Report preview", "Evidence table"])
    with summary_tab:
        st.markdown(summary)
    with evidence_tab:
        st.dataframe(correlations, width="stretch", hide_index=True, height=700)

    st.markdown("### Export report")
    downloads = st.columns(4)
    downloads[0].download_button(
        "Complete ZIP",
        bundle,
        f"{project.slug}_{provider}_report.zip",
        "application/zip",
        type="primary",
        width="stretch",
    )
    downloads[1].download_button(
        "Report HTML",
        report_html.encode("utf-8"),
        f"{project.slug}_{provider}_report.html",
        "text/html",
        width="stretch",
    )
    downloads[2].download_button(
        "Report image SVG",
        report_svg,
        f"{project.slug}_{provider}_report.svg",
        "image/svg+xml",
        width="stretch",
    )
    downloads[3].download_button(
        "Analysis XLSX",
        workbook,
        f"{project.slug}_{provider}_analysis.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    if st.button("Save latest report in this project", width="stretch"):
        destination = project.path / "reports" / f"{provider}_latest_report.zip"
        destination.write_bytes(bundle)
        st.success(f"Saved locally to {destination}")
