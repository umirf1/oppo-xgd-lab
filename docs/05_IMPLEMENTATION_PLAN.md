# Implementation Plan

## Chunk 1: team foundation

- Project creation and local storage.
- Provider detection and validation.
- Wyscout paired-row/grouped-column parser.
- Opta team-match parser and exact npxGD.
- Metric registry and deterministic definitions.
- Team correlations, filters, chart, list, summary and exports.
- Tests against synthetic fixtures and the supplied workbooks.
- Public repository and Streamlit deployment.

## Chunk 2: player analysis

- Opta player parser and participant validation.
- Fixture join to provider team npxGD.
- Exclude zero-minute unused substitutes.
- Raw/per-90/rate metric lenses.
- Player filters, individual correlation pages and comparison.
- Editable player position registry.

## Chunk 3: comparison and reporting

- Team raw-style and npxGD-relationship comparison.
- Sort by Team A, Team B, absolute relationship and theme.
- Cross-provider equivalence controls.
- Bootstrap/leave-one-out stability views.
- Report image and richer XLSX/HTML exports.

## Parser requirement

Grouped Wyscout values must be expanded by physical column position. Never forward-fill the group name and create duplicate ambiguous metrics. Validation confirms successful volume never exceeds total volume and verifies supplied percentages where denominators are non-zero.
