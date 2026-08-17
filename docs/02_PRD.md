# Product Requirements

## Project dashboard

Create/open projects with team, season and competition scope. Each project has `raw`, `processed`, `reports`, `mappings` and a DuckDB database.

## Import

Accept XLSX, CSV, JSON and Parquet. The analyst chooses or confirms provider and data level. Preview detection, canonical mappings and validation before committing the import. Store reusable YAML mappings.

## Team analysis

Calculate xG for/against, xGD, npxG for/against and npxGD. Opta uses exact provider fields when available. Wyscout pairs team/opponent rows and estimates non-penalty xG with an editable penalty value, default `0.76`.

Calculate Pearson and Spearman correlation, `n`, p-value, Benjamini-Hochberg q-value, missing rate and confidence. Ignore identifiers, constants, excessive missingness and target-derived duplicates.

Provide positive/negative filters, all-metric views, table/list views, an interactive chart, raw observed values, explicit direction, deterministic interpretation and exports.

## Metric-type taxonomy

Every metric has a `metric_type`:

- `volume`: how often an action happens.
- `successful_volume`: how often it is completed or won.
- `success_rate`: how efficient the action is.
- `share`: how much of the profile an action represents.
- `average`: mean quality, distance, length or value.
- `output`: direct production such as shots, xG and goals.

Every metric also has a stable thematic `metric_category`:

- `obvious_output`
- `tactical_indicator`
- `possession_control`
- `territory_access`
- `pressing_defending`
- `build_up_distribution`
- `set_piece`

Analysis results separately label warning signs and noisy/low-confidence results so the underlying football theme is not lost.

## Player analysis

Store one row per player per match and join to the corresponding provider team npxGD. Keep unused squad rows for source audit, but exclude zero-minute rows from performance analysis. Never pool all player rows into one correlation: calculate each selected player's relationships independently across that player's qualifying matches.

Provide two explicitly separate questions:

- `Relationship with team npxGD`: whether higher or lower values for one player move with better or worse team npxGD in that player's appearances.
- `Style / output`: the player's average recorded level without making an npxGD or impact claim.

Support raw-per-appearance and per-90 lenses. Only count, successful-count and output metrics are converted to per 90; success rates, shares and averages remain in their native units. Include minutes per match, minimum matches, minimum total minutes, player, analyst-maintained position group, starter/substitute and venue filters.

Player interpretations must state that a match relationship is not proof of individual impact. Position filters use an editable local registry when the source workbook has no position field; the app must not infer positions silently.

## Comparison

Separate three questions:

- `Performance level`: average npxG for, npxG against and npxGD.
- `Raw style level`: provider metric means, shown with raw values and a within-pair index when many units share one chart.
- `Relationship with npxGD`: each team's separate Pearson/Spearman relationship for every common metric.

Support sorting by Team A high-to-low, Team B high-to-low, largest gap, strongest relationship, theme and metric name. Cross-provider comparison only aligns matching canonical names and metric types and must warn that provider event definitions can still differ. A within-pair index is never described as quality or as a league percentile.

Player comparison supports two to five players from one provider/project, raw or per-90 style profiles and separately calculated player-match relationships with team npxGD.

## Stability

For a selected metric, provide a deterministic bootstrap distribution, 95% interval, same-sign resample rate, positive probability and leave-one-out correlation range. Label a result stable only when at least 90% of bootstrap samples retain its sign and the 95% interval excludes zero.

## Reports

Generate a deterministic report preview and export package containing summary Markdown, self-contained HTML, a portable SVG report image, cleaned matches, correlations and XLSX analysis. Allow the ZIP package to be downloaded or saved under the project's local `reports` directory.

## Game state

Only enable drawing/winning/losing, 0-0 and minute-window filters when event timestamps and score state exist.
