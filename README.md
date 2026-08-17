# OPPO xGD Lab

OPPO xGD Lab is a local-first Streamlit application for investigating which team and player metrics move with non-penalty expected-goal difference (npxGD). It supports provider-aware imports so Wyscout and Opta definitions and calculations remain distinct.

## Current release: Chunk 1

- Create and reopen local team projects.
- Import Wyscout paired team/opponent exports.
- Import Opta match-by-match team exports.
- Calculate exact Opta npxGD or estimated Wyscout npxGD.
- Expand grouped Wyscout metrics into volume, successful volume and rate.
- Calculate Pearson and Spearman correlations with sample, p-value, q-value and confidence.
- Filter positive/negative results, metric types and categories.
- Use chart, table and detailed list views with raw observed values.
- Export cleaned matches, correlations and deterministic summaries.

Player analysis and team comparison are the next published chunks.

## Run locally

```bash
cd "/Users/umearirfan/Desktop/Codex projects/OPPO xGD Lab"
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
streamlit run app.py
```

Then open `http://localhost:8501`.

## Test

```bash
source .venv/bin/activate
pytest -q
ruff check .
```

## Data handling

Uploaded files stay inside `projects/{project-slug}/raw/`. Processed Parquet files and the project DuckDB database stay in the same project directory. The `projects/` directory is ignored by Git and is not published.

Correlation is not causation. Use this tool to identify patterns for video review.
