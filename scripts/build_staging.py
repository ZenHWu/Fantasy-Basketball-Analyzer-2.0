"""
Build the raw player-game staging table for a given season.

Pulls every player-game record in one API call and writes two files:
  data/raw/player_game_logs_<season>.csv   — full box score
  data/raw/staging_fantasy_<season>.csv    — 9 fantasy categories only

Usage:
    .venv/bin/python scripts/build_staging.py [--season 2025-26]
"""

import sys
import os
import argparse

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import src.api.nba_client as nba

# ── Fantasy categories (9) ────────────────────────────────────────────────────
FANTASY_CATS = ["FG_PCT", "FT_PCT", "FG3M", "PTS", "REB", "AST", "STL", "BLK", "TOV"]

# Columns kept in the full raw table
IDENTITY_COLS = [
    "SEASON_ID", "PLAYER_ID", "PLAYER_NAME",
    "TEAM_ID", "TEAM_ABBREVIATION", "TEAM_NAME",
    "GAME_ID", "GAME_DATE", "MATCHUP", "WL", "MIN",
]

RAW_EXTRA_COLS = ["FGM", "FGA", "FG3A", "FTM", "FTA", "OREB", "DREB", "PF", "PLUS_MINUS"]


def build_staging(season: str) -> None:
    os.makedirs("data/raw", exist_ok=True)

    print(f"Fetching all player game logs for {season}...")
    raw = nba.get_all_player_game_logs(season=season)
    print(f"  Fetched {len(raw):,} player-game records across {raw['GAME_ID'].nunique()} games.")

    # ── Full raw table ────────────────────────────────────────────────────────
    full_cols = IDENTITY_COLS + RAW_EXTRA_COLS + FANTASY_CATS
    raw_out = raw[full_cols].copy()

    # Parse date and sort chronologically
    raw_out["GAME_DATE"] = pd.to_datetime(raw_out["GAME_DATE"])
    raw_out = raw_out.sort_values(["PLAYER_ID", "GAME_DATE"]).reset_index(drop=True)

    raw_path = f"data/raw/player_game_logs_{season}.csv"
    raw_out.to_csv(raw_path, index=False)
    print(f"  Saved full box score → {raw_path}")

    # ── Staging table (identity + 9 fantasy cats) ─────────────────────────────
    staging = raw_out[IDENTITY_COLS + FANTASY_CATS].copy()

    # Replace NaN percentages with 0 (players who attempted nothing in that cat)
    staging[["FG_PCT", "FT_PCT"]] = staging[["FG_PCT", "FT_PCT"]].fillna(0.0)

    staging_path = f"data/raw/staging_fantasy_{season}.csv"
    staging.to_csv(staging_path, index=False)
    print(f"  Saved fantasy staging table → {staging_path}")

    # ── Summary ───────────────────────────────────────────────────────────────
    print("\n── Staging table shape:", staging.shape)
    print("── Columns:", staging.columns.tolist())
    print("\n── Sample rows (Nikola Jokić, last 5 games):")
    jokic = staging[staging["PLAYER_NAME"].str.contains("Joki", na=False)].tail(5)
    print(jokic[["GAME_DATE", "MATCHUP", "WL"] + FANTASY_CATS].to_string(index=False))

    print("\n── Per-category null counts (should all be 0 after fill):")
    print(staging[FANTASY_CATS].isnull().sum().to_string())

    print("\n── Season totals leaders (sum across all games) for each category:")
    totals = (
        staging.groupby(["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION"])[FANTASY_CATS]
        .agg({
            "FG_PCT": "mean",
            "FT_PCT": "mean",
            "FG3M": "sum",
            "PTS": "sum",
            "REB": "sum",
            "AST": "sum",
            "STL": "sum",
            "BLK": "sum",
            "TOV": "sum",
        })
        .reset_index()
    )
    for cat in FANTASY_CATS:
        leader = totals.nlargest(1, cat).iloc[0]
        print(f"  {cat:8s}: {leader['PLAYER_NAME']} ({leader['TEAM_ABBREVIATION']}) — {leader[cat]:.3f}" if cat in ("FG_PCT", "FT_PCT") else f"  {cat:8s}: {leader['PLAYER_NAME']} ({leader['TEAM_ABBREVIATION']}) — {int(leader[cat])}")

    print("\nDone.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", default="2025-26", help="Season string, e.g. 2025-26")
    args = parser.parse_args()
    build_staging(args.season)
