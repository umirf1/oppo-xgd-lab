"""Minimal monochrome visual system shared by every Streamlit page."""

from __future__ import annotations

import streamlit as st


def apply_styles() -> None:
    """Apply a restrained, high-density analyst interface."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Instrument+Sans:wdth,wght@75..100,400..700&display=swap');
        :root {
          --black: #111111;
          --graphite: #303030;
          --mid: #707070;
          --soft: #a8a8a8;
          --line: #dddddd;
          --wash: #f5f5f5;
          --white: #ffffff;
        }
        html, body, [class*="css"] {
          font-family: 'Instrument Sans', sans-serif;
          color: var(--black);
        }
        .stApp {
          background:
            linear-gradient(rgba(0,0,0,.018) 1px, transparent 1px),
            linear-gradient(90deg, rgba(0,0,0,.018) 1px, transparent 1px),
            var(--white);
          background-size: 32px 32px;
        }
        .block-container { max-width: 1500px; padding-top: 1.6rem; padding-bottom: 5rem; }
        h1, h2, h3, h4 { font-family: 'Instrument Sans', sans-serif !important; color:var(--black); }
        h1 { font-size: clamp(2.7rem, 6vw, 5.6rem) !important; line-height:.92 !important; letter-spacing:-.065em !important; font-weight:650 !important; }
        h2 { font-size:2rem !important; letter-spacing:-.035em !important; font-weight:650 !important; }
        h3 { font-size:1.15rem !important; letter-spacing:-.015em !important; margin-top:2rem !important; }
        p { line-height:1.55; }
        [data-testid="stSidebar"] { background:var(--white); border-right:1px solid var(--line); }
        [data-testid="stSidebar"] [data-baseweb="radio"] { gap:.1rem; }
        [data-testid="stSidebar"] [data-baseweb="radio"] label {
          padding:.52rem .1rem; border-bottom:1px solid #eeeeee;
        }
        [data-testid="stSidebar"] [data-baseweb="radio"] label p { font-weight:560; }
        [data-testid="stSidebar"] hr { border-color:var(--line); }
        .sidebar-kicker, .build-tag, .eyebrow, .stat-label, .section-label {
          font-family:'IBM Plex Mono',monospace; text-transform:uppercase; letter-spacing:.11em;
        }
        .sidebar-kicker { color:var(--black); font-size:.68rem; font-weight:500; margin-bottom:1.3rem; }
        .build-tag { color:var(--mid); font-size:.62rem; margin-top:2rem; }
        .brand-row { display:flex; align-items:center; justify-content:space-between; border-bottom:1px solid var(--black); padding:.2rem 0 1rem; margin-bottom:2.8rem; }
        .brand-mark { font-weight:700; font-size:1.25rem; letter-spacing:-.04em; }
        .brand-mark b { font-weight:400; color:var(--mid); }
        .brand-note { font-family:'IBM Plex Mono',monospace; font-size:.62rem; color:var(--mid); letter-spacing:.08em; }
        .hero { max-width:1050px; padding:1.5rem 0 2.8rem; }
        .eyebrow { color:var(--mid); font-size:.66rem; font-weight:500; }
        .hero h1 { margin:.55rem 0 1.4rem; }
        .hero p { max-width:720px; font-size:1.08rem; color:var(--mid); }
        .project-strip { display:grid; grid-template-columns:repeat(4,1fr); gap:0; border:1px solid var(--black); margin:1rem 0 2.5rem; }
        .project-stat { background:var(--white); padding:1rem 1.1rem; min-height:92px; border-right:1px solid var(--line); }
        .project-stat:last-child { border-right:0; }
        .project-stat strong { display:block; font-size:1.25rem; margin-top:.55rem; letter-spacing:-.025em; }
        .stat-label, .section-label { font-size:.6rem; color:var(--mid); }
        .workflow-grid { display:grid; grid-template-columns:repeat(4,1fr); border-top:1px solid var(--black); border-bottom:1px solid var(--black); margin:1.3rem 0 2.5rem; }
        .workflow-step { padding:1.2rem; border-right:1px solid var(--line); min-height:150px; }
        .workflow-step:last-child { border-right:0; }
        .workflow-step span { font-family:'IBM Plex Mono',monospace; font-size:.62rem; color:var(--mid); }
        .workflow-step h3 { margin:.8rem 0 .45rem !important; font-size:1rem !important; }
        .workflow-step p { color:var(--mid); font-size:.86rem; }
        .method-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:1px; background:var(--line); border:1px solid var(--line); margin-top:1.5rem; }
        .method-card { background:var(--white); padding:1.4rem; min-height:190px; }
        .method-card span { font-family:'IBM Plex Mono',monospace; font-size:.62rem; color:var(--mid); }
        .method-card h3 { margin:.8rem 0 !important; }
        .method-card p { color:var(--mid); font-size:.88rem; }
        div[data-testid="stMetric"] { background:var(--white); border-top:2px solid var(--black); padding:.85rem .15rem; }
        div[data-testid="stMetric"] label { font-family:'IBM Plex Mono',monospace; text-transform:uppercase; letter-spacing:.06em; font-size:.7rem; }
        .metric-card { border:1px solid var(--line); background:var(--white); padding:1rem 1.1rem; margin:.65rem 0; }
        .metric-card h4 { font-family:'IBM Plex Mono',monospace !important; margin:0 0 .55rem; font-size:.88rem; }
        .metric-meta { color:var(--mid); font-size:.83rem; margin:.28rem 0; }
        .direction { font-weight:650; color:var(--black); margin:.65rem 0 .35rem; }
        .positive { color:var(--black); font-weight:650; }
        .negative { color:var(--mid); font-weight:650; }
        .stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {
          border-radius:2px !important; font-weight:620; border:1px solid var(--black); background:var(--white); color:var(--black);
        }
        .stButton button:hover, .stDownloadButton button:hover { border-color:var(--black); background:var(--wash); color:var(--black); }
        .stButton button[kind="primary"], .stDownloadButton button[kind="primary"] { background:var(--black); color:var(--white); border-color:var(--black); }
        [data-testid="stDataFrame"] { border:1px solid var(--line); }
        [data-baseweb="tab-list"] { border-bottom:1px solid var(--line); gap:1.5rem; }
        [data-baseweb="tab"] { padding-left:0; padding-right:0; }
        [data-baseweb="tab-highlight"] { background:var(--black); }
        [data-testid="stExpander"] { border:1px solid var(--line); border-radius:2px; background:var(--white); }
        [data-baseweb="select"] > div, [data-baseweb="input"] > div { border-radius:2px !important; }
        [data-testid="stAlert"] { border-radius:2px; border:1px solid var(--line); background:var(--wash); color:var(--black); }
        @media (max-width:900px) {
          .project-strip, .workflow-grid { grid-template-columns:1fr 1fr; }
          .method-grid { grid-template-columns:1fr; }
          .brand-note { display:none; }
        }
        @media (max-width:560px) {
          .project-strip, .workflow-grid { grid-template-columns:1fr; }
          .project-stat, .workflow-step { border-right:0; border-bottom:1px solid var(--line); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand() -> None:
    """Render the compact page masthead."""
    st.markdown(
        """
        <div class="brand-row">
          <div class="brand-mark">OPPO <b>xGD LAB</b></div>
          <div class="brand-note">LOCAL · PROVIDER-AWARE · EXPLORATORY</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
