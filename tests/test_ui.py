from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_and_team_analysis_render_without_exceptions() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=30).run()
    assert not app.exception

    if app.selectbox:
        app.radio[0].set_value("Team analysis").run()
        assert not app.exception
        assert any(metric.label == "Matches" for metric in app.metric)
