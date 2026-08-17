from zipfile import ZipFile

import pandas as pd

from src.oppo_xgd_lab.analysis.reporting import (
    build_report_html,
    build_report_svg,
    build_report_zip,
)


def _correlations() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "metric": "recoveries_volume",
                "pearson_corr": 0.45,
                "spearman_corr": 0.40,
                "n": 30,
                "metric_type": "volume",
                "metric_category": "possession_control",
                "confidence": "high",
                "mean_value": 52.0,
                "missing_rate": 0.0,
            }
        ]
    )


def test_report_artifacts_are_portable_and_include_caveat(tmp_path) -> None:
    report = build_report_html(
        "Arsenal",
        "opta",
        _correlations(),
        "Summary",
        match_count=38,
        npxg_method="exact",
    )
    image = build_report_svg("Arsenal", "opta", _correlations(), match_count=38)
    bundle = build_report_zip({"report.html": report.encode(), "report.svg": image})
    path = tmp_path / "report.zip"
    path.write_bytes(bundle)

    assert "Correlation is not causation" in report
    assert image.startswith(b"<svg")
    with ZipFile(path) as archive:
        assert set(archive.namelist()) == {"report.html", "report.svg"}
