"""Project dashboard page."""

from __future__ import annotations

import streamlit as st

from ..models import Project
from ..projects import create_project, list_projects
from ..storage import list_imports


def render_home(project: Project | None) -> None:
    """Render project creation and the current workspace snapshot."""
    st.markdown(
        """
        <section class="hero">
          <div class="eyebrow">Football analysis without hidden assumptions</div>
          <h1>Turn match exports<br>into questions.</h1>
          <p>Import Wyscout or Opta data, separate style from performance, and inspect which tactical actions move with non-penalty xG difference. Definitions, raw values, sample sizes and limitations remain visible.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )
    if project is not None:
        imports = list_imports(project)
        provider = imports.iloc[0]["provider"].upper() if not imports.empty else "NOT IMPORTED"
        st.markdown(
            f"""
            <div class="project-strip">
              <div class="project-stat"><span class="stat-label">Active team</span><strong>{project.team_name}</strong></div>
              <div class="project-stat"><span class="stat-label">Season</span><strong>{project.season}</strong></div>
              <div class="project-stat"><span class="stat-label">Scope</span><strong>{project.competition or 'All competitions'}</strong></div>
              <div class="project-stat"><span class="stat-label">Latest provider</span><strong>{provider}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="section-label">Workflow</div>
        <div class="workflow-grid">
          <div class="workflow-step"><span>01</span><h3>Create a project</h3><p>One local workspace per team and season.</p></div>
          <div class="workflow-step"><span>02</span><h3>Import provider data</h3><p>Validate team or player exports before storage.</p></div>
          <div class="workflow-step"><span>03</span><h3>Analyse relationships</h3><p>Inspect direction, raw values and stability.</p></div>
          <div class="workflow-step"><span>04</span><h3>Compare and report</h3><p>Separate performance, style and npxGD effects.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Create a new project", expanded=project is None):
        with st.form("create_project"):
            columns = st.columns(3)
            team_name = columns[0].text_input("Team name", placeholder="Arsenal")
            season = columns[1].text_input("Season", placeholder="2025-26")
            competition = columns[2].text_input("Competition scope", placeholder="Premier League")
            submitted = st.form_submit_button("Create project", type="primary")
        if submitted:
            if not team_name.strip() or not season.strip():
                st.error("Team name and season are required.")
            else:
                created = create_project(team_name, season, competition)
                st.session_state.active_project_slug = created.slug
                st.success(f"Created {created.team_name} · {created.season}.")
                st.rerun()

    projects = list_projects()
    if projects:
        st.caption(f"{len(projects)} local project{'s' if len(projects) != 1 else ''} available. Raw files are not published to Git.")
