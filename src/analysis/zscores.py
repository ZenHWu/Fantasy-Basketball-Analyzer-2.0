"""
Z-score calculator for fantasy basketball player statistics.

Z-scores are computed on per-game averages across all qualified players
(default: >= 10 games played). For each of the 9 fantasy categories, the
z-score represents how many standard deviations above/below the league
mean a player sits. Turnovers are negated so that a positive z-score is
always desirable.

Public API
----------
compute_zscores(staging_df, min_games) -> pd.DataFrame
    Core function. Takes the staging table, returns the z-score table.
"""

import pandas as pd
import numpy as np

# The 9 fantasy categories
FANTASY_CATS = ["FG_PCT", "FT_PCT", "FG3M", "PTS", "REB", "AST", "STL", "BLK", "TOV"]

# Categories where *lower* is better — z-score is negated so positive always = good
NEGATIVE_CATS = {"TOV"}


def compute_zscores(
    staging_df: pd.DataFrame,
    min_games: int = 10,
) -> pd.DataFrame:
    """
    Calculate per-category z-scores for every qualified player.

    Parameters
    ----------
    staging_df : pd.DataFrame
        The fantasy staging table (output of build_staging.py).
        Must contain PLAYER_ID, PLAYER_NAME, TEAM_ABBREVIATION, GAME_DATE,
        and all 9 FANTASY_CATS columns.
    min_games : int
        Minimum games played to be included in the z-score pool.
        Players below this threshold are excluded from mean/std calculation
        but still have their z-scores computed using the pool's parameters.

    Returns
    -------
    pd.DataFrame
        One row per player with columns:
          PLAYER_ID, PLAYER_NAME, TEAM_ABBREVIATION, GP, MIN_PG,
          <cat>_PG  (per-game average) for each category,
          <cat>_Z   (z-score) for each category,
          TOTAL_Z   (sum of all 9 z-scores)
    """
    df = staging_df.copy()

    # ── Per-game averages per player ──────────────────────────────────────────
    # FG_PCT and FT_PCT: mean of per-game values (already a rate stat)
    # All others: mean of per-game totals
    agg = (
        df.groupby(["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION"])
        .agg(
            GP=("GAME_DATE", "count"),
            MIN_PG=("MIN", "mean"),
            **{f"{cat}_PG": (cat, "mean") for cat in FANTASY_CATS},
        )
        .reset_index()
    )

    # ── Separate qualified vs. fringe players ─────────────────────────────────
    qualified = agg[agg["GP"] >= min_games].copy()

    # ── Compute mean and std from qualified pool only ─────────────────────────
    pg_cols = [f"{cat}_PG" for cat in FANTASY_CATS]
    means = qualified[pg_cols].mean()
    stds  = qualified[pg_cols].std(ddof=1)

    # ── Apply z-scores to all players (using qualified pool's params) ─────────
    for cat in FANTASY_CATS:
        pg_col = f"{cat}_PG"
        z_col  = f"{cat}_Z"
        raw_z  = (agg[pg_col] - means[pg_col]) / stds[pg_col]
        agg[z_col] = -raw_z if cat in NEGATIVE_CATS else raw_z

    # ── Total z-score ─────────────────────────────────────────────────────────
    z_cols = [f"{cat}_Z" for cat in FANTASY_CATS]
    agg["TOTAL_Z"] = agg[z_cols].sum(axis=1)

    # ── Sort by total z-score descending ──────────────────────────────────────
    agg = agg.sort_values("TOTAL_Z", ascending=False).reset_index(drop=True)
    agg.index += 1  # 1-based rank
    agg.index.name = "RANK"

    return agg
