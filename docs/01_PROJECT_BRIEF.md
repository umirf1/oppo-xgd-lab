# Project Brief

## Problem

Provider exports contain hundreds of football metrics but are difficult to compare, easy to mislabel and often mix action frequency with execution quality. Analysts need a repeatable way to identify candidate tactical patterns associated with stronger or weaker npxGD matches.

## Product outcome

OPPO xGD Lab creates a transparent local project database from Wyscout and Opta files, calculates a provider-correct npxGD target, and explains whether higher or lower values of each metric are associated with better or worse npxGD.

## Intended user

A football analyst conducting opposition, team-performance or player-impact research who wants sortable evidence and video-review questions without building a data pipeline for every export.

## Principles

- Provider definitions remain visible.
- Raw values and coverage sit beside correlations.
- Style comparison and npxGD relationship are separate questions.
- Counts are not described as quality.
- Unsupported filters are shown as unavailable, never simulated.
- All outputs retain the correlation/causation caveat.
- Performance level, style level and relationship with npxGD are separate analysis questions.
- Cross-provider comparisons are restricted to matching canonical names and types, with an explicit definition warning.
- Stability diagnostics show uncertainty rather than promoting a single correlation coefficient as definitive.
