# Technical Specification

## Runtime

- Python 3.11
- Streamlit UI
- pandas spreadsheet processing
- DuckDB project database
- Parquet processed snapshots
- Plotly charts
- SciPy statistics
- pytest and Ruff verification

## Modules

- `projects`: project directories and metadata.
- `ingest`: source detection and provider adapters.
- `metrics`: canonical names, definitions and taxonomy.
- `analysis`: targets, correlations, confidence and summaries.
- `storage`: DuckDB and processed-file persistence.
- `ui`: Streamlit pages and visual system.

## Data flow

`upload -> immutable raw file -> provider parser -> validation -> canonical match table -> DuckDB/Parquet -> analysis run -> UI/export`

## Provider isolation

Every import, match and result stores `provider`. Analyses use one provider target at a time. Provider definitions are displayed with exact/app-derived status.

## Statistical safeguards

- Minimum valid pairs defaults to 10.
- Metrics with more than 35% missing values are ignored.
- Constants and identifiers are ignored.
- Correlations are sorted by signed or absolute value.
- P-values are adjusted across the analysis run with Benjamini-Hochberg q-values.
- Confidence combines sample size and effect size using the documented thresholds.
