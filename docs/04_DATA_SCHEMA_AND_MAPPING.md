# Data Schema and Mapping

## Canonical team-match grain

One row per analysed team per fixture and provider.

Identity fields include `match_id`, `provider`, `match_date`, `match_name`, `competition`, `team_name`, `opponent_name`, `venue` and `source_file`.

Target fields include `xg_for`, `xg_against`, `xgd`, `npxg_for`, `npxg_against`, `npxgd` and `npxg_method`.

## Canonical player-match grain

One participating player per fixture and provider. Identity includes player, fixture, team, opponent, minutes, starter flag and optional analyst-maintained position group.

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

## Metric registry

Mappings retain provider, source name, canonical name, unit, metric type, category, definition, source URL, definition status, inverse-semantics flag and paired metrics.
