"""
Compute auction dollar values for all players and save to data/processed/.

Usage:
    .venv/bin/python scripts/calc_auction_values.py [options]

Options:
    --season      Season string          (default: 2025-26)
    --teams       Number of teams        (default: 10)
    --roster      Roster size per team   (default: 13)
    --budget      Budget per team        (default: 200)
    --min-games   Min GP to be in pool   (default: 10)
"""

import sys
import os
import argparse

import pandas as pd
from rich.console import Console
from rich.table import Table

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.analysis.zscores import compute_zscores, FANTASY_CATS
from src.analysis.auction import compute_auction_values

console = Console()


def main(season: str, num_teams: int, roster_size: int, budget: int, min_games: int) -> None:
    os.makedirs("data/processed", exist_ok=True)

    # ── Load staging data ─────────────────────────────────────────────────────
    staging_path = f"data/raw/staging_fantasy_{season}.csv"
    if not os.path.exists(staging_path):
        console.print(f"[red]Missing: {staging_path} — run build_staging.py first.[/red]")
        sys.exit(1)

    staging = pd.read_csv(staging_path, parse_dates=["GAME_DATE"])

    # ── Z-scores ──────────────────────────────────────────────────────────────
    console.print(f"Computing z-scores (min_games={min_games})...")
    zscores = compute_zscores(staging, min_games=min_games)

    # ── Auction values ────────────────────────────────────────────────────────
    num_drafted = num_teams * roster_size
    console.print(f"Computing auction values  "
                  f"({num_teams} teams × {roster_size} spots × ${budget} = "
                  f"${num_teams * budget:,} total | {num_drafted} drafted players)")
    values = compute_auction_values(zscores, num_teams=num_teams,
                                    roster_size=roster_size, budget_per_team=budget)

    # ── Save ──────────────────────────────────────────────────────────────────
    out_path = f"data/processed/auction_values_{season}.csv"
    values.to_csv(out_path)
    console.print(f"Saved → [green]{out_path}[/green]\n")

    # ── Sanity check: budget reconciliation ───────────────────────────────────
    pool = values.head(num_drafted)
    actual_spend = pool["VALUE"].sum()
    console.print(
        f"Budget check: ${actual_spend:,} spent on {num_drafted} drafted players "
        f"(target ${num_teams * budget:,}) — "
        + ("[green]OK[/green]" if actual_spend == num_teams * budget else f"[red]MISMATCH[/red]")
    )

    # ── Display top 50 ────────────────────────────────────────────────────────
    console.rule("[bold cyan]Top 50 Players — Auction Values")
    table = Table(show_header=True, header_style="bold magenta", show_lines=False)
    table.add_column("Rank",   justify="right",  style="dim")
    table.add_column("Player", min_width=24)
    table.add_column("Team",   justify="center")
    table.add_column("GP",     justify="right")
    table.add_column("TOTAL_Z",justify="right")
    table.add_column("FG%Z",   justify="right")
    table.add_column("FT%Z",   justify="right")
    table.add_column("3PMZ",   justify="right")
    table.add_column("PTSZ",   justify="right")
    table.add_column("REBZ",   justify="right")
    table.add_column("ASTZ",   justify="right")
    table.add_column("STLZ",   justify="right")
    table.add_column("BLKZ",   justify="right")
    table.add_column("TOVZ",   justify="right")
    table.add_column("VALUE",  justify="right", style="bold green")

    for rank, row in values.head(50).iterrows():
        table.add_row(
            str(rank),
            row["PLAYER_NAME"],
            row["TEAM_ABBREVIATION"],
            str(int(row["GP"])),
            f"{row['TOTAL_Z']:+.2f}",
            f"{row['FG_PCT_Z']:+.2f}",
            f"{row['FT_PCT_Z']:+.2f}",
            f"{row['FG3M_Z']:+.2f}",
            f"{row['PTS_Z']:+.2f}",
            f"{row['REB_Z']:+.2f}",
            f"{row['AST_Z']:+.2f}",
            f"{row['STL_Z']:+.2f}",
            f"{row['BLK_Z']:+.2f}",
            f"{row['TOV_Z']:+.2f}",
            f"${int(row['VALUE'])}",
        )

    console.print(table)

    # ── Value distribution summary ─────────────────────────────────────────────
    console.rule("[bold cyan]Value Distribution (drafted players)")
    bins = [0, 1, 5, 10, 20, 30, 40, 50, 999]
    labels = ["$1","$2-5","$6-10","$11-20","$21-30","$31-40","$41-50","$50+"]
    pool = values.head(num_drafted).copy()
    pool["BUCKET"] = pd.cut(pool["VALUE"], bins=bins, labels=labels, right=True)
    dist = pool.groupby("BUCKET", observed=True).size().reset_index(name="COUNT")
    for _, r in dist.iterrows():
        console.print(f"  {r['BUCKET']:>8s}: {r['COUNT']} players")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--season",    default="2025-26")
    parser.add_argument("--teams",     default=10,  type=int)
    parser.add_argument("--roster",    default=13,  type=int)
    parser.add_argument("--budget",    default=200, type=int)
    parser.add_argument("--min-games", default=10,  type=int)
    args = parser.parse_args()
    main(args.season, args.teams, args.roster, args.budget, args.min_games)
