# Fantasy Basketball Analyzer 2.0

NBA stats scraper, player analysis, and live fantasy draft assistant.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt   # or see pyproject.toml
```

## Quick start

```bash
# Verify the API is working and see sample data
.venv/bin/python scripts/explore_api.py

# Launch Jupyter for interactive exploration
.venv/bin/jupyter lab notebooks/
```

## Project layout

```
src/
  api/         — NBA API client (nba_client.py)
  analysis/    — Player scoring, rankings, projections
  draft/       — Live draft assistant logic
scripts/       — Standalone runnable scripts
notebooks/     — Jupyter notebooks for exploration
data/
  raw/         — Cached API responses
  processed/   — Cleaned / transformed data
```

## Key API functions (src/api/nba_client.py)

| Function | Description |
|---|---|
| `get_all_players()` | All active NBA players |
| `get_all_teams()` | All 30 teams |
| `find_player(name)` | Search player by name |
| `get_player_career_stats(id)` | Season + career totals |
| `get_player_game_log(id, season)` | Game-by-game log |
| `get_league_player_stats(season)` | All players aggregated |
| `get_league_leaders(season, stat)` | Leaders for any stat |
| `get_player_info(id)` | Bio / position / team |
| `get_todays_scoreboard()` | Live scores |
| `get_league_team_stats(season)` | Team-level stats |

## Data source

stats.nba.com via [`nba_api`](https://github.com/swar/nba_api).
The API is rate-limited — a 0.6 s delay is applied between requests automatically.
