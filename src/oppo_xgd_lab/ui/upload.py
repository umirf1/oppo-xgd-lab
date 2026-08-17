"""Upload, validate and commit provider team files."""

from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from ..config import DEFAULT_PENALTY_XG
from ..ingest.detection import detect_provider
from ..ingest.opta import parse_opta_team_file
from ..ingest.wyscout import parse_wyscout_team_file
from ..models import Project
from ..storage import save_team_import, store_raw_upload


def render_upload(project: Project) -> None:
    """Render the provider-aware import workflow."""
    st.markdown("## Upload / Import")
    st.caption(
        "Choose the data company first. That controls the column meanings and how non-penalty xG is calculated."
    )
    provider_choice = st.segmented_control(
        "Provider",
        options=["Automatic", "Wyscout", "Opta"],
        default="Automatic",
    )
    uploaded = st.file_uploader(
        "Team match statistics",
        type=["xlsx", "xls", "csv", "json", "parquet"],
        help="Chunk 1 supports team-match files. Opta player files arrive in Chunk 2.",
    )
    if uploaded is None:
        st.info("Upload the Wyscout or Opta team workbook to preview its mapping and quality checks.")
        return

    suffix = Path(uploaded.name).suffix
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
            handle.write(uploaded.getbuffer())
            temp_path = Path(handle.name)
        detected_provider, data_level, note = detect_provider(temp_path)
        st.caption(note)
        provider = detected_provider if provider_choice == "Automatic" else provider_choice.casefold()
        if provider not in {"wyscout", "opta"}:
            st.error("Select Wyscout or Opta because the headers are not distinctive enough for safe detection.")
            return
        if data_level == "player":
            st.warning("This is an Opta player export. Player import is the next build chunk; use the team export here.")
            return

        penalty_value = DEFAULT_PENALTY_XG
        if provider == "wyscout":
            penalty_value = st.number_input(
                "Penalty xG estimate",
                min_value=0.5,
                max_value=1.0,
                value=DEFAULT_PENALTY_XG,
                step=0.01,
                help="Used only because this Wyscout aggregate file has xG and penalty attempts but no exact npxG field.",
            )
        with st.spinner("Reading and validating the match structure..."):
            result = (
                parse_wyscout_team_file(temp_path, team_name=project.team_name, penalty_xg_value=penalty_value)
                if provider == "wyscout"
                else parse_opta_team_file(temp_path, team_name=project.team_name)
            )
        result.matches["source_file"] = uploaded.name

        quality_columns = st.columns(4)
        quality_columns[0].metric("Provider", provider.upper())
        quality_columns[1].metric("Matches", result.quality.get("matches", 0))
        quality_columns[2].metric("Canonical metrics", len(result.registry))
        quality_columns[3].metric("npxG", "Exact" if provider == "opta" else "Estimated")

        with st.expander("Data-quality report", expanded=True):
            st.json(result.quality)
        preview_columns = [
            "match_date",
            "match_name",
            "team_name",
            "opponent_name",
            "venue",
            "xg_for",
            "xg_against",
            "npxgd",
        ]
        st.markdown("### Match preview")
        st.dataframe(
            result.matches[[column for column in preview_columns if column in result.matches]],
            width="stretch",
            hide_index=True,
        )
        st.markdown("### Metric mapping preview")
        st.dataframe(
            result.registry[
                ["source_name", "metric", "metric_type", "metric_category", "unit"]
            ],
            width="stretch",
            hide_index=True,
            height=320,
        )
        if st.button("Import validated file", type="primary", width="stretch"):
            raw_path = store_raw_upload(project, temp_path, uploaded.name)
            import_id = save_team_import(project, raw_path, uploaded.name, result)
            st.session_state.latest_import_id = import_id
            st.success("Imported. Open Team analysis from the sidebar.")
    except Exception as exc:  # Streamlit should present a useful error rather than a traceback.
        st.error(f"Import stopped safely: {exc}")
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
