"""
Quick exploration script — run this to verify the NBA API is working
and get a feel for the available data.

Usage:
    .venv/bin/python scripts/explore_api.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rich.console import Console
from rich.table import Table
import src.api.nba_client as nba

console = Console()

# ── Active players ────────────────────────────────────────────────────────────
console.rule("[bold cyan]Active NBA Players (sample)")
players_df = nba.get_all_players()
console.print(f"Total active players: [bold]{len(players_df)}[/bold]")
console.print(players_df.head(10).to_string(index=False))

# ── Teams ─────────────────────────────────────────────────────────────────────
console.rule("[bold cyan]NBA Teams")
teams_df = nba.get_all_teams()
console.print(f"Total teams: [bold]{len(teams_df)}[/bold]")
console.print(teams_df[["id", "full_name", "abbreviation", "city", "state", "year_founded"]].to_string(index=False))

# ── League leaders (points) ───────────────────────────────────────────────────
console.rule("[bold cyan]Points Leaders — 2025-26")
leaders = nba.get_league_leaders(season="2025-26", stat_category="PTS")
table = Table(show_header=True, header_style="bold magenta")
for col in ["RANK", "PLAYER", "TEAM", "GP", "MIN", "PTS"]:
    table.add_column(col)
for _, row in leaders.head(15).iterrows():
    table.add_row(*[str(row.get(col, "")) for col in ["RANK", "PLAYER", "TEAM", "GP", "MIN", "PTS"]])
console.print(table)

# ── Individual player: game log ───────────────────────────────────────────────
console.rule("[bold cyan]Nikola Jokic — 2025-26 Game Log (last 5)")
player = nba.find_player("Nikola Jokic")
if player:
    console.print(f"Found: [bold]{player['full_name']}[/bold]  id={player['id']}")
    log = nba.get_player_game_log(player["id"], season="2025-26")
    cols = ["GAME_DATE", "MATCHUP", "WL", "MIN", "PTS", "REB", "AST", "STL", "BLK", "TOV", "FG_PCT"]
    console.print(log[cols].head(5).to_string(index=False))
else:
    console.print("[red]Player not found[/red]")

# ── League-wide per-game stats ────────────────────────────────────────────────
console.rule("[bold cyan]League Per-Game Stats — top 10 by PTS")
league = nba.get_league_player_stats(season="2025-26", per_mode="PerGame")
top10 = league.sort_values("PTS", ascending=False).head(10)
display_cols = ["PLAYER_NAME", "TEAM_ABBREVIATION", "GP", "MIN", "PTS", "REB", "AST", "STL", "BLK", "TOV", "FG_PCT", "FG3_PCT", "FT_PCT"]
console.print(top10[display_cols].to_string(index=False))

console.rule("[bold green]Done — API is working!")
