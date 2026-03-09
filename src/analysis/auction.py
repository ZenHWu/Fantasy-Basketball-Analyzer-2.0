"""
Auction draft dollar-value calculator for fantasy basketball.

Each team has a $200 budget to fill a full roster. Dollar values are
assigned so that — if every team spent optimally — the entire league
budget would be exhausted exactly. The formula:

    value($) = $1 + (player_marginal_z / sum_marginal_z_in_pool) × remaining_budget

Where:
    remaining_budget  = (num_teams × budget_per_team) - num_drafted
    num_drafted       = num_teams × roster_size
    marginal_z        = max(0, TOTAL_Z)   — negative-z players are worth the $1 floor only

Only the top `num_drafted` players by TOTAL_Z are assigned values above $1.
All others receive $1 (bench/waiver filler).

Public API
----------
compute_auction_values(zscores_df, num_teams, roster_size, budget_per_team) -> pd.DataFrame
"""

import pandas as pd
import numpy as np


def compute_auction_values(
    zscores_df: pd.DataFrame,
    num_teams: int = 10,
    roster_size: int = 13,
    budget_per_team: int = 200,
) -> pd.DataFrame:
    """
    Assign auction dollar values to every player based on their z-score.

    Parameters
    ----------
    zscores_df : pd.DataFrame
        Output of compute_zscores() — must contain TOTAL_Z and identity columns.
    num_teams : int
        Number of teams in the fantasy league.
    roster_size : int
        Number of players on each roster.
    budget_per_team : int
        Dollar budget per team (default $200).

    Returns
    -------
    pd.DataFrame
        Sorted by VALUE descending. Columns include all z-score columns plus:
          VALUE     — auction dollar value (integer, minimum $1)
          VALUE_RAW — pre-rounding float value
    """
    df = zscores_df.reset_index().copy()  # preserve RANK if present

    num_drafted = num_teams * roster_size
    total_budget = num_teams * budget_per_team
    # $1 floor for every drafted player, remainder distributed by z-score
    remaining_budget = total_budget - num_drafted

    # ── Pool: top N players by total z-score ─────────────────────────────────
    pool = df.nlargest(num_drafted, "TOTAL_Z").copy()
    fringe = df[~df["PLAYER_ID"].isin(pool["PLAYER_ID"])].copy()

    # ── Marginal z: floor at 0 so negative players don't subtract value ───────
    pool["MARGINAL_Z"] = pool["TOTAL_Z"].clip(lower=0)
    total_marginal_z = pool["MARGINAL_Z"].sum()

    # ── Raw value = $1 floor + proportional share of remaining budget ─────────
    if total_marginal_z > 0:
        pool["VALUE_RAW"] = 1 + (pool["MARGINAL_Z"] / total_marginal_z) * remaining_budget
    else:
        pool["VALUE_RAW"] = 1.0

    # ── Round to integers while preserving the total budget exactly ───────────
    pool["VALUE"] = _round_preserve_sum(pool["VALUE_RAW"], total_budget)

    # ── Fringe players all get $1 ─────────────────────────────────────────────
    fringe["MARGINAL_Z"] = 0.0
    fringe["VALUE_RAW"]  = 1.0
    fringe["VALUE"]      = 1

    # ── Combine and sort ──────────────────────────────────────────────────────
    result = pd.concat([pool, fringe], ignore_index=True)
    result = result.sort_values("VALUE", ascending=False).reset_index(drop=True)
    result.index += 1
    result.index.name = "RANK"

    return result


def _round_preserve_sum(series: pd.Series, target_sum: int) -> pd.Series:
    """
    Round floats to integers such that the sum equals target_sum exactly.
    Uses the largest-remainder method.
    """
    floored = series.apply(np.floor).astype(int)
    remainders = series - floored
    deficit = target_sum - floored.sum()
    # Give the extra $1s to players with the largest fractional remainders
    top_idx = remainders.nlargest(int(deficit)).index
    floored.loc[top_idx] += 1
    return floored
