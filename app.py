"""Streamlit entry point for OPPO xGD Lab."""

from __future__ import annotations

import streamlit as st

from src.oppo_xgd_lab.projects import get_project, list_projects
from src.oppo_xgd_lab.ui.comparison import render_comparison
from src.oppo_xgd_lab.ui.home import render_home
from src.oppo_xgd_lab.ui.method import render_method
from src.oppo_xgd_lab.ui.player_analysis import render_player_analysis
from src.oppo_xgd_lab.ui.reports import render_reports
from src.oppo_xgd_lab.ui.styles import apply_styles, render_brand
from src.oppo_xgd_lab.ui.team_analysis import render_team_analysis
from src.oppo_xgd_lab.ui.upload import render_upload

st.set_page_config(
    page_title="OPPO xGD Lab",
    page_icon="◼",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    apply_styles()
    projects = list_projects()
    if "active_project_slug" not in st.session_state and projects:
        st.session_state.active_project_slug = projects[0].slug

    with st.sidebar:
        st.markdown('<p class="sidebar-kicker">OPPO / ANALYSIS WORKBENCH</p>', unsafe_allow_html=True)
        page = st.radio(
            "Workspace",
            [
                "Overview",
                "Import data",
                "Team analysis",
                "Player analysis",
                "Compare",
                "Reports",
                "Method",
            ],
            label_visibility="collapsed",
        )
        st.divider()
        if projects:
            labels = {project.slug: f"{project.team_name} · {project.season}" for project in projects}
            selected = st.selectbox(
                "Active project",
                options=list(labels),
                format_func=labels.get,
                index=list(labels).index(st.session_state.active_project_slug)
                if st.session_state.active_project_slug in labels
                else 0,
            )
            st.session_state.active_project_slug = selected
        else:
            st.caption("Create your first project from the dashboard.")
        st.markdown('<p class="build-tag">RELEASE 1.0 · COMPLETE</p>', unsafe_allow_html=True)

    render_brand()
    project = get_project(st.session_state.get("active_project_slug", ""))
    if page == "Overview":
        render_home(project)
    elif page == "Import data":
        if project is None:
            st.info("Create a project first. It gives the upload a team, season and local storage location.")
        else:
            render_upload(project)
    elif page == "Team analysis":
        if project is None:
            st.info("Create a project and import a team file first.")
        else:
            render_team_analysis(project)
    elif page == "Player analysis":
        if project is None:
            st.info("Create a project and import matching Opta team and player files first.")
        else:
            render_player_analysis(project)
    elif page == "Compare":
        render_comparison()
    elif page == "Reports":
        if project is None:
            st.info("Create a project and import team data first.")
        else:
            render_reports(project)
    else:
        render_method()


if __name__ == "__main__":
    main()
