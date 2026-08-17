"""Deterministic, portable analysis report artifacts."""

from __future__ import annotations

import html
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from .summary import CAVEAT


def build_report_html(
    team_name: str,
    provider: str,
    correlations: pd.DataFrame,
    summary: str,
    *,
    match_count: int,
    npxg_method: str,
) -> str:
    """Build a self-contained monochrome HTML report."""
    columns = [
        "metric",
        "pearson_corr",
        "spearman_corr",
        "n",
        "metric_type",
        "metric_category",
        "confidence",
        "mean_value",
        "missing_rate",
    ]
    table = correlations[columns].head(50).to_html(
        index=False,
        border=0,
        float_format=lambda value: f"{value:.3f}",
        classes="results",
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(team_name)} npxGD report</title>
  <style>
    body {{ margin:0; color:#111; background:#fff; font:15px/1.55 Arial,sans-serif; }}
    main {{ max-width:1100px; margin:0 auto; padding:64px 32px; }}
    header {{ border-top:8px solid #111; border-bottom:1px solid #bbb; padding:24px 0 32px; }}
    h1 {{ margin:0; font-size:42px; letter-spacing:-1.5px; }}
    .meta {{ color:#666; margin-top:10px; }}
    section {{ margin-top:44px; }}
    h2 {{ font-size:20px; text-transform:uppercase; letter-spacing:.08em; }}
    pre {{ white-space:pre-wrap; font:14px/1.6 Arial,sans-serif; }}
    table {{ width:100%; border-collapse:collapse; font-size:12px; }}
    th,td {{ padding:9px 7px; text-align:left; border-bottom:1px solid #ddd; }}
    th {{ background:#111; color:#fff; position:sticky; top:0; }}
    .caveat {{ border:1px solid #111; padding:16px; margin-top:40px; font-weight:bold; }}
    @media print {{ main {{ max-width:none; padding:20px; }} th {{ position:static; }} }}
  </style>
</head>
<body><main>
  <header>
    <h1>{html.escape(team_name)} · npxGD analysis</h1>
    <div class="meta">{html.escape(provider.upper())} · {match_count} matches · {html.escape(npxg_method)}</div>
  </header>
  <section><h2>Analyst summary</h2><pre>{html.escape(summary)}</pre></section>
  <section><h2>Leading relationships</h2>{table}</section>
  <div class="caveat">{html.escape(CAVEAT)}</div>
</main></body></html>"""


def build_report_svg(
    team_name: str,
    provider: str,
    correlations: pd.DataFrame,
    *,
    match_count: int,
) -> bytes:
    """Build a portable summary image without browser or rendering dependencies."""
    leading = correlations.head(8)
    rows = []
    for index, (_, row) in enumerate(leading.iterrows()):
        y = 285 + index * 62
        label = html.escape(str(row["metric"]).replace("_", " "))
        detail = html.escape(
            f"Pearson {row['pearson_corr']:+.2f}  ·  {row['metric_type']}  ·  n={row['n']}  ·  {row['confidence']}"
        )
        rows.append(
            f'<text x="80" y="{y}" font-size="24" font-weight="600">{label}</text>'
            f'<text x="80" y="{y + 27}" font-size="17" fill="#666">{detail}</text>'
            f'<line x1="80" y1="{y + 42}" x2="1320" y2="{y + 42}" stroke="#ddd"/>'
        )
    content = "".join(rows)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="900" viewBox="0 0 1400 900">
<rect width="1400" height="900" fill="#fff"/>
<rect x="0" y="0" width="1400" height="18" fill="#111"/>
<text x="80" y="105" font-family="Arial,sans-serif" font-size="26" font-weight="700">OPPO xGD LAB</text>
<text x="80" y="175" font-family="Arial,sans-serif" font-size="52" font-weight="700">{html.escape(team_name)}</text>
<text x="80" y="215" font-family="Arial,sans-serif" font-size="20" fill="#666">{html.escape(provider.upper())} · {match_count} matches · leading npxGD relationships</text>
<g font-family="Arial,sans-serif">{content}</g>
<text x="80" y="850" font-family="Arial,sans-serif" font-size="18" font-weight="600">{html.escape(CAVEAT)}</text>
</svg>"""
    return svg.encode("utf-8")


def build_report_zip(files: dict[str, bytes]) -> bytes:
    """Package named report files into one downloadable archive."""
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()
