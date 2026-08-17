# Data Schema and Mapping

## Canonical team-match grain

One row per analysed team per fixture and provider.

Identity fields include `match_id`, `provider`, `match_date`, `match_name`, `competition`, `team_name`, `opponent_name`, `venue` and `source_file`.

Target fields include `xg_for`, `xg_against`, `xgd`, `npxg_for`, `npxg_against`, `npxgd` and `npxg_method`.

## Canonical player-match grain

One exported player squad row per fixture and provider. Identity includes `match_id`, `provider`, `player_name`, `team_name`, `opponent_name`, `venue`, `minutes_played`, `appearance`, `started`, substitute flags and optional analyst-maintained `position_group`.

Unused zero-minute rows are retained in the processed table with `appearance = false`, but analysis filters them out. Player rows join many-to-one to the matching provider team table on `match_id`; every analysed row must have exactly one `npxgd` target.

## Wyscout grouped columns

`Defensive duels / won` becomes:

- `defensive_duels_volume`
- `defensive_duels_won_volume`
- `defensive_duels_success_rate`

The same pattern applies to shots/on target, passes/accurate, crosses/accurate, tackles/successful and set-piece/with-shot fields. Multi-part fields such as recoveries by pitch zone are expanded to one total and one volume per zone.

## Opta

`Rk` and other identifiers are excluded. Exact targets map from:

- `Expected Goals` -> `xg_for`
- `Expected Goals Against` -> `xg_against`
- `Expected Goals (ex. Penalties)` -> `npxg_for`
- `Expected Goals No Penalty Conceded` -> `npxg_against`

Fixture identity uses normalised home and away club names plus project season/competition metadata when the export does not contain a date.

Opta player exports use `Player Name`, home/away clubs, games played/started and minutes as required identity fields. `Rk`, fixture outcome counters and other identifiers are excluded from the metric registry. When position is absent, broad position groups are stored separately in `mappings/player_positions.yaml` rather than inferred from performance values.

## Metric registry

Mappings retain provider, source name, canonical name, unit, metric type, category, definition, source URL, definition status, inverse-semantics flag and paired metrics.
