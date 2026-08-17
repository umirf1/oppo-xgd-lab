"""Visual system shared by Streamlit pages."""

from __future__ import annotations

import streamlit as st


def apply_styles() -> None:
    """Apply the editorial football-workbench visual language."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,600;6..72,700&display=swap');
        :root {
          --ink: #102d2a;
          --paper: #f4f0e6;
          --muted: #66746e;
          --line: rgba(16,45,42,.16);
          --orange: #d9542b;
          --lime: #b8d63c;
          --blue: #3d7d88;
        }
        html, body, [class*="css"] { font-family: 'Manrope', sans-serif; color: var(--ink); }
        .stApp {
          background:
            radial-gradient(circle at 88% 3%, rgba(184,214,60,.20), transparent 25rem),
            linear-gradient(135deg, rgba(255,255,255,.62), transparent 42%),
            var(--paper);
        }
        h1, h2, h3 { font-family: 'Newsreader', serif !important; letter-spacing: -.025em; }
        h1 { font-size: clamp(2.8rem, 6vw, 5.8rem) !important; line-height: .9 !important; }
        h2 { font-size: 2.2rem !important; }
        [data-testid="stSidebar"] { background: #102d2a; border-right: 0; }
        [data-testid="stSidebar"] * { color: #f4f0e6; }
        [data-testid="stSidebar"] [data-baseweb="radio"] label {
          padding: .45rem .2rem; border-bottom: 1px solid rgba(244,240,230,.12);
        }
        .sidebar-kicker, .build-tag, .eyebrow, .stat-label {
          font-family: 'DM Mono', monospace; text-transform: uppercase; letter-spacing: .12em;
        }
        .sidebar-kicker { color: #b8d63c !important; font-size: .72rem; margin-bottom: 1.5rem; }
        .build-tag { color: #b8d63c !important; font-size: .66rem; margin-top: 2rem; }
        .brand-row { display:flex; align-items:center; justify-content:space-between; border-bottom:1px solid var(--line); padding:.7rem 0 1rem; margin-bottom:2.4rem; }
        .brand-mark { font-family:'Newsreader',serif; font-weight:700; font-size:1.6rem; }
        .brand-mark b { color:var(--orange); }
        .brand-note { font-family:'DM Mono',monospace; font-size:.68rem; color:var(--muted); letter-spacing:.08em; }
        .hero { max-width: 980px; padding: 1.3rem 0 2.2rem; }
        .eyebrow { color: var(--orange); font-size:.72rem; font-weight:600; }
        .hero h1 { margin:.4rem 0 1rem; }
        .hero p { max-width:720px; font-size:1.16rem; color:var(--muted); line-height:1.65; }
        .project-strip { display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--line); border:1px solid var(--line); margin:1.2rem 0 2rem; }
        .project-stat { background:rgba(244,240,230,.92); padding:1.1rem 1.2rem; min-height:100px; }
        .project-stat strong { font-family:'Newsreader',serif; display:block; font-size:1.5rem; margin-top:.5rem; }
        .stat-label { font-size:.62rem; color:var(--muted); }
        .roadmap-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:1rem; margin-top:1.5rem; }
        .roadmap-card { border:1px solid var(--line); padding:1.4rem; background:rgba(255,255,255,.34); min-height:210px; }
        .roadmap-card.active { border-top:5px solid var(--orange); }
        .roadmap-card span { font-family:'DM Mono',monospace; font-size:.66rem; color:var(--orange); }
        .roadmap-card h3 { font-size:1.55rem; margin:.8rem 0; }
        .roadmap-card p { color:var(--muted); line-height:1.55; }
        div[data-testid="stMetric"] { border-top:4px solid var(--ink); padding:1rem 0; }
        div[data-testid="stMetric"] label { font-family:'DM Mono',monospace; text-transform:uppercase; letter-spacing:.08em; }
        .metric-card { border-left:4px solid var(--orange); background:rgba(255,255,255,.42); padding:1rem 1.2rem; margin:.7rem 0; }
        .metric-card h4 { font-family:'DM Mono',monospace; margin:0 0 .55rem; font-size:.93rem; }
        .metric-meta { color:var(--muted); font-size:.85rem; margin:.25rem 0; }
        .direction { font-weight:700; color:var(--ink); margin:.65rem 0 .35rem; }
        .positive { color:#23735b; } .negative { color:#b13d26; }
        .stButton button, .stDownloadButton button { border-radius:0 !important; font-weight:700; border:1px solid var(--ink); }
        .stButton button[kind="primary"] { background:var(--orange); color:white; border-color:var(--orange); }
        [data-testid="stDataFrame"] { border:1px solid var(--line); }
        @media (max-width: 850px) {
          .project-strip, .roadmap-grid { grid-template-columns:1fr 1fr; }
          .brand-note { display:none; }
        }
        @media (max-width: 560px) { .project-strip, .roadmap-grid { grid-template-columns:1fr; } }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand() -> None:
    """Render the compact page masthead."""
    st.markdown(
        """
        <div class="brand-row">
          <div class="brand-mark">OPPO <b>xGD</b> Lab</div>
          <div class="brand-note">LOCAL-FIRST · PROVIDER-AWARE · VIDEO-LED</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
