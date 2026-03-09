"""
Calculate z-scores for all players and save to an intermediate table.

Reads the fantasy staging CSV, computes z-scores via src/analysis/zscores.py,
and writes the result to data/processed/.

Usage:
    .venv/bin/python scripts/calc_zscores.py [--season 2025-26] [--min-games 10]
"""

import sys
import os
import argparse

import pandas as pd
from rich.console import Console
from rich.table import Table

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.analysis.zscores import compute_zscores, FANTASY_CATS

console = Console()


def main(season: str, min_games: int) -> None:
    os.makedirs("data/processed", exist_ok=True)

    staging_path = f"data/raw/staging_fantasy_{season}.csv"
    if not os.path.exists(staging_path):
        console.print(f"[red]Staging file not found: {staging_path}[/red]")
        console.print("Run  .venv/bin/python scripts/build_staging.py  first.")
        sys.exit(1)

    console.print(f"Loading staging table: [cyan]{staging_path}[/cyan]")
    staging = pd.read_csv(staging_path, parse_dates=["GAME_DATE"])
    console.print(f"  {len(staging):,} player-game rows, {staging['PLAYER_ID'].nunique()} unique players")

    console.print(f"\nComputing z-scores (min_games={min_games})...")
    zscores = compute_zscores(staging, min_games=min_games)

    # ── Save ──────────────────────────────────────────────────────────────────
    out_path = f"data/processed/player_zscores_{season}.csv"
    zscores.to_csv(out_path)
    console.print(f"  Saved → [green]{out_path}[/green]  ({len(zscores)} players)\n")

    # ── Print top 30 overall ──────────────────────────────────────────────────
    console.rule("[bold cyan]Top 30 Players by Total Z-Score")
    table = Table(show_header=True, header_style="bold magenta", show_lines=False)
    table.add_column("Rank", justify="right", style="dim")
    table.add_column("Player", min_width=22)
    table.add_column("Team", justify="center")
    table.add_column("GP",  justify="right")
    table.add_column("FG%Z",  justify="right")
    table.add_column("FT%Z",  justify="right")
    table.add_column("3PMZ",  justify="right")
    table.add_column("PTSZ",  justify="right")
    table.add_column("REBZ",  justify="right")
    table.add_column("ASTZ",  justify="right")
    table.add_column("STLZ",  justify="right")
    table.add_column("BLKZ",  justify="right")
    table.add_column("TOVZ",  justify="right")
    table.add_column("TOTAL", justify="right", style="bold yellow")

    for rank, row in zscores.head(30).iterrows():
        table.add_row(
            str(rank),
            row["PLAYER_NAME"],
            row["TEAM_ABBREVIATION"],
            str(int(row["GP"])),
            f"{row['FG_PCT_Z']:+.2f}",
            f"{row['FT_PCT_Z']:+.2f}",
            f"{row['FG3M_Z']:+.2f}",
            f"{row['PTS_Z']:+.2f}",
            f"{row['REB_Z']:+.2f}",
            f"{row['AST_Z']:+.2f}",
            f"{row['STL_Z']:+.2f}",
            f"{row['BLK_Z']:+.2f}",
            f"{row['TOV_Z']:+.2f}",
            f"{row['TOTAL_Z']:+.2f}",
        )

    console.print(table)

    # ── Per-category leaders ──────────────────────────────────────────────────
    console.rule("[bold cyan]Per-Category Z-Score Leaders")
    cat_table = Table(show_header=True, header_style="bold magenta")
    cat_table.add_column("Category")
    cat_table.add_column("Leader")
    cat_table.add_column("Team")
    cat_table.add_column("Per-Game Avg", justify="right")
    cat_table.add_column("Z-Score", justify="right")

    cat_labels = {
        "FG_PCT": "FG%", "FT_PCT": "FT%", "FG3M": "3PM",
        "PTS": "PTS", "REB": "REB", "AST": "AST",
        "STL": "STL", "BLK": "BLK", "TOV": "TOV",
    }
    for cat in FANTASY_CATS:
        best = zscores.nlargest(1, f"{cat}_Z").iloc[0]
        avg = best[f"{cat}_PG"]
        fmt = f"{avg:.3f}" if cat in ("FG_PCT", "FT_PCT") else f"{avg:.1f}"
        cat_table.add_row(
            cat_labels[cat],
            best["PLAYER_NAME"],
            best["TEAM_ABBREVIATION"],
            fmt,
            f"{best[f'{cat}_Z']:+.2f}",
        )

    console.print(cat_table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--season",    default="2025-26")
    parser.add_argument("--min-games", default=10, type=int)
    args = parser.parse_args()
    main(args.season, args.min_games)
