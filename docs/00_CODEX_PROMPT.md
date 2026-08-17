# Build Prompt: OPPO xGD Lab v2

Build a local-first Python 3.11 and Streamlit football analytics application. Analysts create a team project, upload provider exports one file at a time, and investigate team- and player-level relationships with non-penalty expected-goal difference.

## Non-negotiables

- Keep raw data local and immutable.
- Use DuckDB for project storage and Parquet for processed snapshots.
- Keep Wyscout and Opta ingestion, definitions and npxGD targets provider-aware.
- Preserve volume, successful volume and success rate as separate metrics.
- Never analyse identifiers, ranking fields or unsupported metadata as performance metrics.
- Treat correlation as a hypothesis generator, not evidence of causality.
- Generate summaries deterministically in the MVP; no LLM is required.
- Maintain tests for every supported source format and target calculation.

## Delivery sequence

1. Project foundation and team analysis. Complete.
2. Opta player-match analysis joined to team npxGD. Complete.
3. Team and player comparison, reports and statistical stability tools. Complete.
4. Event data and game-state/time analysis when suitable data is available. Future scope.
